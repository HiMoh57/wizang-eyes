import asyncio
import json
import time
import base64
import tiktoken
from playwright.async_api import async_playwright
from groq import Groq

enc = tiktoken.get_encoding("cl100k_base")
client = Groq(api_key="")

DESKTOP_VIEWPORT = {"width": 1280, "height": 800}
RUNS = 3

# ─────────────────────────────────────────
# 50 TASKS — url, instruction, expected text
# ─────────────────────────────────────────
TASKS = [
    # GitHub (4)
    ("https://github.com",                        "Click Sign in",                  "Sign in"),
    ("https://github.com",                        "Click Pricing",                  "Pricing"),
    ("https://github.com",                        "Click Sign up",                  "Sign up"),
    ("https://github.com",                        "Click Solutions",                "Solutions"),

    # Wikipedia (3)
    ("https://wikipedia.org",                     "Click the English link",         "English"),
    ("https://en.wikipedia.org/wiki/Main_Page",   "Click the search input",         "Search Wikipedia"),
    ("https://en.wikipedia.org/wiki/Main_Page",   "Click Contents",                 "Contents"),

    # Wizang (5)
    ("https://wizang.vercel.app",                 "Click Platform",                 "Platform"),
    ("https://wizang.vercel.app",                 "Click Pricing",                  "Pricing"),
    ("https://wizang.vercel.app",                 "Click Sign In",                  "Sign In"),
    ("https://wizang.vercel.app",                 "Click Documentation",            "Documentation"),
    ("https://wizang.vercel.app",                 "Click Start Verifying",          "Start Verifying"),

    # GST Council (1)
    ("https://gstcouncil.gov.in",                 "Click Officers Login",           "OFFICER'S LOGIN"),

    # Hacker News (5)
    ("https://news.ycombinator.com",              "Click login",                    "login"),
    ("https://news.ycombinator.com",              "Click ask",                      "ask"),
    ("https://news.ycombinator.com",              "Click new",                      "new"),
    ("https://news.ycombinator.com",              "Click show",                     "show"),
    ("https://news.ycombinator.com",              "Click jobs",                     "jobs"),

    # Playwright (3)
    ("https://playwright.dev",                    "Click Get Started",              "Get started"),
    ("https://playwright.dev",                    "Click Docs",                     "Docs"),
    ("https://playwright.dev",                    "Click MCP",                      "MCP"),

    # Groq (3)
    ("https://groq.com",                          "Click start building",           "Start Building"),
    ("https://groq.com",                          "Click Pricing",                  "Pricing"),
    ("https://groq.com",                          "Click Enterprises",              "Enterprises"),
    
    # Hugging Face (2)
    ("https://huggingface.co",                    "Click Sign Up",                  "Sign Up"),
    ("https://huggingface.co",                    "Click Pricing",                  "Pricing"),

    # Anthropic (3)
    ("https://anthropic.com",                     "Click Research",                 "Research"),
    ("https://anthropic.com",                     "Click News",                     "News"),
    ("https://anthropic.com",                     "Click Claude",                   "Claude"),

    # MDN (2)
    ("https://mozilla.org",                       "Click Products",                  "Products"),
    ("https://mozilla.org",                       "Click About Us",                  "About us"),

    # Python Docs (3)
    ("https://docs.python.org/3/",                "Click Tutorial",                 "Tutorial"),
    ("https://docs.python.org/3/",                "Click What's New",               "What's New"),
    ("https://docs.python.org/3/",                "Click Library Reference",        "Library Reference"),

    # DuckDuckGo (2)
    ("https://duckduckgo.com",                    "Click the search box",           "Search"),
    ("https://duckduckgo.com",                    "Click Ask AI",                   "Ask AI"),

    # Vercel (3)
    ("https://vercel.com",                        "Click Deploy Now",               "Deploy Now"),
    ("https://vercel.com",                        "Click Pricing",                  "Pricing"),
    ("https://vercel.com",                        "Click Enterprise",               "Enterprise"),
    
    # Tailwind CSS (2)
    ("https://tailwindcss.com",                   "Click Get Started",              "Get Started"),
    ("https://tailwindcss.com",                   "Click Docs",                     "Docs"),

    # Next.js (2)
    ("https://nextjs.org",                        "Click Get Started",              "Get Started"),
    ("https://nextjs.org",                        "Click Learn",                    "Learn"),

    # GST Gov (2)
    ("https://www.gst.gov.in",                    "Click the GST Law link",         "GST Law"),
    ("https://www.gst.gov.in",                    "Click Help and tax payer facilities",                    "Help and TaxPayer Facilities"),

]

