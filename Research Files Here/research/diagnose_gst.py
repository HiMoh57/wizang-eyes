import asyncio
import json
import re
from playwright.async_api import async_playwright

URL = "https://gstcouncil.gov.in"

def normalize(text):
    # Strip punctuation, lowercase, collapse spaces
    return re.sub(r'[^a-z0-9 ]', '', text.lower()).strip()

async def diagnose():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(URL, wait_until="networkidle")

        print("="*70)
        print("CORRECTED DIAGNOSIS: GST Council — Officers Login")
        print("="*70)

        # Search ALL elements with normalized matching
        all_matches = await page.evaluate("""
            () => {
                const matches = [];
                document.querySelectorAll('*').forEach(el => {
                    const text = el.innerText || el.textContent || '';
                    const trimmed = text.trim();
                    if (trimmed.toLowerCase().includes('login') || 
                        trimmed.toLowerCase().includes('officer')) {
                        const rect = el.getBoundingClientRect();
                        matches.push({
                            tag: el.tagName,
                            rawText: trimmed.slice(0, 60),
                            charCodes: Array.from(trimmed.slice(0, 20)).map(c => c.charCodeAt(0)),
                            x: Math.round(rect.x),
                            y: Math.round(rect.y),
                            width: Math.round(rect.width),
                            height: Math.round(rect.height),
                            visible: rect.width > 0 && rect.height > 0
                        });
                    }
                });
                return matches;
            }
        """)

        print(f"\nElements containing 'login' OR 'officer' (any case, any punctuation):")
        for m in all_matches:
            print(json.dumps(m, indent=2))

        if not all_matches:
            print("Still nothing — would need to check CSS pseudo-elements (::before/::after)")

        await browser.close()

asyncio.run(diagnose())