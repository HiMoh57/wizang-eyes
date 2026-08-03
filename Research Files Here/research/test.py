import asyncio
import json
from playwright.async_api import async_playwright
import tiktoken

async def capture_semantic_screenshot(url: str):
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(url)
        
        # Take raw screenshot
        await page.screenshot(path="raw_screenshot.png")
        
        # Extract semantic elements with coordinates
        elements = await page.evaluate("""
            () => {
                const interactive = [];
                const selectors = 'button, a, input, textarea, select, [role="button"]';
                
                document.querySelectorAll(selectors).forEach(el => {
                    const rect = el.getBoundingClientRect();
                    if (rect.width > 0 && rect.height > 0) {
                        interactive.push({
                            type: el.tagName.toLowerCase(),
                            tag: el.tagName.toLowerCase(),
                            role: el.getAttribute("role"),
                            id: el.id,
                            className: el.className,
                            text:  el.innerText?.trim() || el.placeholder || el.value || el.getAttribute("aria-label") || el.getAttribute("title") || el.alt || '',
                            x: Math.round(rect.x),
                            y: Math.round(rect.y),
                            width: Math.round(rect.width),
                            height: Math.round(rect.height)
                        });
                    }
                });
                return interactive;
            }
        """)
        
        await browser.close()
        return elements
        
# Run it
url = "https://wikipedia.com"
result = asyncio.run(capture_semantic_screenshot(url))
print(json.dumps(result, indent=2))

#count token
enc = tiktoken.get_encoding("cl100k_base")
tokens = len(enc.encode(json.dumps(result)))
print(tokens)