# ─────────────────────────────────────────
# EXTRACTION
# ─────────────────────────────────────────
EXTRACT_JS = """
() => {
    const interactive = [];
    const seen = new Set();
    const vh = window.innerHeight;
    const vw = window.innerWidth;
    const selectors = 'button, a, input, textarea, select, [role="button"], h1, h2, h3';

    function normalizeText(text) {
        return text
            .replace(/[\\u2018\\u2019]/g, "'")
            .replace(/[\\u201C\\u201D]/g, '"')
            .replace(/\\u2013|\\u2014/g, '-')
            .replace(/\\u00A0/g, ' ')
            .trim();
    }

    document.querySelectorAll(selectors).forEach(el => {
        const rect = el.getBoundingClientRect();
        const rawText = el.innerText?.trim() || el.placeholder || el.getAttribute("aria-label") || '';
        const text = normalizeText(rawText);
        const key = `${text}-${Math.round(rect.x)}-${Math.round(rect.y)}`;

        if (rect.width > 0 && rect.height > 0 && text !== '' &&
            rect.y >= 0 && rect.y <= vh &&
            rect.x >= 0 && rect.x <= vw &&
            !seen.has(key)) {
            seen.add(key);

            const tag = el.tagName.toLowerCase();
            let elType;
            if (tag === 'textarea') elType = 'textarea';
            else if (tag === 'input' && (el.type === 'submit' || el.type === 'button')) elType = 'button';
            else if (tag === 'input' && el.type === 'search') elType = 'searchbox';
            else if (tag === 'input') elType = 'input';
            else if (tag === 'button') elType = 'button';
            else if (tag === 'a') elType = 'link';
            else if (tag === 'select') elType = 'dropdown';
            else if (['h1','h2','h3'].includes(tag)) elType = 'heading';
            else elType = tag;

            interactive.push({
                t: elType,
                tx: text.slice(0, 50),
                x: Math.round(rect.x),
                y: Math.round(rect.y)
            });
        }
    });
    return interactive;
}
"""

async def extract_all(url):
    """Extract all three representations. Uses load + 3s fixed wait — Stage 5.5 finding."""
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        context = await browser.new_context(viewport=DESKTOP_VIEWPORT)
        page = await context.new_page()

        try:
            await page.goto(url, wait_until="load", timeout=20000)
        except Exception as e:
            print(f"    ⚠️ Navigation issue: {e}")

        await page.wait_for_timeout(3000)

        # 1. Semantic Map
        elements = []
        for attempt in range(3):
            try:
                elements = await page.evaluate(EXTRACT_JS)
                break
            except:
                if attempt < 2:
                    await asyncio.sleep(2)

        # 2. ARIA Snapshot
        try:
            aria = await page.locator("body").aria_snapshot()
        except:
            aria = ""

        # 3. Screenshot
        try:
            screenshot_bytes = await page.screenshot()
            screenshot_b64 = base64.b64encode(screenshot_bytes).decode("utf-8")
        except:
            screenshot_b64 = ""

        await browser.close()
        return elements, aria, screenshot_b64


# ─────────────────────────────────────────
# LLM PREDICTIONS
# ─────────────────────────────────────────
def predict_semantic(elements, task):
    prompt = f"""You are a browser agent.

Task: {task}

Semantic map (t=type, tx=text, x/y=coordinates):
{json.dumps(elements, indent=2)}

Types: textarea/searchbox/input=type here, button/link=click

Reply with ONLY valid JSON:
{{"action": "click", "x": 123, "y": 456, "element": "element text"}}
OR
{{"action": "type", "x": 123, "y": 456, "text": "text to type", "element": "element text"}}"""

    start = time.time()
    response = client.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=80
    )
    latency = round(time.time() - start, 2)
    raw = response.choices[0].message.content.strip()
    clean = raw.replace("```json", "").replace("```", "").strip()
    tokens = len(enc.encode(json.dumps(elements)))
    return json.loads(clean), tokens, latency


def predict_aria(aria, task):
    prompt = f"""You are a browser agent.

Task: {task}

ARIA snapshot of the page:
{aria}

Reply with ONLY valid JSON using the element's text label, no coordinates:
{{"action": "click", "target": "exact element text"}}
OR
{{"action": "type", "target": "exact element text", "text": "text to type"}}"""

    start = time.time()
    response = client.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=80
    )
    latency = round(time.time() - start, 2)
    raw = response.choices[0].message.content.strip()
    clean = raw.replace("```json", "").replace("```", "").strip()
    tokens = len(enc.encode(aria))
    return json.loads(clean), tokens, latency


