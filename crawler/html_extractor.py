"""HTML metadata (title, meta description, headings) and link extractor."""

from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import List, Optional, Tuple

from crawler.url_utils import normalize_url


@dataclass
class PageMetadata:
    title: str = ""
    description: str = ""
    headings: List[str] = field(default_factory=list)
    links: List[str] = field(default_factory=list)


class _MetadataHTMLParser(HTMLParser):
    def __init__(self, base_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.meta = PageMetadata()
        self._in_title = False
        self._in_heading = False
        self._title_parts: List[str] = []
        self._heading_parts: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        tag_lower = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if tag_lower == "title":
            self._in_title = True
        elif tag_lower in ("h1", "h2"):
            self._in_heading = True
            self._heading_parts = []
        elif tag_lower == "meta":
            name = attr_map.get("name", "").lower()
            if name == "description" and not self.meta.description:
                self.meta.description = attr_map.get("content", "").strip()
        elif tag_lower == "a":
            href = attr_map.get("href", "")
            normalized = normalize_url(href, base_url=self.base_url)
            if normalized and normalized not in self.meta.links:
                self.meta.links.append(normalized)

    def handle_endtag(self, tag: str) -> None:
        tag_lower = tag.lower()
        if tag_lower == "title":
            self._in_title = False
            self.meta.title = " ".join("".join(self._title_parts).split())
        elif tag_lower in ("h1", "h2") and self._in_heading:
            self._in_heading = False
            text = " ".join("".join(self._heading_parts).split())
            if text:
                self.meta.headings.append(text)

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_parts.append(data)
        if self._in_heading:
            self._heading_parts.append(data)


def extract_metadata(html: str, base_url: str) -> PageMetadata:
    parser = _MetadataHTMLParser(base_url=base_url)
    parser.feed(html)
    parser.close()
    return parser.meta
