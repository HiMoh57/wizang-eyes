import asyncio
import json
from playwright.async_api import async_playwright

TASKS = [
    ("https://gstcouncil.gov.in", "OFFICER'S LOGIN"),
    ("https://anthropic.com", "News")
]

async def inspect(url, target):
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle")

        elements = await page.evaluate("""
        () => {
            const interactive = [];
            document.querySelectorAll(
                'button, a, input, textarea, select, [role="button"], h1, h2, h3'
            ).forEach(el => {
                const rect = el.getBoundingClientRect();
                const text =
                    el.innerText?.trim() ||
                    el.placeholder ||
                    el.getAttribute("aria-label") ||
                    "";

                if (rect.width > 0 && rect.height > 0 && text !== "") {
                    interactive.push({
                        text: text,
                        x: Math.round(rect.x),
                        y: Math.round(rect.y)
                    });
                }
            });

            return interactive;
        }
        """)

        print("\n" + "="*60)
        print(url)
        print("Looking for:", target)
        print("="*60)

        found = False

        for el in elements:
            if target.lower() in el["text"].lower():
                found = True
                print(json.dumps(el, indent=2))

        if not found:
            print("NOT FOUND IN SEMANTIC MAP")

        await browser.close()

async def main():
    for url, target in TASKS:
        await inspect(url, target)

asyncio.run(main())