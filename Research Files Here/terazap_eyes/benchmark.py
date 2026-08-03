# terazap_eyes/benchmark.py

"""
Terazap Eyes — Benchmark Runner

Reproduces the Stage 6 large-scale evaluation comparing:
  - Semantic Map (Terazap Eyes)
  - ARIA Snapshot
  - Screenshot (vision model)

Results from original evaluation:
  45 tasks × 3 runs across 15 diverse websites

  | Representation | Accuracy | Avg Tokens | Avg Latency |
  |----------------|----------|------------|-------------|
  | Semantic Map   |   84.5%  |    977     |    1.69s    |
  | ARIA Snapshot  |   82.2%  |   4615     |    5.14s    |
  | Screenshot     |   74.8%  |     —      |    2.70s    |

  Semantic Map: 4.7x fewer tokens than ARIA, 3.0x faster.
"""

from __future__ import annotations
import asyncio
import base64
import json
import time
from dataclasses import dataclass, field
from typing import Callable, Optional

from playwright.async_api import async_playwright

from .extractor import _EXTRACT_JS, _extract_from_frame
from .utils import count_tokens, parse_llm_action, check_prediction


@dataclass
class TaskResult:
    url: str
    task: str
    expected: str
    semantic: dict = field(default_factory=dict)
    aria: dict = field(default_factory=dict)
    screenshot: dict = field(default_factory=dict)


@dataclass
class BenchmarkSummary:
    total_tasks: int
    runs_per_task: int
    semantic_accuracy: float
    aria_accuracy: float
    screenshot_accuracy: float
    semantic_avg_tokens: float
    aria_avg_tokens: float
    semantic_avg_latency: float
    aria_avg_latency: float
    screenshot_avg_latency: float
    semantic_failures: list[tuple[str, str]]
    aria_failures: list[tuple[str, str]]
    screenshot_failures: list[tuple[str, str]]

    def print_table(self):
        print(f"\n{'='*65}")
        print(f"TERAZAP EYES BENCHMARK RESULTS")
        print(f"{'='*65}")
        print(f"Tasks: {self.total_tasks} | Runs per task: {self.runs_per_task}")
        print()
        print(f"{'Metric':<30} {'Semantic':>10} {'ARIA':>10} {'Screenshot':>12}")
        print(f"{'-'*65}")
        print(f"{'Accuracy':<30} "
              f"{self.semantic_accuracy*100:>9.1f}% "
              f"{self.aria_accuracy*100:>9.1f}% "
              f"{self.screenshot_accuracy*100:>11.1f}%")
        print(f"{'Avg tokens':<30} "
              f"{self.semantic_avg_tokens:>10.0f} "
              f"{self.aria_avg_tokens:>10.0f} "
              f"{'N/A':>12}")
        print(f"{'Avg latency (s)':<30} "
              f"{self.semantic_avg_latency:>10.2f} "
              f"{self.aria_avg_latency:>10.2f} "
              f"{self.screenshot_avg_latency:>12.2f}")
        print(f"{'Tasks failed (<50%)':<30} "
              f"{len(self.semantic_failures):>10} "
              f"{len(self.aria_failures):>10} "
              f"{len(self.screenshot_failures):>12}")
        print()
        print(f"TOKEN EFFICIENCY")
        if self.semantic_avg_tokens > 0:
            print(f"  Semantic vs ARIA:    "
                  f"{self.aria_avg_tokens/self.semantic_avg_tokens:.1f}x fewer tokens")
            print(f"  Semantic vs ARIA:    "
                  f"{self.aria_avg_latency/self.semantic_avg_latency:.1f}x faster")


async def _load_representations(url: str, viewport: dict) -> tuple:
    """Load all three representations from a single page visit."""
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        context = await browser.new_context(viewport=viewport)
        page = await context.new_page()

        try:
            await page.goto(url, wait_until="load", timeout=20000)
        except Exception:
            pass

        await page.wait_for_timeout(3000)

        # Semantic Map
        elements = []
        for attempt in range(3):
            try:
                elements_raw, _ = await _extract_from_frame(
                    page.main_frame, 0, url
                )
                elements = [el.__dict__ for el in elements_raw]
                break
            except Exception:
                if attempt < 2:
                    await asyncio.sleep(2)

        # ARIA Snapshot
        try:
            aria = await page.locator("body").aria_snapshot()
        except Exception:
            aria = ""

        # Screenshot
        try:
            screenshot_bytes = await page.screenshot()
            screenshot_b64 = base64.b64encode(screenshot_bytes).decode("utf-8")
        except Exception:
            screenshot_b64 = ""

        await browser.close()
        return elements, aria, screenshot_b64