def predict_screenshot(image_b64, task):
    prompt = f"""You are a browser agent looking at a screenshot.

Task: {task}

Identify the correct element and return its approximate coordinates.
Reply with ONLY valid JSON:
{{"action": "click", "x": 123, "y": 456, "element": "element text"}}"""

    start = time.time()
    response = client.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        messages=[{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_b64}"}},
                {"type": "text", "text": prompt}
            ]
        }],
        max_tokens=80
    )
    latency = round(time.time() - start, 2)
    raw = response.choices[0].message.content.strip()
    clean = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(clean), latency


# ─────────────────────────────────────────
# SUCCESS CHECKS
# ─────────────────────────────────────────
def check_semantic(prediction, elements, expected_text):
    try:
        element_text = prediction.get("element", "").lower()
        if expected_text.lower() in element_text:
            return True
        pred_x = prediction.get("x", -1)
        pred_y = prediction.get("y", -1)
        for el in elements:
            if expected_text.lower() in el["tx"].lower():
                if abs(el["x"] - pred_x) <= 20 and abs(el["y"] - pred_y) <= 20:
                    return True
        return False
    except:
        return False


def check_aria(prediction, expected_text):
    try:
        target = prediction.get("target", "").lower()
        return expected_text.lower() in target
    except:
        return False


def check_screenshot(prediction, elements, expected_text):
    try:
        element_text = prediction.get("element", "").lower()
        if expected_text.lower() in element_text:
            return True
        pred_x = prediction.get("x", -1)
        pred_y = prediction.get("y", -1)
        for el in elements:
            if expected_text.lower() in el["tx"].lower():
                if abs(el["x"] - pred_x) <= 30 and abs(el["y"] - pred_y) <= 30:
                    return True
        return False
    except:
        return False


