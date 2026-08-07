#!/usr/bin/env python3
"""
benchmark_runner.py — Real-Time Objective Benchmark Suite for Wizang EYES

Evaluates Wizang EYES across diverse modern web architectures:
- E-commerce & Bot-protected (Amazon, Shopify Store)
- Dynamic SPAs (GitHub, Reddit)
- Dense Document & Knowledge (Wikipedia, Stripe Docs, Hacker News)

North-Star Metrics Computed:
- Perception Success Rate (%)
- Median Latency (ms)
- P95 Latency (ms)
- Extracted Elements & Token Savings
- Failure Rate by Website & Category
"""

from __future__ import annotations
import argparse
import asyncio
import json
import statistics
import time
from dataclasses import dataclass, asdict
from typing import List, Dict, Any, Optional

from playwright.async_api import async_playwright
from api.browser_pool import BrowserPool
from api.engines.perceive import perceive

BENCHMARK_TARGETS = [
    {"name": "Wikipedia", "url": "https://en.wikipedia.org/wiki/Artificial_intelligence", "category": "Dense Content"},
    {"name": "Hacker News", "url": "https://news.ycombinator.com", "category": "Link Aggregator"},
    {"name": "GitHub", "url": "https://github.com", "category": "Modern Web App"},
    {"name": "Shopify Store", "url": "https://demo.vercel.store", "category": "E-Commerce SPA"},
    {"name": "Reddit", "url": "https://www.reddit.com", "category": "Heavy Dynamic SPA"},
    {"name": "Stripe Docs", "url": "https://docs.stripe.com", "category": "Developer Docs"},
    {"name": "Amazon", "url": "https://www.amazon.com", "category": "Bot-Protected Enterprise"},
]

BOT_CHALLENGE_KEYWORDS = [
    "captcha", "robot", "human verification", "continue shopping",
    "access denied", "cloudflare", "turnstile", "pardon our interruption"
]


@dataclass
class SiteBenchmarkResult:
    name: str
    url: str
    category: str
    status: str              # SUCCESS, BOT_CHALLENGE, TIMEOUT, ERROR
    element_count: int
    eyes_tokens: int
    nav_ms: float
    wait_ms: float
    extract_ms: float
    total_ms: float
    error_detail: Optional[str] = None


def is_bot_challenge(elements: list[dict]) -> bool:
    """Detects if page returned a bot challenge / captcha page instead of actual site."""
    if len(elements) <= 3:
        all_text = " ".join(el.get("tx", "").lower() for el in elements)
        if any(kw in all_text for kw in BOT_CHALLENGE_KEYWORDS):
            return True
    return False


async def run_benchmark_for_site(
    site: dict,
    browser_pool: BrowserPool,
    include_aria: bool = False
) -> SiteBenchmarkResult:
    name = site["name"]
    url = site["url"]
    category = site["category"]
    print(f"[*] Testing {name.ljust(15)} -> {url}...")

    t0 = time.time()
    try:
        res = await perceive(
            url=url,
            browser_pool=browser_pool,
            viewport_width=1280,
            viewport_height=800,
            include_frames=True,
            extra_wait_ms=0,
            block_media=True,
            wait_until="domcontentloaded",
            include_aria=include_aria,
        )
        total_time = res.extraction_time_ms

        timing = res.timing
        nav_ms = timing.navigate_ms if timing else 0.0
        wait_ms = timing.wait_ms if timing else 0.0
        extract_ms = timing.extract_ms if timing else 0.0

        # Determine status
        if res.errors and not res.elements:
            status = "TIMEOUT" if "timeout" in str(res.errors).lower() else "ERROR"
            error_detail = "; ".join(res.errors)
        elif is_bot_challenge(res.elements):
            status = "BOT_CHALLENGE"
            error_detail = "Bot challenge / CAPTCHA page detected"
        elif res.element_count > 0:
            status = "SUCCESS"
            error_detail = None
        else:
            status = "EMPTY_DOM"
            error_detail = "0 elements extracted"

        return SiteBenchmarkResult(
            name=name,
            url=url,
            category=category,
            status=status,
            element_count=res.element_count,
            eyes_tokens=res.tokens,
            nav_ms=nav_ms,
            wait_ms=wait_ms,
            extract_ms=extract_ms,
            total_ms=total_time,
            error_detail=error_detail
        )

    except Exception as e:
        elapsed = round((time.time() - t0) * 1000, 1)
        return SiteBenchmarkResult(
            name=name,
            url=url,
            category=category,
            status="ERROR",
            element_count=0,
            eyes_tokens=0,
            nav_ms=0.0,
            wait_ms=0.0,
            extract_ms=0.0,
            total_ms=elapsed,
            error_detail=str(e)
        )


