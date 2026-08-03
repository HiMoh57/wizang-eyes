import asyncio
import json
import time
import base64
import tiktoken
from playwright.async_api import async_playwright
from groq import Groq

enc = tiktoken.get_encoding("cl100k_base")
client = Groq(api_key="")

# ─────────────────────────────────────────
# 13 TASKS — url, instruction, expected text
# ─────────────────────────────────────────
TASKS = [
    ("https://gstcouncil.gov.in",                 "Click Officers Login",       "OFFICER'S LOGIN"),  # FIXED: straight apostrophe
    ("https://github.com",                        "Click Pricing",              "Pricing"),
    ("https://wikipedia.org",                     "Click the English link",     "English"),
    ("https://wizang.vercel.app",                 "Click Sign In",              "Sign In"),
    ("https://wizang.vercel.app",                 "Click Documentation",        "Documentation"),
    ("https://news.ycombinator.com",              "Click ask",                  "ask"),
    ("https://playwright.dev",                    "Click MCP",                  "MCP"),
    ("https://playwright.dev",                    "Click Docs",                 "Docs"),
    ("https://groq.com",                          "Click Enterprises",          "Enterprises"),
    ("https://groq.com",                          "Click Pricing",              "Pricing"),
    ("https://huggingface.co",                    "Click Pricing",              "Pricing"),
    ("https://anthropic.com",                     "Click Research",             "Research"),
    ("https://anthropic.com",                     "Click News",                 "News")
]

RUNS = 3

