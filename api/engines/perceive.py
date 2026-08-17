from __future__ import annotations
import base64
import json
import time
from typing import Any, Optional
from pydantic import BaseModel
from terazap_eyes.extractor import _extract_from_frame
from terazap_eyes.utils import count_tokens


class TimingBreakdown(BaseModel):
    acquire_ms: float = 0
    navigate_ms: float = 0
    wait_ms: float = 0
    extract_ms: float = 0
    screenshot_ms: float = 0
    aria_ms: float = 0
    total_ms: float = 0


class PerceiveResult(BaseModel):
    url: str
    elements: list[dict]
    element_count: int
    frame_count: int = 1
    tokens: int
    extraction_time_ms: float
    errors: list[str] = []
    timing: Optional[TimingBreakdown] = None
    screenshot_base64: Optional[str] = None
    aria_snapshot: Optional[str] = None
    aria_tokens: Optional[int] = None
    comparison: Optional[dict] = None


from api.fidelity import setup_resource_blocking, wait_for_dom_stability


async def perceive(
    url: str,
    browser_pool: Any,
    viewport_width: int = 1280,
    viewport_height: int = 800,
    include_frames: bool = True,
    extra_wait_ms: int = 0,
    max_text_length: int = 80,
    block_media: bool = True,
    wait_until: str = "load",
    include_screenshot: bool = False,
    include_aria: bool = False,
) -> PerceiveResult:
    """
    Perceives a webpage and returns a structured semantic map.
    
    Optimizations applied:
      - block_media: Aborts heavy image/font/tracking downloads (cuts load time by 60-80%)
      - wait_until: Defaults to "load" for correct CSS rendering & coordinate accuracy
      - Adaptive DOM stability check (50ms polling, max 500ms) for SPA content
      - Modular stealth fingerprinting active on every BrowserContext
    """
    t_start = time.time()
    errors = []
    elements = []
    screenshot_b64 = None
    aria_text = None
    aria_token_count = None
    frame_count = 1

    # --- Acquire browser context ---
    t0 = time.time()
    context = await browser_pool.acquire(
        viewport={"width": viewport_width, "height": viewport_height}
    )
    t_acquire = (time.time() - t0) * 1000

    try:
        page = await context.new_page()

        # Explicitly set page viewport to match user request (overrides pool default)
        if viewport_width and viewport_height:
            try:
                await page.set_viewport_size({"width": viewport_width, "height": viewport_height})
            except Exception as e_vp:
                errors.append(f"Viewport resize error: {e_vp}")

        # --- Setup Resource & Tracker Blocking ---
        if block_media:
            await setup_resource_blocking(page, block_media=True)


        # --- Navigate ---
        # When screenshots are requested, upgrade to "load" so CSS/stylesheets
        # finish downloading before capture. Otherwise keep fast domcontentloaded.
        effective_wait = wait_until
        if include_screenshot and wait_until == "domcontentloaded":
            effective_wait = "load"

        t0 = time.time()
        try:
            await page.goto(url, wait_until=effective_wait, timeout=15000)
        except Exception as e:
            # Fallback to load if primary wait strategy throws
            try:
                await page.goto(url, wait_until="load", timeout=10000)
            except Exception as e2:
                errors.append(f"Navigation error: {e2}")
        t_navigate = (time.time() - t0) * 1000

        # --- Adaptive DOM Stability Wait ---
        t0 = time.time()
        if extra_wait_ms > 0:
            await page.wait_for_timeout(extra_wait_ms)
        else:
            await wait_for_dom_stability(page, max_timeout_ms=500, poll_interval_ms=50)
        t_wait = (time.time() - t0) * 1000


        # --- Extract semantic map ---
        t0 = time.time()
        if include_frames:
            frames = page.frames
            for idx, frame in enumerate(frames):
                extracted, error = await _extract_from_frame(frame, idx, frame.url)
                if error:
                    errors.append(f"Frame {idx} error: {error}")
                else:
                    elements.extend([el.to_dict() for el in extracted])
        else:
            extracted, error = await _extract_from_frame(page.main_frame, 0, url)
            if error:
                errors.append(f"Main frame error: {error}")
            else:
                elements.extend([el.to_dict() for el in extracted])

        # Truncate text
        for el in elements:
            if len(el.get("tx", "")) > max_text_length:
                el["tx"] = el["tx"][:max_text_length]

        frame_count = len(frames) if include_frames else 1
        t_extract = (time.time() - t0) * 1000

        # --- Optional: Screenshot ---
        t0 = time.time()
        if include_screenshot:
            try:
                screenshot_bytes = await page.screenshot(full_page=False)
                screenshot_b64 = base64.b64encode(screenshot_bytes).decode("utf-8")
            except Exception as e:
                errors.append(f"Screenshot error: {e}")
        t_screenshot = (time.time() - t0) * 1000

        # --- Optional: ARIA accessibility snapshot ---
        t0 = time.time()
        if include_aria:
            try:
                # Modern Playwright: use aria_snapshot() on locator
                aria_text = await page.locator("body").aria_snapshot()
                aria_token_count = count_tokens(aria_text) if aria_text else 0
            except AttributeError:
                try:
                    # Fallback: use CDP to get accessibility tree
                    cdp = await context.new_cdp_session(page)
                    tree = await cdp.send("Accessibility.getFullAXTree")
                    aria_text = json.dumps(tree, indent=2) if tree else ""
                    aria_token_count = count_tokens(aria_text) if aria_text else 0
                    await cdp.detach()
                except Exception as e2:
                    errors.append(f"ARIA fallback error: {e2}")
            except Exception as e:
                errors.append(f"ARIA snapshot error: {e}")
        t_aria = (time.time() - t0) * 1000

    except Exception as e:
        errors.append(f"Unexpected error: {e}")
        t_navigate = t_wait = t_extract = t_screenshot = t_aria = 0
        frame_count = 1
    finally:
        await browser_pool.release(context)

    eyes_token_count = count_tokens(elements)
    total_ms = (time.time() - t_start) * 1000

    # Build timing breakdown
    timing = TimingBreakdown(
        acquire_ms=round(t_acquire, 1),
        navigate_ms=round(t_navigate, 1),
        wait_ms=round(t_wait, 1),
        extract_ms=round(t_extract, 1),
        screenshot_ms=round(t_screenshot, 1),
        aria_ms=round(t_aria, 1),
        total_ms=round(total_ms, 1),
    )

    # Build comparison if ARIA was requested
    comparison = None
    if include_aria and aria_token_count is not None:
        reduction = round((1 - eyes_token_count / max(aria_token_count, 1)) * 100, 1)
        comparison = {
            "eyes_tokens": eyes_token_count,
            "aria_tokens": aria_token_count,
            "token_reduction_percent": reduction,
            "eyes_elements": len(elements),
            "verdict": f"EYES uses {reduction}% fewer tokens than ARIA"
        }

    return PerceiveResult(
        url=url,
        elements=elements,
        element_count=len(elements),
        frame_count=frame_count,
        tokens=eyes_token_count,
        extraction_time_ms=round(total_ms, 1),
        errors=errors,
        timing=timing,
        screenshot_base64=screenshot_b64,
        aria_snapshot=aria_text,
        aria_tokens=aria_token_count,
        comparison=comparison,
    )

