from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.core.config import Settings, get_settings


@dataclass
class FetchedPage:
    url: str
    final_url: str
    content_type: str | None
    html: str


class WebFetcher:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def fetch(self, url: str) -> FetchedPage:
        request = Request(
            url,
            headers={
                "User-Agent": "LLMWikiResearchBot/0.1 (+local-development)",
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        try:
            with urlopen(  # noqa: S310 - user initiated research fetch.
                request,
                timeout=self.settings.research_fetch_timeout_seconds,
            ) as response:
                content_type = response.headers.get("content-type")
                raw = response.read(self.settings.research_max_fetch_bytes + 1)
                if len(raw) > self.settings.research_max_fetch_bytes:
                    raise ValueError("网页内容超过抓取大小限制")
                encoding = response.headers.get_content_charset() or "utf-8"
                return FetchedPage(
                    url=url,
                    final_url=response.geturl(),
                    content_type=content_type,
                    html=raw.decode(encoding, errors="replace"),
                )
        except HTTPError as exc:
            raise ValueError(f"网页抓取失败：HTTP {exc.code}") from exc
        except URLError as exc:
            raise ValueError(f"网页抓取失败：{exc.reason}") from exc