# ─────────────────────────────────────────
# EXTRACT REPRESENTATIONS (once per URL)
# ─────────────────────────────────────────
async def extract_all(url):
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle")

        # 1. Semantic Map
        for attempt in range(3):
            try:
                await page.wait_for_load_state("networkidle", timeout=8000)
                elements = await page.evaluate("""
                    () => {
                        const interactive = [];
                        const seen = new Set();
                        const vh = window.innerHeight;
                        const vw = window.innerWidth;
                        const selectors = 'button, a, input, textarea, select, [role="button"], h1, h2, h3';

                        // NEW: Unicode normalization fix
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
                            const text = normalizeText(rawText);  // FIXED: normalize before using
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
                """)
                break
            except:
                if attempt < 2:
                    await asyncio.sleep(2)
                else:
                    elements = []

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
# LLM CALLS — three separate formats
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
# SUCCESS CHECKS — prediction only, no execution
# ─────────────────────────────────────────
def check_semantic(prediction, elements, expected_text):
    try:
        pred_x = prediction.get("x", -1)
        pred_y = prediction.get("y", -1)
        element_text = prediction.get("element", "").lower()
        if expected_text.lower() in element_text:
            return True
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
# MAIN BENCHMARK
# ─────────────────────────────────────────
async def main():
    all_results = []
    cache = {}

    for idx, (url, task, expected) in enumerate(TASKS):
        print(f"\n[{idx+1}/{len(TASKS)}] {url} — {task}")

        if url not in cache:
            print(f"  Loading page...")
            elements, aria, screenshot_b64 = await extract_all(url)
            cache[url] = (elements, aria, screenshot_b64)
        else:
            elements, aria, screenshot_b64 = cache[url]

        sem_tokens = len(enc.encode(json.dumps(elements)))
        aria_tokens = len(enc.encode(aria))

        print(f"  Tokens — Semantic: {sem_tokens}, ARIA: {aria_tokens}")

        sem_results, aria_results, sc_results = [], [], []

        for run in range(RUNS):
            try:
                pred, tokens, latency = predict_semantic(elements, task)
                success = check_semantic(pred, elements, expected)
                sem_results.append({"success": success, "tokens": tokens, "latency": latency, "pred": pred})
            except Exception as e:
                sem_results.append({"success": False, "tokens": sem_tokens, "latency": 0, "pred": {}})

            try:
                pred, tokens, latency = predict_aria(aria, task)
                success = check_aria(pred, expected)
                aria_results.append({"success": success, "tokens": tokens, "latency": latency, "pred": pred})
            except Exception as e:
                aria_results.append({"success": False, "tokens": aria_tokens, "latency": 0, "pred": {}})

            try:
                pred, tokens, latency = predict_screenshot(screenshot_b64, task)
                success = check_screenshot(pred, elements, expected)
                sc_results.append({"success": success, "tokens": tokens, "latency": latency, "pred": pred})
            except Exception as e:
                sc_results.append({"success": False, "tokens": tokens, "latency": 0, "pred": {}})

        row = {
            "url": url,
            "task": task,
            "expected": expected,
            "semantic": {
                "success_rate": sum(r["success"] for r in sem_results) / RUNS,
                "avg_tokens": sum(r["tokens"] for r in sem_results) / RUNS,
                "avg_latency": round(sum(r["latency"] for r in sem_results) / RUNS, 2),
                "runs": sem_results
            },
            "aria": {
                "success_rate": sum(r["success"] for r in aria_results) / RUNS,
                "avg_tokens": sum(r["tokens"] for r in aria_results) / RUNS,
                "avg_latency": round(sum(r["latency"] for r in aria_results) / RUNS, 2),
                "runs": aria_results
            },
            "screenshot": {
                "success_rate": sum(r["success"] for r in sc_results) / RUNS,
                "avg_latency": round(sum(r["latency"] for r in sc_results) / RUNS, 2),
                "runs": sc_results
            }
        }

        all_results.append(row)

        sem_sr = row["semantic"]["success_rate"]
        aria_sr = row["aria"]["success_rate"]
        sc_sr = row["screenshot"]["success_rate"]
        print(f"  Semantic: {sem_sr*100:.0f}% | ARIA: {aria_sr*100:.0f}% | Screenshot: {sc_sr*100:.0f}%")

    # ── FINAL SUMMARY ──
    print(f"\n\n{'='*65}")
    print(f"STAGE 4A BENCHMARK — PREDICTION ACCURACY (POST UNICODE FIX)")
    print(f"{'='*65}")
    print(f"{'Task':<30} {'Sem':>6} {'ARIA':>6} {'Shot':>6} {'SemTok':>8} {'ARIATok':>9}")
    print(f"{'-'*65}")

    for row in all_results:
        task_short = row["task"][:29]
        s = row["semantic"]
        a = row["aria"]
        sc = row["screenshot"]
        print(f"{task_short:<30} {s['success_rate']*100:>5.0f}% {a['success_rate']*100:>5.0f}% "
              f"{sc['success_rate']*100:>5.0f}% {s['avg_tokens']:>8.0f} {a['avg_tokens']:>9.0f}")

    sem_overall = sum(r["semantic"]["success_rate"] for r in all_results) / len(all_results)
    aria_overall = sum(r["aria"]["success_rate"] for r in all_results) / len(all_results)
    sc_overall = sum(r["screenshot"]["success_rate"] for r in all_results) / len(all_results)
    sem_tok_avg = sum(r["semantic"]["avg_tokens"] for r in all_results) / len(all_results)
    aria_tok_avg = sum(r["aria"]["avg_tokens"] for r in all_results) / len(all_results)
    sem_lat_avg = sum(r["semantic"]["avg_latency"] for r in all_results) / len(all_results)
    aria_lat_avg = sum(r["aria"]["avg_latency"] for r in all_results) / len(all_results)
    sc_lat_avg = sum(r["screenshot"]["avg_latency"] for r in all_results) / len(all_results)

    print(f"{'-'*65}")
    print(f"{'OVERALL':<30} {sem_overall*100:>5.0f}% {aria_overall*100:>5.0f}% {sc_overall*100:>5.0f}%")

    print(f"\n{'='*65}")
    print(f"TOKEN EFFICIENCY")
    print(f"{'='*65}")
    print(f"  Semantic avg:  {sem_tok_avg:.0f} tokens")
    print(f"  ARIA avg:      {aria_tok_avg:.0f} tokens")
    print(f"  Screenshot:    ~1334 tokens (standardized baseline)")
    print(f"\n  Semantic vs ARIA:       {aria_tok_avg/sem_tok_avg:.1f}x fewer tokens")
    print(f"  Semantic vs Screenshot: {1334/sem_tok_avg:.1f}x fewer tokens")

    print(f"\n{'='*65}")
    print(f"LATENCY")
    print(f"{'='*65}")
    print(f"  Semantic avg latency:    {sem_lat_avg:.2f}s")
    print(f"  ARIA avg latency:        {aria_lat_avg:.2f}s")
    print(f"  Screenshot avg latency:  {sc_lat_avg:.2f}s")

    with open("stage4a_results_fixed.json", "w") as f:
        json.dump(all_results, f, indent=2)
    print(f"\n  Full results → stage4a_results_fixed.json")


asyncio.run(main())