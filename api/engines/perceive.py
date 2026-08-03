from __future__ import annotations
import time
from typing import Any
from pydantic import BaseModel
from terazap_eyes.extractor import _extract_from_frame
from terazap_eyes.utils import count_tokens

class PerceiveResult(BaseModel):
    url: str
    elements: list[dict]
    element_count: int
    frame_count: int = 1
    tokens: int
    extraction_time_ms: float
    errors: list[str] = []

async def perceive(
    url: str,
    browser_pool: Any,
    viewport_width: int = 1280,
    viewport_height: int = 800,
    include_frames: bool = True,
    extra_wait_ms: int = 3000,
    max_text_length: int = 80
) -> PerceiveResult:
    """
    Perceives a webpage and returns a structured semantic map.
    Wraps the core extractor for cloud use.
    """
    start_time = time.time()
    errors = []
    elements = []
    
    # Acquire a context from the browser pool
    context = await browser_pool.acquire(
        viewport={"width": viewport_width, "height": viewport_height}
    )
    
    try:
        page = await context.new_page()
        
        try:
            await page.goto(url, wait_until="load", timeout=20000)
        except Exception as e:
            errors.append(f"Navigation error: {e}")
            
        if extra_wait_ms > 0:
            await page.wait_for_timeout(extra_wait_ms)
            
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
    except Exception as e:
        errors.append(f"Unexpected error: {e}")
        frame_count = 1
    finally:
        # Always release context back to pool
        await browser_pool.release(context)
        
    token_count = count_tokens(elements)
    execution_time_ms = float((time.time() - start_time) * 1000)
    
    return PerceiveResult(
        url=url,
        elements=elements,
        element_count=len(elements),
        frame_count=frame_count,
        tokens=token_count,
        extraction_time_ms=execution_time_ms,
        errors=errors
    )

