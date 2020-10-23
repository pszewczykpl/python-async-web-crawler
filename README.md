# Python Async Web Crawler

A concurrent `asyncio` web crawler and HTML metadata/link analyzer written in pure Python 3.8 using only the standard library.

## Features

- Breadth-first `asyncio` worker queue with configurable concurrency semaphore and rate delay
- URL normalization, fragment stripping, deduplication, and same-origin filtering
- HTML extraction of `<title>`, `<meta name="description">`, `<h1>`/`<h2>` headings, and `<a href>` links
- Broken link (4xx/5xx/network error) tracking with console or JSON output
- Self-contained `unittest` suite spinning up an in-process `ThreadingHTTPServer`

## Requirements

- Python 3.8+

## Usage

```bash
python3 -m crawler http://example.com --max-depth=2 --max-pages=20 --concurrency=5
python3 -m crawler http://example.com --json
```

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```
