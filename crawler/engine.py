"""Concurrent asyncio web crawler with depth limits, rate limiting, and reporting."""

import asyncio
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from crawler.html_extractor import PageMetadata, extract_metadata
from crawler.url_utils import is_same_origin, normalize_url


@dataclass
class PageResult:
    url: str
    status: int
    depth: int
    elapsed_ms: float
    content_type: str = ""
    metadata: PageMetadata = field(default_factory=PageMetadata)
    error: Optional[str] = None

    @property
    def is_broken(self) -> bool:
        return self.error is not None or self.status >= 400


@dataclass
class CrawlReport:
    start_url: str
    pages: List[PageResult] = field(default_factory=list)
    total_duration_ms: float = 0.0

    @property
    def broken_pages(self) -> List[PageResult]:
        return [p for p in self.pages if p.is_broken]

    def to_dict(self) -> Dict[str, object]:
        return {
            "start_url": self.start_url,
            "total_pages": len(self.pages),
            "broken_count": len(self.broken_pages),
            "total_duration_ms": round(self.total_duration_ms, 2),
            "pages": [
                {
                    "url": p.url,
                    "status": p.status,
                    "depth": p.depth,
                    "title": p.metadata.title,
                    "description": p.metadata.description,
                    "links_found": len(p.metadata.links),
                    "error": p.error,
                }
                for p in self.pages
            ],
        }


def _fetch_sync(url: str, timeout: float, user_agent: str) -> Tuple[int, str, str, Optional[str]]:
    req = Request(url, headers={"User-Agent": user_agent})
    try:
        with urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            content_type = resp.headers.get("Content-Type", "")
            raw = resp.read()
            text = raw.decode("utf-8", errors="replace")
            return status, content_type, text, None
    except HTTPError as err:
        return err.code, err.headers.get("Content-Type", "") if err.headers else "", "", f"HTTP {err.code}"
    except URLError as err:
        return 0, "", "", str(err.reason)
    except Exception as err:
        return 0, "", "", str(err)


class AsyncCrawler:
    """BFS asyncio crawler supporting concurrency limits, depth caps, and rate delay."""

    def __init__(
        self,
        max_depth: int = 2,
        max_pages: int = 50,
        concurrency: int = 5,
        delay_seconds: float = 0.0,
        timeout_seconds: float = 5.0,
        same_origin_only: bool = True,
        user_agent: str = "PythonAsyncWebCrawler/1.0",
    ) -> None:
        self.max_depth = max_depth
        self.max_pages = max_pages
        self.concurrency = max(1, concurrency)
        self.delay_seconds = max(0.0, delay_seconds)
        self.timeout_seconds = timeout_seconds
        self.same_origin_only = same_origin_only
        self.user_agent = user_agent

    async def crawl(self, start_url: str) -> CrawlReport:
        normalized_start = normalize_url(start_url)
        if not normalized_start:
            raise ValueError(f"Invalid start URL: {start_url!r}")

        report = CrawlReport(start_url=normalized_start)
        visited: Set[str] = {normalized_start}
        queue: asyncio.Queue = asyncio.Queue()
        await queue.put((normalized_start, 0))

        semaphore = asyncio.Semaphore(self.concurrency)
        loop = asyncio.get_running_loop()
        started = time.perf_counter()

        async def worker() -> None:
            while True:
                item = await queue.get()
                if item is None:
                    queue.task_done()
                    return

                url, depth = item
                try:
                    if len(report.pages) >= self.max_pages:
                        continue

                    async with semaphore:
                        if self.delay_seconds > 0:
                            await asyncio.sleep(self.delay_seconds)
                        t0 = time.perf_counter()
                        status, content_type, body, error = await loop.run_in_executor(
                            None, _fetch_sync, url, self.timeout_seconds, self.user_agent
                        )
                        elapsed_ms = (time.perf_counter() - t0) * 1000.0

                    meta = PageMetadata()
                    if error is None and "html" in content_type.lower():
                        meta = extract_metadata(body, base_url=url)

                    report.pages.append(
                        PageResult(
                            url=url,
                            status=status,
                            depth=depth,
                            elapsed_ms=elapsed_ms,
                            content_type=content_type,
                            metadata=meta,
                            error=error,
                        )
                    )

                    if depth < self.max_depth:
                        for link in meta.links:
                            if len(visited) >= self.max_pages:
                                break
                            if self.same_origin_only and not is_same_origin(normalized_start, link):
                                continue
                            if link not in visited:
                                visited.add(link)
                                await queue.put((link, depth + 1))
                finally:
                    queue.task_done()

        workers = [asyncio.create_task(worker()) for _ in range(self.concurrency)]
        await queue.join()
        for _ in workers:
            await queue.put(None)
        await asyncio.gather(*workers)

        report.total_duration_ms = (time.perf_counter() - started) * 1000.0
        report.pages.sort(key=lambda p: (p.depth, p.url))
        return report
