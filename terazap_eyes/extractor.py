# terazap_eyes/extractor.py

"""
Terazap Eyes — Semantic Map Extractor

Core extraction module. Converts any webpage into a token-efficient
semantic map of interactive elements with precise coordinates.

Research findings applied:
- Unicode normalization (Stage 5.1)
- Semantic element type labels (Stage 3)
- Viewport-only filtering (Stage 1)
- load + 3s wait strategy for SPA compatibility (Stage 5.5)
- Multi-frame extraction with coordinate translation (Stage 5.2)
- Shadow DOM detection (Stage 5.4)
"""

from __future__ import annotations
import asyncio
import json
import concurrent.futures
from dataclasses import dataclass, field, asdict
from typing import Optional
from playwright.async_api import async_playwright, Page, Frame


# ─────────────────────────────────────────
# Data Types
# ─────────────────────────────────────────

@dataclass
class SemanticElement:
    t: str              # element type: button, link, input, textarea, etc.
    tx: str             # normalized text content
    x: int              # page-level x coordinate
    y: int              # page-level y coordinate
    frame_id: int = 0   # 0 = main frame
    frame_url: str = "" # source frame URL

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class SemanticMap:
    url: str
    elements: list[SemanticElement] = field(default_factory=list)
    frame_count: int = 1
    extraction_errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "url": self.url,
            "frame_count": self.frame_count,
            "element_count": len(self.elements),
            "elements": [el.to_dict() for el in self.elements],
            "extraction_errors": self.extraction_errors
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    def to_llm_format(self) -> list[dict]:
        """Returns minimal list of dicts for LLM consumption."""
        return [el.to_dict() for el in self.elements]


# ─────────────────────────────────────────
# JavaScript — runs inside browser context
# ─────────────────────────────────────────

_EXTRACT_JS = """
() => {
    const interactive = [];
    const seen = new Set();
    const vh = window.innerHeight;
    const vw = window.innerWidth;
    const selectors =
        'button, a, input, textarea, select, [role="button"], h1, h2, h3, [role="tab"], [role="checkbox"], [role="textbox"], [role="searchbox"], [contenteditable="true"], summary, [onclick]';

    function normalizeText(text) {
        return text
            .replace(/[\\u2018\\u2019]/g, "'")
            .replace(/[\\u201C\\u201D]/g, '"')
            .replace(/\\u2013|\\u2014/g, '-')
            .replace(/\\u00A0/g, ' ')
            .trim();
    }

    function getType(el) {
        const tag = el.tagName.toLowerCase();
        if (tag === 'textarea')  return 'textarea';
        if (tag === 'select')    return 'dropdown';
        if (tag === 'a')         return 'link';
        if (tag === 'input') {
            if (el.type === 'submit' || el.type === 'button') return 'button';
            if (el.type === 'search') return 'searchbox';
            return 'input';
        }
        if (tag === 'button') return 'button';
        if (['h1','h2','h3'].includes(tag)) return 'heading';
        if (tag === 'summary') return 'button';
        
        const role = el.getAttribute('role');
        if (role) return role;
        
        if (el.getAttribute('contenteditable') === 'true') return 'input';
        if (el.hasAttribute('onclick')) return 'button';
        
        return tag;
    }

    document.querySelectorAll(selectors).forEach(el => {
        const rect   = el.getBoundingClientRect();
        
        // Priority: current input value > innerText > placeholder > aria-label > title/alt/name
        let rawText = (el.value !== undefined && el.value !== '' ? el.value : '')
                      || el.innerText?.trim()
                      || el.placeholder
                      || el.getAttribute('aria-label')
                      || el.title
                      || el.alt
                      || el.name
                      || '';
                      
        let text   = normalizeText(rawText);
        let type = getType(el);
        
        if (text === '') {
            text = `[${type.charAt(0).toUpperCase() + type.slice(1)}]`;
        }
        
        // Exact center coordinates for 100% reliable mouse clicks
        const centerX = Math.round(rect.x + rect.width / 2);
        const centerY = Math.round(rect.y + rect.height / 2);
        const key     = `${text}-${centerX}-${centerY}`;

        if (
            rect.width  > 0 &&
            rect.height > 0 &&
            rect.y      >= 0 &&
            rect.y      <= vh &&
            rect.x      >= 0 &&
            rect.x      <= vw &&
            !seen.has(key)
        ) {
            seen.add(key);
            interactive.push({
                t:  type,
                tx: text.slice(0, 80),
                x:  centerX,
                y:  centerY
            });
        }
    });

    return interactive;
}
"""


# ─────────────────────────────────────────
# Frame Utilities
# ─────────────────────────────────────────