async def run_benchmark(
    tasks: list[tuple[str, str, str]],
    semantic_llm_fn: Callable,
    aria_llm_fn: Callable,
    screenshot_llm_fn: Callable,
    runs: int = 3,
    viewport_width: int = 1280,
    viewport_height: int = 800,
    output_file: Optional[str] = None,
) -> BenchmarkSummary:
    """
    Run a full benchmark comparing Semantic Map, ARIA, and Screenshot.

    Args:
        tasks: List of (url, task_description, expected_text) tuples.
        semantic_llm_fn: fn(elements: list, task: str) -> dict
                         Returns action dict with "element" or "x"/"y" keys.
        aria_llm_fn:     fn(aria: str, task: str) -> dict
                         Returns action dict with "target" key.
        screenshot_llm_fn: fn(image_b64: str, task: str) -> dict
                           Returns action dict with "element" or "x"/"y" keys.
        runs:            Number of runs per task. Default 3.
        viewport_width:  Default 1280 (desktop).
        viewport_height: Default 800.
        output_file:     Optional path to save JSON results.

    Returns:
        BenchmarkSummary with accuracy, token, and latency statistics.

    Example:
        # See examples/run_benchmark.py for a complete working example.
        summary = asyncio.run(run_benchmark(
            tasks=[
                ("https://github.com", "Click Sign in", "Sign in"),
                ("https://wikipedia.org", "Click the English link", "English"),
            ],
            semantic_llm_fn=my_semantic_fn,
            aria_llm_fn=my_aria_fn,
            screenshot_llm_fn=my_screenshot_fn,
        ))
        summary.print_table()
    """
    viewport = {"width": viewport_width, "height": viewport_height}
    all_results: list[TaskResult] = []
    cache: dict[str, tuple] = {}

    for idx, (url, task, expected) in enumerate(tasks):
        print(f"\n[{idx+1}/{len(tasks)}] {url} — {task}")

        if url not in cache:
            print(f"  Loading page...")
            elements, aria, screenshot_b64 = await _load_representations(
                url, viewport
            )
            cache[url] = (elements, aria, screenshot_b64)
        else:
            elements, aria, screenshot_b64 = cache[url]

        sem_tokens = count_tokens(elements)
        aria_tokens = count_tokens(aria)
        print(f"  Tokens — Semantic: {sem_tokens}, ARIA: {aria_tokens}")

        sem_runs, aria_runs, sc_runs = [], [], []

        for _ in range(runs):
            # Semantic
            try:
                start = time.time()
                pred = semantic_llm_fn(elements, task)
                latency = round(time.time() - start, 2)
                success = check_prediction(pred, elements, expected)
                sem_runs.append({
                    "success": success,
                    "tokens": sem_tokens,
                    "latency": latency
                })
            except Exception:
                sem_runs.append({
                    "success": False, "tokens": sem_tokens, "latency": 0
                })

            # ARIA
            try:
                start = time.time()
                pred = aria_llm_fn(aria, task)
                latency = round(time.time() - start, 2)
                target = pred.get("target", "").lower() if pred else ""
                success = expected.lower() in target
                aria_runs.append({
                    "success": success,
                    "tokens": aria_tokens,
                    "latency": latency
                })
            except Exception:
                aria_runs.append({
                    "success": False, "tokens": aria_tokens, "latency": 0
                })

            # Screenshot
            try:
                start = time.time()
                pred = screenshot_llm_fn(screenshot_b64, task)
                latency = round(time.time() - start, 2)
                success = check_prediction(pred, elements, expected, tolerance_px=30)
                sc_runs.append({"success": success, "latency": latency})
            except Exception:
                sc_runs.append({"success": False, "latency": 0})

        result = TaskResult(
            url=url,
            task=task,
            expected=expected,
            semantic={
                "success_rate": sum(r["success"] for r in sem_runs) / runs,
                "avg_tokens": sem_tokens,
                "avg_latency": round(
                    sum(r["latency"] for r in sem_runs) / runs, 2
                )
            },
            aria={
                "success_rate": sum(r["success"] for r in aria_runs) / runs,
                "avg_tokens": aria_tokens,
                "avg_latency": round(
                    sum(r["latency"] for r in aria_runs) / runs, 2
                )
            },
            screenshot={
                "success_rate": sum(r["success"] for r in sc_runs) / runs,
                "avg_latency": round(
                    sum(r["latency"] for r in sc_runs) / runs, 2
                )
            }
        )
        all_results.append(result)

        print(f"  Semantic: {result.semantic['success_rate']*100:.0f}% | "
              f"ARIA: {result.aria['success_rate']*100:.0f}% | "
              f"Screenshot: {result.screenshot['success_rate']*100:.0f}%")

    # Compute summary
    n = len(all_results)
    results_dicts = [
        {
            "url": r.url, "task": r.task, "expected": r.expected,
            "semantic": r.semantic, "aria": r.aria, "screenshot": r.screenshot
        }
        for r in all_results
    ]

    summary = BenchmarkSummary(
        total_tasks=n,
        runs_per_task=runs,
        semantic_accuracy=sum(
            r.semantic["success_rate"] for r in all_results
        ) / n,
        aria_accuracy=sum(
            r.aria["success_rate"] for r in all_results
        ) / n,
        screenshot_accuracy=sum(
            r.screenshot["success_rate"] for r in all_results
        ) / n,
        semantic_avg_tokens=sum(
            r.semantic["avg_tokens"] for r in all_results
        ) / n,
        aria_avg_tokens=sum(
            r.aria["avg_tokens"] for r in all_results
        ) / n,
        semantic_avg_latency=sum(
            r.semantic["avg_latency"] for r in all_results
        ) / n,
        aria_avg_latency=sum(
            r.aria["avg_latency"] for r in all_results
        ) / n,
        screenshot_avg_latency=sum(
            r.screenshot["avg_latency"] for r in all_results
        ) / n,
        semantic_failures=[
            (r.url, r.task) for r in all_results
            if r.semantic["success_rate"] < 0.5
        ],
        aria_failures=[
            (r.url, r.task) for r in all_results
            if r.aria["success_rate"] < 0.5
        ],
        screenshot_failures=[
            (r.url, r.task) for r in all_results
            if r.screenshot["success_rate"] < 0.5
        ],
    )

    if output_file:
        with open(output_file, "w") as f:
            json.dump({"summary": summary.__dict__, "results": results_dicts},
                      f, indent=2)
        print(f"\n  Results saved → {output_file}")

    return summary