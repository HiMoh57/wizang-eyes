import asyncio
import json
import tiktoken
from playwright.async_api import async_playwright

enc = tiktoken.get_encoding("cl100k_base")

def normalize_text(text):
    return (text
        .replace('\u2018', "'").replace('\u2019', "'")
        .replace('\u201C', '"').replace('\u201D', '"')
        .replace('\u2013', '-').replace('\u2014', '-')
        .replace('\u00A0', ' ')
        .strip())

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

# ─────────────────────────────────────────
# PART 1: Mobile/Responsive Layouts
# ─────────────────────────────────────────

DESKTOP_VIEWPORT = {"width": 1280, "height": 800}
MOBILE_VIEWPORT  = {"width": 390,  "height": 844}   # iPhone 14 dimensions

async def extract_at_viewport(url, viewport, label):
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        context = await browser.new_context(
            viewport=viewport,
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1" if viewport["width"] < 500 else "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = await context.new_page()
        await page.goto(url, wait_until="networkidle", timeout=20000)
        await page.wait_for_timeout(2000)

        elements = await page.evaluate(EXTRACT_JS)
        for el in elements:
            el["tx"] = normalize_text(el["tx"])

        tokens = len(enc.encode(json.dumps(elements)))
        await browser.close()
        return elements, tokens


async def test_responsive(url, site_label):
    print(f"\n{'='*70}")
    print(f"RESPONSIVE TEST: {site_label}")
    print(f"URL: {url}")
    print(f"{'='*70}")

    desktop_els, desktop_tokens = await extract_at_viewport(url, DESKTOP_VIEWPORT, "desktop")
    mobile_els, mobile_tokens   = await extract_at_viewport(url, MOBILE_VIEWPORT,  "mobile")

    desktop_texts = {el["tx"].lower() for el in desktop_els}
    mobile_texts  = {el["tx"].lower() for el in mobile_els}

    only_on_desktop = [t for t in desktop_texts if t not in mobile_texts]
    only_on_mobile  = [t for t in mobile_texts  if t not in desktop_texts]

    print(f"\n  Desktop — {len(desktop_els)} elements, {desktop_tokens} tokens")
    print(f"  Mobile  — {len(mobile_els)} elements, {mobile_tokens} tokens")
    print(f"\n  Elements ONLY on desktop (hidden on mobile): {len(only_on_desktop)}")
    for t in only_on_desktop[:5]:
        print(f"    '{t}'")
    print(f"\n  Elements ONLY on mobile (e.g. hamburger menu): {len(only_on_mobile)}")
    for t in only_on_mobile[:5]:
        print(f"    '{t}'")

    return {
        "url": url,
        "desktop": {"elements": len(desktop_els), "tokens": desktop_tokens},
        "mobile":  {"elements": len(mobile_els),  "tokens": mobile_tokens},
        "only_desktop": only_on_desktop[:10],
        "only_mobile":  only_on_mobile[:10]
    }


# ─────────────────────────────────────────
# PART 2: Persistent SPA Apps
# Compare wait strategies on apps that never reach networkidle
# ─────────────────────────────────────────

async def try_wait_strategy(page, strategy, timeout_ms=15000):
    """Try a specific wait strategy, return how long it took and whether it succeeded."""
    import time
    start = time.time()
    try:
        if strategy == "networkidle":
            await page.wait_for_load_state("networkidle", timeout=timeout_ms)
        elif strategy == "load":
            await page.wait_for_load_state("load", timeout=timeout_ms)
        elif strategy == "domcontentloaded":
            await page.wait_for_load_state("domcontentloaded", timeout=timeout_ms)
        elif strategy == "fixed_5s":
            await page.wait_for_timeout(5000)
        elif strategy == "fixed_3s":
            await page.wait_for_timeout(3000)
        elapsed = round(time.time() - start, 2)
        return "success", elapsed
    except Exception as e:
        elapsed = round(time.time() - start, 2)
        return "timeout", elapsed


async def test_spa(url, site_label):
    print(f"\n{'='*70}")
    print(f"SPA TEST: {site_label}")
    print(f"URL: {url}")
    print(f"{'='*70}")

    strategies = ["domcontentloaded", "load", "fixed_3s", "fixed_5s", "networkidle"]
    results = {}

    for strategy in strategies:
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page(viewport=DESKTOP_VIEWPORT)

            try:
                # Navigate with domcontentloaded first just to get the page going
                await page.goto(url, wait_until="domcontentloaded", timeout=15000)
            except Exception as e:
                print(f"  [{strategy}] Navigation failed: {e}")
                await browser.close()
                results[strategy] = {"status": "nav_failed", "elapsed": 0, "elements": 0, "tokens": 0}
                continue

            status, elapsed = await try_wait_strategy(page, strategy)

            try:
                elements = await page.evaluate(EXTRACT_JS)
                for el in elements:
                    el["tx"] = normalize_text(el["tx"])
                tokens = len(enc.encode(json.dumps(elements)))
                el_count = len(elements)
            except:
                el_count = 0
                tokens = 0

            results[strategy] = {
                "status": status,
                "elapsed": elapsed,
                "elements": el_count,
                "tokens": tokens
            }

            print(f"\n  [{strategy}]")
            print(f"    Status: {status} in {elapsed}s")
            print(f"    Elements extracted: {el_count}, Tokens: {tokens}")

            await browser.close()

    return {"url": url, "strategies": results}


# ─────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────
async def main():
    all_results = {}

    # ── PART 1: Responsive tests ──
    print("\n" + "#"*70)
    print("# PART 1: MOBILE / RESPONSIVE LAYOUT TESTS")
    print("#"*70)

    responsive_sites = [
        ("https://github.com",           "GitHub"),
        ("https://playwright.dev",        "Playwright Docs"),
        ("https://news.ycombinator.com",  "Hacker News"),
        ("https://wizang.vercel.app",     "Wizang"),
    ]

    all_results["responsive"] = []
    for url, label in responsive_sites:
        try:
            result = await test_responsive(url, label)
            all_results["responsive"].append(result)
        except Exception as e:
            print(f"  Failed: {e}")

    # ── PART 2: SPA tests ──
    print("\n" + "#"*70)
    print("# PART 2: PERSISTENT SPA APPS — WAIT STRATEGY COMPARISON")
    print("#"*70)

    spa_sites = [
        ("https://www.google.com/maps",  "Google Maps"),
        ("https://figma.com",            "Figma"),
    ]

    all_results["spa"] = []
    for url, label in spa_sites:
        result = await test_spa(url, label)
        all_results["spa"].append(result)

    # ── FINAL SUMMARY ──
    print(f"\n\n{'='*70}")
    print("STAGE 5.5 SUMMARY")
    print(f"{'='*70}")

    print(f"\n--- RESPONSIVE ---")
    print(f"{'Site':<25} {'Desktop Els':>12} {'Mobile Els':>11} {'Desktop Only':>13} {'Mobile Only':>12}")
    print(f"{'-'*70}")
    for r in all_results["responsive"]:
        site = r["url"].replace("https://","")[:24]
        print(f"{site:<25} {r['desktop']['elements']:>12} {r['mobile']['elements']:>11} "
              f"{len(r['only_desktop']):>13} {len(r['only_mobile']):>12}")

    print(f"\n--- SPA WAIT STRATEGIES ---")
    for r in all_results["spa"]:
        site = r["url"].replace("https://","")[:30]
        print(f"\n  {site}")
        for strategy, data in r["strategies"].items():
            print(f"    {strategy:<20} {data['status']:<10} {data['elapsed']:>5}s  "
                  f"{data['elements']:>4} elements  {data['tokens']:>5} tokens")

    with open("stage5_5_results.json", "w") as f:
        json.dump(all_results, f, indent=2)
    print(f"\n  Saved → stage5_5_results.json")


asyncio.run(main())