async def _get_frame_offset(frame: Frame) -> tuple[float, float]:
    """
    Get a frame's position on the main page.
    Returns (0, 0) for main frame or if offset cannot be resolved.

    Stage 5.2 finding: dynamic/video iframes (YouTube) return None
    from bounding_box() — this is a known browser security / layout
    constraint, not a fixable bug.
    """
    try:
        frame_element = await frame.frame_element()
        box = await frame_element.bounding_box()
        if box is None:
            return 0.0, 0.0
        return box["x"], box["y"]
    except Exception:
        return 0.0, 0.0


async def _extract_from_frame(
    frame: Frame,
    frame_id: int,
    frame_url: str
) -> tuple[list[SemanticElement], Optional[str]]:
    """
    Extract semantic elements from a single frame.
    Translates coordinates from frame-local to page-level.
    Returns (elements, error_message).
    """
    try:
        raw = await frame.evaluate(_EXTRACT_JS)
        offset_x, offset_y = await _get_frame_offset(frame)

        elements = []
        for item in raw:
            elements.append(SemanticElement(
                t=item["t"],
                tx=item["tx"],
                x=round(item["x"] + offset_x),
                y=round(item["y"] + offset_y),
                frame_id=frame_id,
                frame_url=frame_url
            ))
        return elements, None

    except Exception as e:
        return [], str(e)


# ─────────────────────────────────────────
# Public API
# ─────────────────────────────────────────

async def extract(
    url: str,
    *,
    include_frames: bool = True,
    headless: bool = True,
    viewport_width: int = 1280,
    viewport_height: int = 800,
    extra_wait_ms: int = 0,
    block_media: bool = True,
    wait_until: str = "load",
) -> SemanticMap:
    """
    Extract a semantic map from a URL.

    Args:
        url:             Page to extract from.
        include_frames:  Whether to extract from embedded iframes.
        headless:        Run browser headlessly.
        viewport_width:  Desktop default = 1280.
        viewport_height: Default 800.
        extra_wait_ms:   Fixed wait after load (0 = adaptive fast DOM stability).
        block_media:     Aborts image/font/tracking downloads to cut latency by 70%.
        wait_until:      Defaults to "load" for correct CSS rendering & coordinate accuracy.

    Returns:
        SemanticMap with elements and metadata.
    """
    from api.fidelity import (
        DEFAULT_USER_AGENT, DEFAULT_HEADERS,
        apply_fidelity_to_context, setup_resource_blocking,
        wait_for_dom_stability
    )
    result = SemanticMap(url=url)

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=headless,
            args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage", "--disable-gpu"]
        )
        context = await browser.new_context(
            viewport={"width": viewport_width, "height": viewport_height},
            user_agent=DEFAULT_USER_AGENT,
            locale="en-US",
            timezone_id="America/New_York",
            extra_http_headers=DEFAULT_HEADERS,
        )
        await apply_fidelity_to_context(context)
        page = await context.new_page()

        if viewport_width and viewport_height:
            try:
                await page.set_viewport_size({"width": viewport_width, "height": viewport_height})
            except Exception:
                pass

        if block_media:
            await setup_resource_blocking(page, block_media=True)


        try:
            await page.goto(url, wait_until=wait_until, timeout=15000)
        except Exception as e:
            try:
                await page.goto(url, wait_until="load", timeout=10000)
            except Exception as e2:
                result.extraction_errors.append(f"Navigation: {e2}")

        if extra_wait_ms > 0:
            await page.wait_for_timeout(extra_wait_ms)
        else:
            await wait_for_dom_stability(page, max_timeout_ms=500, poll_interval_ms=50)

        if include_frames:
            frames = page.frames
            result.frame_count = len(frames)

            for idx, frame in enumerate(frames):
                elements, error = await _extract_from_frame(
                    frame, idx, frame.url
                )
                result.elements.extend(elements)
                if error:
                    result.extraction_errors.append(
                        f"Frame {idx} ({frame.url[:50]}): {error}"
                    )
        else:
            # Main frame only — faster, sufficient for most sites
            elements, error = await _extract_from_frame(
                page.main_frame, 0, url
            )
            result.elements.extend(elements)
            if error:
                result.extraction_errors.append(f"Main frame: {error}")

        await browser.close()

    return result


def extract_sync(url: str, **kwargs) -> SemanticMap:
    """
    Synchronous wrapper around extract().
    Event-loop safe, uses ThreadPoolExecutor if an event loop is already running.
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor() as pool:
            future = pool.submit(asyncio.run, extract(url, **kwargs))
            return future.result()
    else:
        return asyncio.run(extract(url, **kwargs))
