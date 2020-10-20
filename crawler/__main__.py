"""CLI entrypoint: python3 -m crawler <url> [options]."""

import argparse
import asyncio
import json
import sys
from typing import List, Optional

from crawler.engine import AsyncCrawler


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="crawler",
        description="Concurrent asyncio web crawler and HTML metadata analyzer",
    )
    parser.add_argument("url", help="Starting URL to crawl")
    parser.add_argument("--max-depth", type=int, default=2, help="Maximum link depth (default: 2)")
    parser.add_argument("--max-pages", type=int, default=30, help="Maximum pages to fetch (default: 30)")
    parser.add_argument("--concurrency", type=int, default=5, help="Concurrent workers (default: 5)")
    parser.add_argument("--delay", type=float, default=0.0, help="Delay between requests in seconds")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Print report as JSON")

    args = parser.parse_args(argv)
    crawler = AsyncCrawler(
        max_depth=args.max_depth,
        max_pages=args.max_pages,
        concurrency=args.concurrency,
        delay_seconds=args.delay,
    )
    report = asyncio.run(crawler.crawl(args.url))

    if args.as_json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(f"Crawled {len(report.pages)} pages in {report.total_duration_ms:.1f} ms")
        for page in report.pages:
            status_label = str(page.status) if page.status else "ERR"
            title = page.metadata.title or "(no title)"
            print(f"  [{status_label}] (depth={page.depth}) {page.url} — {title}")
        if report.broken_pages:
            print(f"\nBroken links ({len(report.broken_pages)}):")
            for broken in report.broken_pages:
                print(f"  - {broken.url}: {broken.error}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
