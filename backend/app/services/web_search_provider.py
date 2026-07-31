import json
import re
from dataclasses import dataclass
from urllib.parse import quote_plus, urlparse
from urllib.request import Request, urlopen

from app.core.config import Settings, get_settings


@dataclass
class WebSearchResult:
    title: str
    url: str
    snippet: str | None = None


class WebSearchProvider:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def search(self, query: str, limit: int | None = None) -> list[WebSearchResult]:
        max_results = max(1, min(limit or self.settings.research_max_results, 20))
        direct_urls = self._extract_urls(query)
        if direct_urls:
            return [
                WebSearchResult(title=urlparse(url).netloc or url, url=url, snippet="query URL")
                for url in direct_urls[:max_results]
            ]

        if not self.settings.research_search_api_url:
            return []

        url = self.settings.research_search_api_url.format(query=quote_plus(query), limit=max_results)
        request = Request(
            url,
            headers={
                "Accept": "application/json",
                **(
                    {"Authorization": f"Bearer {self.settings.research_search_api_key}"}
                    if self.settings.research_search_api_key
                    else {}
                ),
            },
        )
        with urlopen(request, timeout=self.settings.research_fetch_timeout_seconds) as response:  # noqa: S310
            payload = json.loads(response.read().decode("utf-8"))
        return self._parse_payload(payload)[:max_results]

    def _extract_urls(self, query: str) -> list[str]:
        urls = re.findall(r"https?://[^\s<>\"]+", query)
        seen: set[str] = set()
        unique: list[str] = []
        for url in urls:
            cleaned = url.rstrip(".,;)")
            if cleaned not in seen:
                seen.add(cleaned)
                unique.append(cleaned)
        return unique

    def _parse_payload(self, payload: object) -> list[WebSearchResult]:
        if isinstance(payload, dict):
            raw_items = payload.get("results") or payload.get("items") or payload.get("data") or []
        elif isinstance(payload, list):
            raw_items = payload
        else:
            raw_items = []

        results: list[WebSearchResult] = []
        for item in raw_items:
            if not isinstance(item, dict):
                continue
            url = item.get("url") or item.get("link")
            if not isinstance(url, str) or not url.startswith(("http://", "https://")):
                continue
            title = item.get("title") if isinstance(item.get("title"), str) else url
            snippet = item.get("snippet") or item.get("content") or item.get("description")
            results.append(
                WebSearchResult(
                    title=title,
                    url=url,
                    snippet=snippet if isinstance(snippet, str) else None,
                )
            )
        return results
