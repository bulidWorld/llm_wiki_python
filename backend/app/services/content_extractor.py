from dataclasses import dataclass

from bs4 import BeautifulSoup


@dataclass
class ExtractedContent:
    title: str
    text: str
    html: str
    metadata: dict


class ContentExtractor:
    def extract(self, html: str, url: str) -> ExtractedContent:
        soup = BeautifulSoup(html, "html.parser")
        for element in soup(["script", "style", "noscript", "svg"]):
            element.decompose()

        title = self._extract_title(soup, url)
        canonical = self._extract_link(soup, "canonical") or url
        author = self._extract_meta(soup, ["author", "article:author"])
        published_at = self._extract_meta(
            soup,
            ["article:published_time", "date", "pubdate", "publishdate"],
        )

        main = soup.find("main") or soup.find("article") or soup.body or soup
        lines = [line.strip() for line in main.get_text("\n").splitlines() if line.strip()]
        text = "\n".join(lines)

        return ExtractedContent(
            title=title,
            text=text,
            html=self._build_clean_html(title, url, canonical, text),
            metadata={
                "url": url,
                "canonical_url": canonical,
                "author": author,
                "published_at": published_at,
                "title": title,
            },
        )

    def _extract_title(self, soup: BeautifulSoup, url: str) -> str:
        og_title = self._extract_meta(soup, ["og:title", "twitter:title"])
        if og_title:
            return og_title
        if soup.title and soup.title.string:
            return soup.title.string.strip()
        return url

    def _extract_meta(self, soup: BeautifulSoup, names: list[str]) -> str | None:
        for name in names:
            element = soup.find("meta", attrs={"name": name}) or soup.find(
                "meta", attrs={"property": name}
            )
            if element:
                content = element.get("content")
                if content:
                    return content.strip()
        return None

    def _extract_link(self, soup: BeautifulSoup, rel: str) -> str | None:
        element = soup.find("link", rel=rel)
        href = element.get("href") if element else None
        return href.strip() if href else None

    def _build_clean_html(self, title: str, url: str, canonical: str, text: str) -> str:
        paragraphs = "\n".join(f"<p>{line}</p>" for line in escape_lines(text.splitlines()))
        return "\n".join(
            [
                "<!doctype html>",
                "<html>",
                "<head>",
                '<meta charset="utf-8">',
                f"<title>{html_escape(title)}</title>",
                f'<link rel="canonical" href="{html_escape(canonical)}">',
                "</head>",
                "<body>",
                f"<h1>{html_escape(title)}</h1>",
                f'<p data-source-url="{html_escape(url)}">{html_escape(url)}</p>',
                paragraphs,
                "</body>",
                "</html>",
            ]
        )


def escape_lines(lines: list[str]) -> list[str]:
    return [html_escape(line) for line in lines if line.strip()]


def html_escape(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
