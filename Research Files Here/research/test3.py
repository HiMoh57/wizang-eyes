import asyncio
import json
import tiktoken
from playwright.async_api import async_playwright
from groq import Groq

enc = tiktoken.get_encoding("cl100k_base")
client = Groq(api_key="")

async def functional_test(url: str, task: str):
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle")

        # --- SEMANTIC MAP ---
        elements = await page.evaluate("""
            () => {
                const interactive = [];
                const seen = new Set();
                const vh = window.innerHeight;
                const vw = window.innerWidth;
                const selectors = 'button, a, input, textarea, select, [role="button"], h1, h2, h3';

                document.querySelectorAll(selectors).forEach(el => {
                    const rect = el.getBoundingClientRect();
                    const text = el.innerText?.trim() || el.placeholder || el.getAttribute("aria-label") || '';
                    const key = `${text}-${Math.round(rect.x)}-${Math.round(rect.y)}`;

                    if (
                        rect.width > 0 && rect.height > 0 && text !== '' &&
                        rect.y >= 0 && rect.y <= vh &&
                        rect.x >= 0 && rect.x <= vw &&
                        !seen.has(key)
                    ) {
                        seen.add(key);
                        interactive.push({
                            t: el.tagName.toLowerCase()[0],
                            tx: text.slice(0, 50),
                            x: Math.round(rect.x),
                            y: Math.round(rect.y)
                        });
                    }
                });
                return interactive;
            }
        """)

        token_count = len(enc.encode(json.dumps(elements)))

        # --- ASK LLM WHAT TO CLICK ---
        prompt = f"""You are a browser agent. Here is a semantic map of a webpage at {url}.

Each element has:
- t: element type (a=link, b=button, i=input, d=div, h=heading)
- tx: visible text
- x, y: pixel coordinates on screen

Semantic Map:
{json.dumps(elements, indent=2)}

Task: {task}

Reply with ONLY a valid JSON object, nothing else:
{{"action": "click", "x": 123, "y": 456, "element": "element text", "reason": "brief explanation"}}"""

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=256
        )

        raw = response.choices[0].message.content.strip()

        print(f"\n{'='*50}")
        print(f"URL:    {url}")
        print(f"Task:   {task}")
        print(f"Tokens: {token_count}")
        print(f"LLM:    {raw}")

        # --- EXECUTE THE CLICK ---
        try:
            # Strip markdown if LLM wraps in backticks
            clean = raw.replace("```json", "").replace("```", "").strip()
            action = json.loads(clean)

            await page.mouse.click(action["x"], action["y"])
            await page.wait_for_timeout(2000)

            filename = f"result_{url.split('//')[1][:15].replace('/', '_')}.png"
            await page.screenshot(path=filename)

            print(f"✅ Clicked ({action['x']}, {action['y']}) on '{action['element']}'")
            print(f"📸 Screenshot: {filename}")

        except Exception as e:
            print(f"❌ Failed: {e}")

        await browser.close()


async def main():
    tests = [
        ("https://meta.com", "Click the Learn More"),
        ("https://gstcouncil.gov.in", "Click the Officers Login button"),
        ("https://wizang.vercel.app", "Click on Platform button"),

        # Simple navigations
        ("https://wikipedia.org", "Click the English link"),
        ("https://github.com", "Click Pricing"),
        ("https://amazon.in", "Click the bestsellers"),

        # Indian government portals — your core market
        ("https://incometaxindia.gov.in", "Click the tax e-services"),
        ("https://www.mca.gov.in", "Click the login"),
        ("https://gst.gov.in", "Click the GST law"),

        # JS-heavy sites — stress test
        ("https://youtube.com", "Click sign in"),
        ("https://linkedin.com", "Click email sing in"),
        ("https://google.com", "Click Advertising")
    ]

    for url, task in tests:
        await functional_test(url, task)

asyncio.run(main())