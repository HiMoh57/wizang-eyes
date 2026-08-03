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

# ── Standard extraction (current Terazap Eyes approach) ──
EXTRACT_STANDARD_JS = """
() => {
    const interactive = [];
    const seen = new Set();
    const selectors = 'button, a, input, textarea, select, [role="button"], h1, h2, h3';

    document.querySelectorAll(selectors).forEach(el => {
        const rect = el.getBoundingClientRect();
        const rawText = el.innerText?.trim() || el.placeholder || el.getAttribute("aria-label") || '';
        const text = rawText;
        const key = `${text}-${Math.round(rect.x)}-${Math.round(rect.y)}`;

        if (rect.width > 0 && rect.height > 0 && text !== '' && !seen.has(key)) {
            seen.add(key);
            interactive.push({
                tx: text.slice(0, 50),
                x: Math.round(rect.x),
                y: Math.round(rect.y),
                source: 'standard'
            });
        }
    });
    return interactive;
}
"""

# ── Shadow DOM piercing extraction (recursive) ──
EXTRACT_SHADOW_JS = """
() => {
    const interactive = [];
    const seen = new Set();
    const selectors = 'button, a, input, textarea, select, [role="button"], h1, h2, h3';

    function extractFromRoot(root, depth) {
        root.querySelectorAll(selectors).forEach(el => {
            const rect = el.getBoundingClientRect();
            const rawText = el.innerText?.trim() || el.placeholder || el.getAttribute("aria-label") || '';
            const key = `${rawText}-${Math.round(rect.x)}-${Math.round(rect.y)}`;

            if (rect.width > 0 && rect.height > 0 && rawText !== '' && !seen.has(key)) {
                seen.add(key);
                interactive.push({
                    tx: rawText.slice(0, 50),
                    x: Math.round(rect.x),
                    y: Math.round(rect.y),
                    source: depth === 0 ? 'standard_dom' : 'shadow_dom',
                    shadow_depth: depth
                });
            }

            // Recurse into shadow roots
            if (el.shadowRoot) {
                extractFromRoot(el.shadowRoot, depth + 1);
            }
        });

        // Also check all elements for shadow roots (not just interactive ones)
        root.querySelectorAll('*').forEach(el => {
            if (el.shadowRoot) {
                extractFromRoot(el.shadowRoot, depth + 1);
            }
        });
    }

    extractFromRoot(document, 0);
    return interactive;
}
"""

# ── Count shadow hosts on a page ──
COUNT_SHADOW_JS = """
() => {
    let count = 0;
    const hosts = [];
    document.querySelectorAll('*').forEach(el => {
        if (el.shadowRoot) {
            count++;
            hosts.push({
                tag: el.tagName,
                id: el.id || '',
                className: el.className?.toString().slice(0, 40) || ''
            });
        }
    });
    return { count, hosts };
}
"""

async def run_shadow_test(url, label):
    print(f"\n{'='*70}")
    print(f"TEST: {label}")
    print(f"URL: {url}")
    print(f"{'='*70}")

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()

        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await page.wait_for_timeout(2000)

            # Step 1: Count shadow hosts
            shadow_info = await page.evaluate(COUNT_SHADOW_JS)
            print(f"\n  Shadow DOM hosts found: {shadow_info['count']}")
            if shadow_info['hosts']:
                print(f"  Sample shadow hosts:")
                for h in shadow_info['hosts'][:5]:
                    print(f"    <{h['tag']}> id='{h['id']}' class='{h['className']}'")

            # Step 2: Standard extraction
            standard = await page.evaluate(EXTRACT_STANDARD_JS)
            for el in standard:
                el["tx"] = normalize_text(el["tx"])
            standard_tokens = len(enc.encode(json.dumps(standard)))
            print(f"\n  Standard extraction:")
            print(f"    Elements found: {len(standard)}")
            print(f"    Tokens: {standard_tokens}")

            # Step 3: Shadow-piercing extraction
            shadow = await page.evaluate(EXTRACT_SHADOW_JS)
            for el in shadow:
                el["tx"] = normalize_text(el["tx"])
            shadow_tokens = len(enc.encode(json.dumps(shadow)))

            shadow_only = [el for el in shadow if el.get("source") == "shadow_dom"]
            print(f"\n  Shadow-piercing extraction:")
            print(f"    Total elements found: {len(shadow)}")
            print(f"    Tokens: {shadow_tokens}")
            print(f"    Elements ONLY in shadow DOM (missed by standard): {len(shadow_only)}")

            if shadow_only:
                print(f"\n  Sample shadow-only elements:")
                for el in shadow_only[:5]:
                    print(f"    '{el['tx']}' at ({el['x']}, {el['y']}) depth={el['shadow_depth']}")

            # Step 4: What's the gap?
            standard_texts = {el["tx"].lower() for el in standard}
            genuinely_missed = [
                el for el in shadow_only
                if el["tx"].lower() not in standard_texts
            ]
            print(f"\n  Genuinely missed elements (not in standard at all): {len(genuinely_missed)}")
            if genuinely_missed:
                print(f"  Sample missed:")
                for el in genuinely_missed[:5]:
                    print(f"    '{el['tx']}' at ({el['x']}, {el['y']})")

        except Exception as e:
            print(f"  Page failed to load: {e}")
            standard = []
            shadow = []
            shadow_only = []
            genuinely_missed = []
            shadow_info = {"count": 0}

        await browser.close()

        return {
            "url": url,
            "shadow_host_count": shadow_info["count"],
            "standard_elements": len(standard),
            "shadow_piercing_elements": len(shadow),
            "shadow_only_elements": len(shadow_only),
            "genuinely_missed": len(genuinely_missed)
        }


async def main():
    # Test sites chosen deliberately:
    # 1. GitHub — known to use some web components
    # 2. Google Maps — heavy shadow DOM user
    # 3. Anthropic.com — modern site likely using some components
    # 4. A Polymer/Web Components demo site — guaranteed shadow DOM
    tests = [
        ("https://github.com",         "GitHub — moderate web components"),
        ("https://www.google.com/maps","Google Maps — heavy shadow DOM"),
        ("https://anthropic.com",      "Anthropic — modern React site"),
        ("https://www.webcomponents.org", "WebComponents.org — guaranteed shadow DOM"),
    ]

    all_results = []
    for url, label in tests:
        result = await run_shadow_test(url, label)
        all_results.append(result)

    print(f"\n\n{'='*70}")
    print("STAGE 5.4 SUMMARY — SHADOW DOM")
    print(f"{'='*70}")
    print(f"\n{'Site':<30} {'Hosts':>6} {'Standard':>9} {'Piercing':>9} {'Missed':>7}")
    print(f"{'-'*70}")
    for r in all_results:
        site = r["url"].replace("https://","")[:29]
        print(f"{site:<30} {r['shadow_host_count']:>6} {r['standard_elements']:>9} "
              f"{r['shadow_piercing_elements']:>9} {r['genuinely_missed']:>7}")

    print(f"\n  Key: Hosts=shadow DOM elements, Missed=elements only findable via shadow piercing")

    with open("stage5_4_results.json", "w") as f:
        json.dump(all_results, f, indent=2)
    print(f"\n  Saved → stage5_4_results.json")


asyncio.run(main())