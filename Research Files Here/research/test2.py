import asyncio
import json
import tiktoken
from playwright.async_api import async_playwright

enc = tiktoken.get_encoding("cl100k_base")


async def analyze(url: str):
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()

        await page.goto(url, wait_until="networkidle")

        # ----- SEMANTIC MAP -----
        elements = await page.evaluate("""
            () => {
                const interactive = [];
                const seen = new Set();

                const vh = window.innerHeight;
                const vw = window.innerWidth;

                const selectors =
                    'button, a, input, textarea, select, [role="button"], h1, h2, h3';

                document.querySelectorAll(selectors).forEach(el => {
                    const rect = el.getBoundingClientRect();

                    const text =
                        el.innerText?.trim() ||
                        el.placeholder ||
                        el.getAttribute("aria-label") ||
                        '';

                    const key = `${text}-${Math.round(rect.x)}-${Math.round(rect.y)}`;

                    if (
                        rect.width > 0 &&
                        rect.height > 0 &&
                        text !== '' &&
                        rect.y >= 0 &&
                        rect.y <= vh &&
                        rect.x >= 0 &&
                        rect.x <= vw &&
                        !seen.has(key)
                    ) {
                        seen.add(key);

                        interactive.push({
                            t: el.tagName.toLowerCase()[0],   // compressed tag
                            tx: text.slice(0, 50),            // compressed text
                            x: Math.round(rect.x),
                            y: Math.round(rect.y)
                        });
                    }
                });

                return interactive;
            }
        """)

        # ----- ARIA SNAPSHOT -----
        snapshot = await page.locator("body").aria_snapshot()

        # ----- TOKEN COUNTS -----
        semantic_tokens = len(enc.encode(json.dumps(elements)))
        aria_tokens = len(enc.encode(snapshot))

        await browser.close()

        print(f"\nURL: {url}")
        print(f"  Semantic Map tokens:       {semantic_tokens}")
        print(f"  Accessibility Tree tokens: {aria_tokens}")

        return {
            "url": url,
            "semantic_tokens": semantic_tokens,
            "aria_tokens": aria_tokens
        }


async def main():
    urls = [
        "https://google.com",
        "https://github.com",
        "https://wizang.vercel.app",
        "https://amazon.com",
        "https://gst.gov.in"
    ]

    results = []

    for url in urls:
        result = await analyze(url)
        results.append(result)

    with open("results.json", "w") as f:
        json.dump(results, f, indent=2)


asyncio.run(main())