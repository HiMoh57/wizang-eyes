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

    document.querySelectorAll(selectors).forEach(el => {
        const rect = el.getBoundingClientRect();
        const rawText = el.innerText?.trim() || el.placeholder || el.getAttribute("aria-label") || '';
        const text = rawText;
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

async def get_frame_offset(frame):
    """Get the frame's position on the main page (its bounding box origin).
    Main frame returns (0, 0) since it has no offset relative to itself."""
    try:
        frame_element = await frame.frame_element()
        box = await frame_element.bounding_box()
        if box is None:
            return 0, 0
        return box["x"], box["y"]
    except:
        # Main frame, or frame_element() unavailable
        return 0, 0


async def extract_frame_safe(frame, frame_id, frame_url):
    """Extract semantic map from a single frame, with coordinate translation to page-space."""
    try:
        elements = await frame.evaluate(EXTRACT_JS)
        offset_x, offset_y = await get_frame_offset(frame)

        for el in elements:
            el["tx"] = normalize_text(el["tx"])
            el["frame_id"] = frame_id
            el["frame_url"] = frame_url

            # Store both: raw frame-local coords AND translated page-level coords
            el["local_x"] = el["x"]
            el["local_y"] = el["y"]
            el["x"] = round(el["x"] + offset_x)
            el["y"] = round(el["y"] + offset_y)

        return {
            "status": "success",
            "elements": elements,
            "offset": (offset_x, offset_y),
            "error": None
        }
    except Exception as e:
        return {"status": "failed", "elements": [], "offset": (0, 0), "error": str(e)}


async def extract_all_frames(url):
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle")
        await page.wait_for_timeout(2000)

        frames = page.frames
        print(f"\nTotal frames found: {len(frames)}")

        unified_map = []
        frame_report = []

        for idx, frame in enumerate(frames):
            frame_url = frame.url
            result = await extract_frame_safe(frame, idx, frame_url)

            frame_report.append({
                "frame_id": idx,
                "url": frame_url,
                "status": result["status"],
                "elements_found": len(result["elements"]),
                "offset": result["offset"],
                "error": result["error"]
            })

            unified_map.extend(result["elements"])

        await browser.close()
        return unified_map, frame_report


async def main():
    url = "https://gstcouncil.gov.in"

    unified_map, frame_report = await extract_all_frames(url)

    print(f"\n{'='*70}")
    print(f"FRAME-BY-FRAME REPORT — {url}")
    print(f"{'='*70}")
    for fr in frame_report:
        status_icon = "✅" if fr["status"] == "success" else "❌"
        print(f"\n  Frame {fr['frame_id']}: {status_icon} {fr['status']}")
        print(f"    URL: {fr['url'][:80]}")
        print(f"    Offset (x, y): {fr['offset']}")
        print(f"    Elements found: {fr['elements_found']}")
        if fr["error"]:
            print(f"    Error: {fr['error'][:100]}")

    print(f"\n{'='*70}")
    print(f"COORDINATE TRANSLATION CHECK")
    print(f"{'='*70}")
    non_main = [el for el in unified_map if el["frame_id"] != 0]
    for el in non_main:
        print(f"\n  Element: '{el['tx']}'")
        print(f"    Frame-local coords:  ({el['local_x']}, {el['local_y']})")
        print(f"    Page-level coords:   ({el['x']}, {el['y']})")
        print(f"    Frame: {el['frame_url'][:60]}")

    print(f"\n{'='*70}")
    print(f"UNIFIED SEMANTIC MAP")
    print(f"{'='*70}")
    print(f"  Total elements across all frames: {len(unified_map)}")

    tokens = len(enc.encode(json.dumps(unified_map)))
    print(f"  Total tokens: {tokens}")
    print(f"  Elements from embedded frames (non-main): {len(non_main)}")

    with open("stage5_2_frame_report_fixed.json", "w") as f:
        json.dump({"unified_map": unified_map, "frame_report": frame_report}, f, indent=2)
    print(f"\n  Saved → stage5_2_frame_report_fixed.json")


asyncio.run(main())