# ─────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────
async def main():
    all_results = []
    cache = {}

    print(f"Stage 6 — Large-Scale Evaluation")
    print(f"Tasks: {len(TASKS)} | Runs per task: {RUNS} | Total LLM calls: {len(TASKS) * RUNS * 3}")
    print(f"Viewport: {DESKTOP_VIEWPORT['width']}x{DESKTOP_VIEWPORT['height']} | Wait: load + 3s")
    print(f"{'='*70}")

    for idx, (url, task, expected) in enumerate(TASKS):
        print(f"\n[{idx+1}/{len(TASKS)}] {url}")
        print(f"  Task: {task}")

        if url not in cache:
            print(f"  Loading page...")
            elements, aria, screenshot_b64 = await extract_all(url)
            cache[url] = (elements, aria, screenshot_b64)
        else:
            elements, aria, screenshot_b64 = cache[url]

        sem_tokens = len(enc.encode(json.dumps(elements)))
        aria_tokens = len(enc.encode(aria)) if aria else 0
        print(f"  Tokens — Semantic: {sem_tokens}, ARIA: {aria_tokens}")

        sem_results, aria_results, sc_results = [], [], []

        for run in range(RUNS):
            # Semantic
            try:
                pred, tokens, latency = predict_semantic(elements, task)
                success = check_semantic(pred, elements, expected)
                sem_results.append({"success": success, "tokens": tokens, "latency": latency})
            except Exception as e:
                sem_results.append({"success": False, "tokens": sem_tokens, "latency": 0})

            # ARIA
            try:
                pred, tokens, latency = predict_aria(aria, task)
                success = check_aria(pred, expected)
                aria_results.append({"success": success, "tokens": tokens, "latency": latency})
            except Exception as e:
                aria_results.append({"success": False, "tokens": aria_tokens, "latency": 0})

            # Screenshot
            try:
                pred, latency = predict_screenshot(screenshot_b64, task)
                success = check_screenshot(pred, elements, expected)
                sc_results.append({"success": success, "latency": latency})
            except Exception as e:
                sc_results.append({"success": False, "latency": 0})

        row = {
            "url": url,
            "task": task,
            "expected": expected,
            "semantic": {
                "success_rate": sum(r["success"] for r in sem_results) / RUNS,
                "avg_tokens": sum(r["tokens"] for r in sem_results) / RUNS,
                "avg_latency": round(sum(r["latency"] for r in sem_results) / RUNS, 2),
            },
            "aria": {
                "success_rate": sum(r["success"] for r in aria_results) / RUNS,
                "avg_tokens": sum(r["tokens"] for r in aria_results) / RUNS,
                "avg_latency": round(sum(r["latency"] for r in aria_results) / RUNS, 2),
            },
            "screenshot": {
                "success_rate": sum(r["success"] for r in sc_results) / RUNS,
                "avg_latency": round(sum(r["latency"] for r in sc_results) / RUNS, 2),
            }
        }

        all_results.append(row)

        print(f"  Semantic: {row['semantic']['success_rate']*100:.0f}% | "
              f"ARIA: {row['aria']['success_rate']*100:.0f}% | "
              f"Screenshot: {row['screenshot']['success_rate']*100:.0f}%")

        # Save incrementally — don't lose data if it crashes mid-run
        with open("stage6_results_incremental.json", "w") as f:
            json.dump(all_results, f, indent=2)

    # ── FINAL SUMMARY ──
    sem_overall   = sum(r["semantic"]["success_rate"]    for r in all_results) / len(all_results)
    aria_overall  = sum(r["aria"]["success_rate"]        for r in all_results) / len(all_results)
    sc_overall    = sum(r["screenshot"]["success_rate"]  for r in all_results) / len(all_results)
    sem_tok_avg   = sum(r["semantic"]["avg_tokens"]      for r in all_results) / len(all_results)
    aria_tok_avg  = sum(r["aria"]["avg_tokens"]          for r in all_results) / len(all_results)
    sem_lat_avg   = sum(r["semantic"]["avg_latency"]     for r in all_results) / len(all_results)
    aria_lat_avg  = sum(r["aria"]["avg_latency"]         for r in all_results) / len(all_results)
    sc_lat_avg    = sum(r["screenshot"]["avg_latency"]   for r in all_results) / len(all_results)

    # Failures
    sem_failures  = [(r["url"], r["task"]) for r in all_results if r["semantic"]["success_rate"] < 0.5]
    aria_failures = [(r["url"], r["task"]) for r in all_results if r["aria"]["success_rate"] < 0.5]
    sc_failures   = [(r["url"], r["task"]) for r in all_results if r["screenshot"]["success_rate"] < 0.5]

    print(f"\n\n{'='*70}")
    print(f"STAGE 6 — LARGE-SCALE EVALUATION RESULTS")
    print(f"{'='*70}")
    print(f"  Tasks: {len(TASKS)} | Runs per task: {RUNS} | Total runs: {len(TASKS) * RUNS}")
    print(f"\n{'Metric':<30} {'Semantic':>10} {'ARIA':>10} {'Screenshot':>12}")
    print(f"{'-'*65}")
    print(f"{'Accuracy':<30} {sem_overall*100:>9.1f}% {aria_overall*100:>9.1f}% {sc_overall*100:>11.1f}%")
    print(f"{'Avg tokens':<30} {sem_tok_avg:>10.0f} {aria_tok_avg:>10.0f} {'N/A':>12}")
    print(f"{'Avg latency (s)':<30} {sem_lat_avg:>10.2f} {aria_lat_avg:>10.2f} {sc_lat_avg:>12.2f}")
    print(f"{'Tasks failed (<50%)':<30} {len(sem_failures):>10} {len(aria_failures):>10} {len(sc_failures):>12}")

    print(f"\n{'='*70}")
    print(f"TOKEN EFFICIENCY")
    print(f"{'='*70}")
    print(f"  Semantic avg:  {sem_tok_avg:.0f} tokens")
    print(f"  ARIA avg:      {aria_tok_avg:.0f} tokens")
    print(f"  Semantic vs ARIA: {aria_tok_avg/sem_tok_avg:.1f}x fewer tokens")

    if sem_failures:
        print(f"\n{'='*70}")
        print(f"SEMANTIC FAILURES (success rate < 50%)")
        print(f"{'='*70}")
        for url, task in sem_failures:
            print(f"  {url} — {task}")

    with open("stage6_results_final.json", "w") as f:
        json.dump({
            "summary": {
                "tasks": len(TASKS),
                "runs_per_task": RUNS,
                "semantic": {"accuracy": sem_overall, "avg_tokens": sem_tok_avg, "avg_latency": sem_lat_avg},
                "aria":     {"accuracy": aria_overall, "avg_tokens": aria_tok_avg, "avg_latency": aria_lat_avg},
                "screenshot":{"accuracy": sc_overall, "avg_latency": sc_lat_avg}
            },
            "results": all_results
        }, f, indent=2)
    print(f"\n  Final results → stage6_results_final.json")


asyncio.run(main())