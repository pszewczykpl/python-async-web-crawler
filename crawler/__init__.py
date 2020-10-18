"""Concurrent asyncio web crawler and HTML metadata analyzer in pure Python 3.8."""

from crawler.engine import AsyncCrawler, CrawlReport, PageResult
from crawler.html_extractor import PageMetadata, extract_metadata
from crawler.url_utils import is_same_origin, normalize_url

__all__ = [
    "AsyncCrawler",
    "CrawlReport",
    "PageMetadata",
    "PageResult",
    "extract_metadata",
    "is_same_origin",
    "normalize_url",
]
