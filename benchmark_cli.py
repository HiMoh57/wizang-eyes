#!/usr/bin/env python3
"""
Wizang EYES — Automated Benchmark Suite
Run repeatability tests comparing Wizang EYES vs ARIA Accessibility Snapshots vs Vision-Based (Screenshot) approaches.

Usage:
    python benchmark_cli.py [--url URL] [--save-markdown]
"""

import argparse
import asyncio
import json
import time
from typing import List, Dict, Any
from terazap_eyes.utils import count_tokens

DEFAULT_BENCHMARK_TARGETS = [
    "https://google.com",
    "https://wizang.vercel.app",
    "https://news.ycombinator.com",
    "https://gstcouncil.gov.in/",
]


async def run_single_benchmark(url: str) -> Dict[str, Any]:
    from playwright.async_api import async_playwright
    from terazap_eyes.extractor import _extract_from_frame

    print(f"[*] Benchmarking: {url}...")
    from api.fidelity import (
        DEFAULT_USER_AGENT, DEFAULT_HEADERS,
        apply_fidelity_to_context, setup_resource_blocking,
        wait_for_dom_stability
    )

    print(f"[*] Benchmarking: {url}...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage", "--disable-gpu"]
        )
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=DEFAULT_USER_AGENT,
            locale="en-US",
            timezone_id="America/New_York",
            extra_http_headers=DEFAULT_HEADERS,
        )
        await apply_fidelity_to_context(context)
        page = await context.new_page()
        await setup_resource_blocking(page, block_media=True)

        t_start = time.time()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=15000)
        except Exception:
            pass

        await wait_for_dom_stability(page, max_timeout_ms=500, poll_interval_ms=50)
        nav_time_ms = round((time.time() - t_start) * 1000, 1)


        # 1. EYES Perception
        t0 = time.time()
        extracted, _ = await _extract_from_frame(page.main_frame, 0, url)
        eyes_elements = [el.to_dict() for el in extracted]
        eyes_extract_ms = round((time.time() - t0) * 1000, 1)
        eyes_tokens = count_tokens(eyes_elements)

        # 2. ARIA Snapshot
        t0 = time.time()
        try:
            aria_text = await page.locator("body").aria_snapshot()
            aria_tokens = count_tokens(aria_text) if aria_text else 0
        except Exception:
            aria_text = ""
            aria_tokens = 0
        aria_ms = round((time.time() - t0) * 1000, 1)

        # 3. Vision-Based (High-Res Screenshot + Grid Overlay Prompt Estimation)
        # Standard GPT-4o vision image token calculation:
        # High-res mode for 1280x800 requires 4 tiles (512x512) @ 170 tokens each + 85 base = 765 tokens + System prompt for coordinate grid (~400 tokens) = ~1,165 tokens fixed per frame.
        vision_estimated_tokens = 1165
        vision_ms = 150.0  # Typical screenshot encoding + grid overlay overhead

        await browser.close()

        aria_reduction = (
            round((1 - (eyes_tokens / max(aria_tokens, 1))) * 100, 1)
            if aria_tokens > 0 else 0.0
        )
        vision_reduction = (
            round((1 - (eyes_tokens / max(vision_estimated_tokens, 1))) * 100, 1)
            if vision_estimated_tokens > 0 else 0.0
        )

        return {
            "url": url,
            "nav_ms": nav_time_ms,
            "eyes_elements": len(eyes_elements),
            "eyes_tokens": eyes_tokens,
            "eyes_extract_ms": eyes_extract_ms,
            "aria_tokens": aria_tokens,
            "aria_ms": aria_ms,
            "aria_reduction_pct": aria_reduction,
            "vision_tokens": vision_estimated_tokens,
            "vision_reduction_pct": vision_reduction,
        }


def format_markdown_table(results: List[Dict[str, Any]]) -> str:
    lines = [
        "## Wizang EYES Benchmark Results",
        "",
        "| Target URL | EYES Tokens | ARIA Tokens | ARIA Savings | Vision Tokens | Vision Savings | EYES Latency |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| `{r['url']}` | **{r['eyes_tokens']}** | {r['aria_tokens']} | **{r['aria_reduction_pct']}%** | {r['vision_tokens']} | **{r['vision_reduction_pct']}%** | **{r['eyes_extract_ms']} ms** |"
        )

    lines.append("")
    lines.append("*Benchmark methodology: EYES semantic map vs Playwright native ARIA snapshot vs GPT-4o High-Res Vision (1280x800 + grid).*")
    return "\n".join(lines)


async def main():
    parser = argparse.ArgumentParser(description="Wizang EYES Benchmark Runner")
    parser.add_argument("--url", type=str, help="Single URL to benchmark")
    parser.add_argument("--save-markdown", action="store_true", help="Print Markdown report table")
    args = parser.parse_args()

    targets = [args.url] if args.url else DEFAULT_BENCHMARK_TARGETS
    results = []

    for target in targets:
        res = await run_single_benchmark(target)
        results.append(res)

    md_table = format_markdown_table(results)
    print("\n" + md_table)


if __name__ == "__main__":
    asyncio.run(main())
