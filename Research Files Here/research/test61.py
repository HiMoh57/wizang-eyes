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

async def get_frame_offset_debug(frame, frame_id):
    """Get frame offset with verbose debug output to diagnose (0,0) failures."""
    try:
        frame_element = await frame.frame_element()
        box = await frame_element.bounding_box()
        print(f"    [DEBUG] frame_id={frame_id} bounding_box() = {box}")
        if box is None:
            print(f"    [DEBUG] frame_id={frame_id} → box is None, element likely not rendered/visible")
            return 0, 0, "box_none"
        return box["x"], box["y"], "ok"
    except Exception as e:
        print(f"    [DEBUG] frame_id={frame_id} bounding_box() FAILED: {e}")
        return 0, 0, f"error: {e}"


async def extract_frame_safe(frame, frame_id, frame_url):
    try:
        elements = await frame.evaluate(EXTRACT_JS)
        offset_x, offset_y, offset_status = await get_frame_offset_debug(frame, frame_id)

        for el in elements:
            el["tx"] = normalize_text(el["tx"])
            el["frame_id"] = frame_id
            el["frame_url"] = frame_url
            el["local_x"] = el["x"]
            el["local_y"] = el["y"]
            el["x"] = round(el["x"] + offset_x)
            el["y"] = round(el["y"] + offset_y)

        return {
            "status": "success",
            "elements": elements,
            "offset": (offset_x, offset_y),
            "offset_status": offset_status,
            "error": None
        }
    except Exception as e:
        return {"status": "failed", "elements": [], "offset": (0, 0), "offset_status": "n/a", "error": str(e)}


async def run_test(url, wait_ms, label):
    print(f"\n{'#'*70}")
    print(f"# TEST: {label}")
    print(f"# URL: {url}")
    print(f"# Wait: {wait_ms}ms")
    print(f"{'#'*70}")

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(url, wait_until="networkidle")
        await page.wait_for_timeout(wait_ms)

        frames = page.frames
        print(f"\nTotal frames found: {len(frames)}")

        results = []
        for idx, frame in enumerate(frames):
            frame_url = frame.url
            result = await extract_frame_safe(frame, idx, frame_url)
            results.append({
                "frame_id": idx,
                "url": frame_url,
                "offset": result["offset"],
                "offset_status": result["offset_status"],
                "elements_found": len(result["elements"]),
                "sample_elements": result["elements"][:2]
            })

        await browser.close()
        return results


async def main():
    all_runs = {}

    # TEST 1: GST Council, original 2s wait (baseline — already have this)
    all_runs["gst_2s"] = await run_test(
        "https://gstcouncil.gov.in", 2000, "GST Council — 2s wait (baseline)"
    )

    # TEST 2: GST Council, longer 6s wait — does timing fix the (0,0) issue?
    all_runs["gst_6s"] = await run_test(
        "https://gstcouncil.gov.in", 6000, "GST Council — 6s wait (timing test)"
    )

    # TEST 3: A clean page with a plain YouTube embed, no carousel —
    # isolates whether this is a YouTube-iframe problem or a GST-page-structure problem
    all_runs["clean_youtube"] = await run_test(
        "https://www.w3schools.com/html/html_youtube.asp", 3000, "Clean YouTube embed (control)"
    )

    # ── SUMMARY ──
    print(f"\n\n{'='*70}")
    print(f"COMPARISON SUMMARY")
    print(f"{'='*70}")

    for run_name, frames_data in all_runs.items():
        print(f"\n--- {run_name} ---")
        for fr in frames_data:
            if "youtube" in fr["url"].lower():
                print(f"  Frame {fr['frame_id']} (YouTube): offset={fr['offset']} status={fr['offset_status']} elements={fr['elements_found']}")

    with open("stage5_2_diagnostic_results.json", "w") as f:
        json.dump(all_runs, f, indent=2)
    print(f"\n  Full results → stage5_2_diagnostic_results.json")


asyncio.run(main())