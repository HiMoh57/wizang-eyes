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
    const selectors = 'button, a, input, textarea, select, [role="button"], h1, h2, h3, [role="dialog"], [role="menu"], [role="menuitem"]';

    document.querySelectorAll(selectors).forEach(el => {
        const rect = el.getBoundingClientRect();
        const rawText = el.innerText?.trim() || el.placeholder || el.getAttribute("aria-label") || '';
        const text = rawText;
        const key = `${text}-${Math.round(rect.x)}-${Math.round(rect.y)}`;

        if (rect.width > 0 && rect.height > 0 && text !== '' && !seen.has(key)) {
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

async def extract(page):
    elements = await page.evaluate(EXTRACT_JS)
    for el in elements:
        el["tx"] = normalize_text(el["tx"])
    return elements

def count_tokens(elements):
    return len(enc.encode(json.dumps(elements)))

def find_element(elements, keyword):
    """Check if a keyword appears in any element's text."""
    keyword = keyword.lower()
    matches = [el for el in elements if keyword in el["tx"].lower()]
    return matches


# ─────────────────────────────────────────
# SUB-CASE A: Delayed auto-appearing elements
# Target: Cookie consent banners / chat widgets
# These appear automatically N seconds after page load
# ─────────────────────────────────────────
async def test_delayed_elements():
    print(f"\n{'='*70}")
    print("SUB-CASE A: Delayed Auto-Appearing Elements")
    print("Target: Cookie consent banner on theguardian.com")
    print(f"{'='*70}")

    url = "https://www.theguardian.com"

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle")

        snapshots = {}

        # Capture at 0s, 2s, 4s, 6s after networkidle
        for wait_s in [0, 2, 4, 6]:
            if wait_s > 0:
                await page.wait_for_timeout(wait_s * 1000)
            elements = await extract(page)
            tokens = count_tokens(elements)

            # Look for consent-related elements
            consent_matches = find_element(elements, "accept") + \
                              find_element(elements, "consent") + \
                              find_element(elements, "cookie") + \
                              find_element(elements, "agree")

            snapshots[f"{wait_s}s"] = {
                "total_elements": len(elements),
                "tokens": tokens,
                "consent_elements_found": len(consent_matches),
                "consent_samples": [el["tx"] for el in consent_matches[:3]]
            }
            print(f"\n  At {wait_s}s:")
            print(f"    Total elements: {len(elements)}, Tokens: {tokens}")
            print(f"    Consent elements found: {len(consent_matches)}")
            if consent_matches:
                print(f"    Samples: {[el['tx'] for el in consent_matches[:3]]}")

        await browser.close()
        return snapshots


# ─────────────────────────────────────────
# SUB-CASE B: Click-triggered elements
# Target: Dropdown menu that only appears in DOM after click
# ─────────────────────────────────────────
async def test_click_triggered():
    print(f"\n{'='*70}")
    print("SUB-CASE B: Click-Triggered Elements")
    print("Target: GitHub navbar dropdown (appears after clicking 'Solutions')")
    print(f"{'='*70}")

    url = "https://github.com"

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle")

        # Extract BEFORE click
        before = await extract(page)
        before_tokens = count_tokens(before)

        # Look for dropdown items that shouldn't exist yet
        before_dropdown = find_element(before, "CI/CD") + \
                         find_element(before, "DevOps") + \
                         find_element(before, "Project management")

        print(f"\n  BEFORE clicking 'Solutions':")
        print(f"    Total elements: {len(before)}, Tokens: {before_tokens}")
        print(f"    Dropdown items found: {len(before_dropdown)}")

        # Click the Solutions button to trigger dropdown
        try:
            solutions_btn = page.locator("button", has_text="Solutions")
            await solutions_btn.first.click()
            await page.wait_for_timeout(1000)
            print(f"\n  Clicked 'Solutions' button...")
        except Exception as e:
            print(f"\n  Click failed: {e}")

        # Extract AFTER click
        after = await extract(page)
        after_tokens = count_tokens(after)

        after_dropdown = find_element(after, "CI/CD") + \
                        find_element(after, "DevOps") + \
                        find_element(after, "Project management")

        print(f"\n  AFTER clicking 'Solutions':")
        print(f"    Total elements: {len(after)}, Tokens: {after_tokens}")
        print(f"    Dropdown items found: {len(after_dropdown)}")
        if after_dropdown:
            print(f"    New items: {[el['tx'] for el in after_dropdown[:5]]}")

        new_elements = len(after) - len(before)
        print(f"\n  Net new elements injected by click: {new_elements}")

        await browser.close()
        return {
            "before": {"elements": len(before), "tokens": before_tokens, "dropdown_items": len(before_dropdown)},
            "after": {"elements": len(after), "tokens": after_tokens, "dropdown_items": len(after_dropdown)},
            "net_new_elements": new_elements
        }


# ─────────────────────────────────────────
# SUB-CASE C: Scroll-triggered elements
# Target: Content lazy-loaded on scroll
# ─────────────────────────────────────────
async def test_scroll_triggered():
    print(f"\n{'='*70}")
    print("SUB-CASE C: Scroll-Triggered Elements")
    print("Target: Hacker News (infinite scroll / below-fold lazy content)")
    print(f"{'='*70}")

    url = "https://news.ycombinator.com"

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle")

        # Extract BEFORE scroll
        before = await extract(page)
        before_tokens = count_tokens(before)
        print(f"\n  BEFORE scroll:")
        print(f"    Total elements: {len(before)}, Tokens: {before_tokens}")

        # Scroll to bottom
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await page.wait_for_timeout(2000)

        # Extract AFTER scroll
        after = await extract(page)
        after_tokens = count_tokens(after)
        print(f"\n  AFTER scrolling to bottom:")
        print(f"    Total elements: {len(after)}, Tokens: {after_tokens}")
        print(f"    Net new elements: {len(after) - len(before)}")

        # Scroll again to check if more content loads
        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        await page.wait_for_timeout(2000)

        after2 = await extract(page)
        print(f"\n  AFTER second scroll:")
        print(f"    Total elements: {len(after2)}, Tokens: {count_tokens(after2)}")
        print(f"    Net new from scroll 2: {len(after2) - len(after)}")

        await browser.close()
        return {
            "before_scroll": {"elements": len(before), "tokens": before_tokens},
            "after_scroll_1": {"elements": len(after), "tokens": after_tokens},
            "after_scroll_2": {"elements": len(after2), "tokens": count_tokens(after2)}
        }


# ─────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────
async def main():
    all_results = {}

    all_results["A_delayed"] = await test_delayed_elements()
    all_results["B_click_triggered"] = await test_click_triggered()
    all_results["C_scroll_triggered"] = await test_scroll_triggered()

    print(f"\n\n{'='*70}")
    print("STAGE 5.3 SUMMARY")
    print(f"{'='*70}")

    print(f"\n  A — Delayed auto-appearing elements:")
    for t, data in all_results["A_delayed"].items():
        print(f"    {t}: {data['total_elements']} elements, {data['consent_elements_found']} consent items")

    print(f"\n  B — Click-triggered dropdown:")
    b = all_results["B_click_triggered"]
    print(f"    Before click: {b['before']['elements']} elements")
    print(f"    After click:  {b['after']['elements']} elements")
    print(f"    Net injected: {b['net_new_elements']} new elements")

    print(f"\n  C — Scroll-triggered:")
    c = all_results["C_scroll_triggered"]
    print(f"    Before scroll: {c['before_scroll']['elements']} elements")
    print(f"    After scroll:  {c['after_scroll_1']['elements']} elements")
    print(f"    Net injected:  {c['after_scroll_1']['elements'] - c['before_scroll']['elements']} new elements")

    with open("stage5_3_results.json", "w") as f:
        json.dump(all_results, f, indent=2)
    print(f"\n  Saved → stage5_3_results.json")


asyncio.run(main())