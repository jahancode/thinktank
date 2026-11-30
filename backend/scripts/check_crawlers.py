"""Bounded, read-only live parser checks. No DB writes or translation calls.

Run from backend: python scripts/check_crawlers.py --output ../CRAWLER-STATUS.json
Each source gets one listing page, at most six HTTP requests and 90 seconds.
"""

import argparse
import asyncio
import concurrent.futures
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


async def check(slug):
    from scripts.seed_sources import SOURCES_DATA
    from app.crawler.manager import _PARSER_REGISTRY

    source = next(s for s in SOURCES_DATA if s["slug"] == slug)
    parser = _PARSER_REGISTRY[slug](
        source["name"],
        source["base_url"],
        {
            **source.get("crawler_config", {}),
            "pagination": {"max_pages": 1},
            "delay_seconds": 0.25,
        },
    )
    requests = []
    original = parser._get_client

    def client():
        c = original()
        c.timeout = __import__("httpx").Timeout(15)

        async def on_request(request):
            if len(requests) >= 6:
                raise RuntimeError("Read-only probe request limit reached")
            requests.append(
                {"method": request.method, "url": str(request.url).split("?")[0]}
            )
            await asyncio.sleep(0.25)

        async def on_response(response):
            requests[-1]["status"] = response.status_code

        c.event_hooks = {"request": [on_request], "response": [on_response]}
        return c

    parser._get_client = client

    async def delay():
        await asyncio.sleep(0.25)

    parser._delay = delay
    original_urls = parser.get_list_urls
    parser.get_list_urls = lambda: original_urls()[:1]
    original_parse = parser.parse_list_page
    parser.parse_list_page = lambda html: original_parse(html)[:2]
    captured = []
    original_detail = parser.parse_detail_page

    def detail(html, url):
        result = original_detail(html, url)
        if result:
            captured.append(result)
        return result

    parser.parse_detail_page = detail
    original_fetch = parser._fetch_page

    async def fetch(client, url):
        if len(requests) >= 6:
            return None
        return await original_fetch(client, url)

    parser._fetch_page = fetch
    if slug == 'aei':
        # This optional decoder may perform its own HTTP calls outside httpx hooks.
        # Skip it in bounded probes; direct discovery remains recorded separately.
        return {'source':slug,'status':'failed','error':'AEI direct access is blocked and its optional Google News decoder is not exercised by this bounded probe','requests':[]}
    try:
        try:
            reports = await asyncio.wait_for(parser.run(), 75)
        except RuntimeError as exc:
            if "request limit" not in str(exc):
                raise
            reports = captured
        valid = [r for r in reports if r.title and r.url]
        full = [r for r in valid if len((r.content or "").split()) >= 150]
        status = "working" if full else "partial" if valid else "failed"
        if not valid and any(r.get("status") in (401, 403, 429) for r in requests):
            status = "blocked"
        return {
            "source": slug,
            "status": status,
            "reports": len(valid),
            "full_reports": len(full),
            "requests": requests,
            "samples": [
                {
                    "url": r.url,
                    "title": r.title,
                    "words": len((r.content or "").split()),
                    "date": str(r.published_at or ""),
                    "authors": r.authors,
                }
                for r in valid[:2]
            ],
        }
    except Exception as exc:
        return {
            "source": slug,
            "status": "failed",
            "error": type(exc).__name__ + ": " + str(exc),
            "requests": requests,
        }


def isolated(slug):
    try:
        result = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--source", slug],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf8",
            timeout=90,
        )
        return json.loads(result.stdout.strip().splitlines()[-1])
    except Exception as exc:
        return {"source": slug, "status": "failed", "error": str(exc)}


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--source")
    args.add_argument("--output", default="../CRAWLER-STATUS.json")
    opts = args.parse_args()
    if opts.source:
        print(json.dumps(asyncio.run(check(opts.source)), ensure_ascii=True))
    else:
        from app.crawler.manager import _PARSER_REGISTRY

        previous = {}
        if Path(opts.output).exists():
            previous = {
                r["source"]: r
                for r in json.loads(Path(opts.output).read_text(encoding="utf8")).get(
                    "results", []
                )
            }
        results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            futures = {
                pool.submit(isolated, slug): slug for slug in sorted(_PARSER_REGISTRY)
            }
            for future in concurrent.futures.as_completed(futures):
                row = future.result()
                if row["source"] in previous:
                    old = previous[row["source"]]
                    row["observed_statuses"] = sorted(
                        set(
                            old.get("observed_statuses", [old["status"]])
                            + [row["status"]]
                        )
                    )
                results.append(row)
                Path(opts.output).write_text(
                    json.dumps(
                        {
                            "checked_at": datetime.now(timezone.utc).isoformat(),
                            "method": "one page, max six HTTP requests, 90s per source; working requires a body of at least 150 words",
                            "results": sorted(results, key=lambda x: x["source"]),
                        },
                        indent=2,
                        ensure_ascii=False,
                    ),
                    encoding="utf8",
                )
                print(row["source"], row["status"], row.get("error", ""), flush=True)
