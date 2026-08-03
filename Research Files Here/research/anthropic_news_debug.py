import asyncio
import json
from playwright.async_api import async_playwright
from groq import Groq

client = Groq(api_key="")

async def main():

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()

        await page.goto("https://anthropic.com", wait_until="networkidle")

        elements = await page.evaluate("""
        () => {
            const out = [];

            document.querySelectorAll("*").forEach(el => {
                const rect = el.getBoundingClientRect();
                const text = el.innerText?.trim();

                if (
                    text &&
                    text.toLowerCase() === "news"
                ) {
                    out.push({
                        text,
                        x: Math.round(rect.x),
                        y: Math.round(rect.y),
                        width: Math.round(rect.width),
                        height: Math.round(rect.height)
                    });
                }
            });

            return out;
        }
        """)

        print("News elements:")
        print(json.dumps(elements, indent=2))

        prompt = f"""
Task: Click News.

Semantic map:

{json.dumps(elements, indent=2)}

Reply with only JSON:

{{"action":"click","x":123,"y":456,"element":"News"}}
"""

        response = client.chat.completions.create(
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            messages=[{"role":"user","content":prompt}],
            max_tokens=100
        )

        print("\nMODEL OUTPUT:\n")
        print(response.choices[0].message.content)

        await browser.close()

asyncio.run(main())