def calculate_north_star_metrics(results: List[SiteBenchmarkResult]) -> Dict[str, Any]:
    total_sites = len(results)
    successes = [r for r in results if r.status == "SUCCESS"]
    challenges = [r for r in results if r.status == "BOT_CHALLENGE"]
    failures = [r for r in results if r.status in ("TIMEOUT", "ERROR", "EMPTY_DOM")]

    success_rate = round((len(successes) / max(total_sites, 1)) * 100, 1)
    challenge_rate = round((len(challenges) / max(total_sites, 1)) * 100, 1)
    failure_rate = round((len(failures) / max(total_sites, 1)) * 100, 1)

    latencies = [r.total_ms for r in results]
    extract_latencies = [r.extract_ms for r in results if r.extract_ms > 0]

    median_latency = round(statistics.median(latencies), 1) if latencies else 0.0
    mean_latency = round(statistics.mean(latencies), 1) if latencies else 0.0
    
    # Calculate P95 latency
    if len(latencies) >= 2:
        sorted_latencies = sorted(latencies)
        p95_idx = int(len(sorted_latencies) * 0.95)
        p95_latency = round(sorted_latencies[min(p95_idx, len(sorted_latencies) - 1)], 1)
    else:
        p95_latency = median_latency

    median_extract_ms = round(statistics.median(extract_latencies), 1) if extract_latencies else 0.0

    return {
        "total_targets": total_sites,
        "perception_success_rate_pct": success_rate,
        "bot_challenge_rate_pct": challenge_rate,
        "failure_rate_pct": failure_rate,
        "median_total_latency_ms": median_latency,
        "p95_total_latency_ms": p95_latency,
        "mean_total_latency_ms": mean_latency,
        "median_extract_ms": median_extract_ms,
    }


def generate_markdown_report(results: List[SiteBenchmarkResult], metrics: Dict[str, Any]) -> str:
    lines = [
        "# Wizang EYES — Objective North-Star Benchmark Report",
        f"*Generated at: {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}*",
        "",
        "## 🎯 North-Star Summary",
        "",
        "| Metric | Result | Target Benchmark |",
        "|---|---|---|",
        f"| **Perception Success Rate** | **{metrics['perception_success_rate_pct']}%** | > 85% |",
        f"| **Median Total Latency** | **{metrics['median_total_latency_ms']} ms** | < 1,500 ms |",
        f"| **P95 Total Latency** | **{metrics['p95_total_latency_ms']} ms** | < 3,500 ms |",
        f"| **Median Extract Speed** | **{metrics['median_extract_ms']} ms** | < 25 ms |",
        f"| **Bot Challenge Rate** | **{metrics['bot_challenge_rate_pct']}%** | < 15% |",
        "",
        "## 📊 Breakdown by Website",
        "",
        "| Website | Category | Status | Elements | Nav (ms) | Wait (ms) | Extract (ms) | Total Latency | Notes |",
        "|---|---|---|---|---|---|---|---|---|",
    ]

    status_badges = {
        "SUCCESS": "✅ SUCCESS",
        "BOT_CHALLENGE": "⚠️ CHALLENGE",
        "TIMEOUT": "❌ TIMEOUT",
        "ERROR": "❌ ERROR",
        "EMPTY_DOM": "⚠️ EMPTY",
    }

    for r in results:
        badge = status_badges.get(r.status, r.status)
        notes = r.error_detail if r.error_detail else "Normal DOM"
        lines.append(
            f"| **{r.name}** | {r.category} | {badge} | {r.element_count} | {r.nav_ms} | {r.wait_ms} | {r.extract_ms} | **{r.total_ms} ms** | {notes} |"
        )

    lines.append("")
    lines.append("---")
    lines.append("*Methodology: Playwright Chromium pool with Stealth Layer, Resource Blocking (`block_media=True`), and Adaptive DOM Readiness (`extra_wait_ms=0`).*")
    return "\n".join(lines)


async def main():
    parser = argparse.ArgumentParser(description="Wizang EYES North-Star Benchmark Runner")
    parser.add_argument("--save-json", type=str, help="Save raw results to JSON file")
    parser.add_argument("--save-markdown", type=str, help="Save report to Markdown file")
    args = parser.parse_args()

    print("=" * 60)
    print("🚀 Wizang EYES — Running Objective Benchmark Suite")
    print("=" * 60)

    pool = BrowserPool(size=2)
    await pool.start()

    results: List[SiteBenchmarkResult] = []
    try:
        for site in BENCHMARK_TARGETS:
            res = await run_benchmark_for_site(site, pool)
            results.append(res)
    finally:
        await pool.stop()

    metrics = calculate_north_star_metrics(results)
    report_md = generate_markdown_report(results, metrics)

    print("\n" + report_md)

    if args.save_markdown:
        with open(args.save_markdown, "w", encoding="utf-8") as f:
            f.write(report_md)
        print(f"\n[+] Saved Markdown report to {args.save_markdown}")

    if args.save_json:
        data = {
            "metrics": metrics,
            "results": [asdict(r) for r in results]
        }
        with open(args.save_json, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print(f"[+] Saved JSON data to {args.save_json}")


if __name__ == "__main__":
    asyncio.run(main())
