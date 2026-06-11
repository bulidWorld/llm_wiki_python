from dataclasses import dataclass
import re


WIKILINK_PATTERN = re.compile(r"\[\[([^\]]+)]]")


@dataclass(frozen=True)
class WikiLink:
    target: str
    label: str | None = None


def parse_wikilinks(markdown: str) -> list[WikiLink]:
    links: list[WikiLink] = []
    for match in WIKILINK_PATTERN.finditer(markdown):
        raw = match.group(1).strip()
        if not raw:
            continue
        if "|" in raw:
            target, label = raw.split("|", 1)
            links.append(WikiLink(target=target.strip(), label=label.strip() or None))
        else:
            links.append(WikiLink(target=raw, label=None))
    return links
