import asyncio
import json
import tiktoken
from playwright.async_api import async_playwright
from groq import Groq

enc = tiktoken.get_encoding("cl100k_base")
client = Groq(api_key="")

async def get_semantic_map(page):
    # Retry up to 3 times if page is still navigating
    for attempt in range(3):
        try:
            await page.wait_for_load_state("networkidle", timeout=8000)
            return await page.evaluate("""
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

                            const tag = el.tagName.toLowerCase();
                            let elType;
                            if (tag === 'textarea') {
                                elType = 'textarea';
                            } else if (tag === 'input' && (el.type === 'submit' || el.type === 'button')) {
                                elType = 'button';
                            } else if (tag === 'input' && el.type === 'search') {
                                elType = 'searchbox';
                            } else if (tag === 'input') {
                                elType = 'input';
                            } else if (tag === 'button') {
                                elType = 'button';
                            } else if (tag === 'a') {
                                elType = 'link';
                            } else if (tag === 'select') {
                                elType = 'dropdown';
                            } else if (['h1','h2','h3'].includes(tag)) {
                                elType = 'heading';
                            } else {
                                elType = tag;
                            }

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
        except Exception as e:
            if attempt < 2:
                print(f"  ⚠️ Page still navigating, retrying ({attempt + 1}/3)...")
                await asyncio.sleep(2)
            else:
                raise e

async def ask_llm(elements, task, step_number, history, current_url):
    prompt = f"""You are a browser agent completing a multi-step task.

Task: {task}
Current URL: {current_url}
Step: {step_number}
Previous steps: {json.dumps(history)}

Current page semantic map:
{json.dumps(elements, indent=2)}

Element types:
- textarea: text input box — type here
- searchbox: search input — type here
- input: general input field — type here
- button: clickable button
- link: clickable link
- heading: page section title
- dropdown: select menu

If the task appears complete based on the current URL, return done immediately.
Choose ONE action. Reply with ONLY valid JSON, nothing else:
{{"action": "click", "x": 123, "y": 456}}
OR
{{"action": "type", "x": 123, "y": 456, "text": "text to type"}}
OR
{{"action": "press", "key": "Enter"}}
OR
{{"action": "done"}}"""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=64
    )

    raw = response.choices[0].message.content.strip()
    clean = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(clean)

async def run_task(url, task, success_check, max_steps=6):
    print(f"\n{'='*50}")
    print(f"Task: {task}")
    print(f"URL:  {url}")

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle")

        history = []
        total_tokens = 0

        for step in range(1, max_steps + 1):
            elements = await get_semantic_map(page)
            tokens = len(enc.encode(json.dumps(elements)))
            total_tokens += tokens
            current_url = page.url

            print(f"\n  Step {step} — {tokens} tokens — {current_url}")

            try:
                action = await ask_llm(elements, task, step, history, current_url)
            except Exception as e:
                print(f"  ❌ LLM parse failed: {e}")
                break

            print(f"  LLM: {action}")

            if action["action"] == "done":
                print(f"  Agent declared done")
                break

            elif action["action"] == "click":
                await page.mouse.click(action["x"], action["y"])
                try:
                    await page.wait_for_load_state("networkidle", timeout=5000)
                except:
                    pass
                history.append({"action": "click", "x": action["x"], "y": action["y"]})

            elif action["action"] == "type":
                await page.mouse.click(action["x"], action["y"])
                await page.keyboard.type(action["text"])
                await page.wait_for_timeout(500)
                history.append({"action": "type", "text": action["text"]})

            elif action["action"] == "press":
                await page.keyboard.press(action["key"])
                try:
                    await page.wait_for_load_state("networkidle", timeout=5000)
                except:
                    pass
                history.append({"action": "press", "key": action["key"]})

        filename = f"stage3_{url.split('//')[1][:15].replace('/', '_')}.png"
        await page.screenshot(path=filename)

        success = await success_check(page)
        print(f"\n  {'✅ SUCCESS' if success else '❌ FAILED'}")
        print(f"  Total tokens: {total_tokens}")
        print(f"  Screenshot: {filename}")

        await browser.close()
        return success


async def main():
    results = []

    # A: Google - Search Tesla
    async def google_check(page):
        title = await page.title()
        print(f"  Title: {title}")
        return "Tesla" in title

    results.append(await run_task(
        "https://google.com",
        "Click the search textarea and type Tesla, then press Enter.",
        google_check
    ))

    # B: GitHub - Search playwright
    async def github_check(page):
        url = page.url
        print(f"  URL: {url}")
        return "playwright" in url.lower() or "search" in url.lower()

    results.append(await run_task(
        "https://github.com",
        "Click the search box, type playwright, press Enter.",
        github_check
    ))

    # C: Wikipedia - Click English
    async def wiki_check(page):
        url = page.url
        print(f"  URL: {url}")
        return "en.wikipedia.org" in url

    results.append(await run_task(
        "https://wikipedia.org",
        "Click the English link to go to English Wikipedia.",
        wiki_check
    ))

    # D: Wizang - Click Platform
    async def wizang_check(page):
        url = page.url
        print(f"  URL: {url}")
        return url != "https://wizang.vercel.app/"

    results.append(await run_task(
        "https://wizang.vercel.app",
        "Click the Platform link in the navigation.",
        wizang_check
    ))

    # E: Google - Search Tesla then open Images
    async def google_images_check(page):
        url = page.url
        print(f"  URL: {url}")
        return "images" in url.lower() or "tbm=isch" in url.lower()

    results.append(await run_task(
        "https://google.com",
        "Type Tesla in the search textarea and press Enter. Then click the Images tab.",
        google_images_check,
        max_steps=8
    ))

    # F: Wikipedia - Go English then search Alan Turing
    async def wiki_turing_check(page):
        url = page.url
        print(f"  URL: {url}")
        return "Alan_Turing" in url or "alan_turing" in url.lower() or "turing" in url.lower()

    results.append(await run_task(
        "https://wikipedia.org",
        "Click English Wikipedia, then find and search for Alan Turing.",
        wiki_turing_check,
        max_steps=8
    ))

    # Summary
    labels = ["A: Google Tesla", "B: GitHub Playwright", "C: Wikipedia English",
              "D: Wizang Platform", "E: Google Images", "F: Wiki Alan Turing"]

    print(f"\n{'='*50}")
    print(f"STAGE 3 FINAL RESULTS")
    print(f"{'='*50}")
    for label, result in zip(labels, results):
        print(f"  {'✅' if result else '❌'} {label}")
    print(f"\n  Success rate: {sum(results)}/{len(results)} = {sum(results)/len(results)*100:.0f}%")


asyncio.run(main())