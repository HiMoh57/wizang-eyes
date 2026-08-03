from __future__ import annotations
from typing import Any, Callable, Optional
from pydantic import BaseModel
from .perceive import perceive

class RecoverResult(BaseModel):
    action: Optional[dict]
    recovery_type: str
    confidence: float

async def recover_from_failure(
    url: str,
    failed_action: Optional[dict],
    original_intent: str,
    error: str,
    browser_pool: Any,
    ground_fn: Callable
) -> RecoverResult:
    """
    Failure recovery engine.
    Applies recovery strategies sequentially to handle action failures.
    """
    
    # Re-perceive the page to evaluate current state
    perceive_result = await perceive(url=url, browser_pool=browser_pool)
    elements = perceive_result.elements
    
    # Strategy 1: dismiss_popup
    popup_keywords = ['close', 'x', 'dismiss', 'accept', 'got it', 'no thanks', 'reject', 'deny', 'cookie']
    for el in elements:
        text = el.get("tx", "").lower()
        if text in popup_keywords:
            return RecoverResult(
                action={"action": "click", "x": el["x"], "y": el["y"], "target": el},
                recovery_type="dismiss_popup",
                confidence=0.85
            )
            
    # Strategy 2: wait_for_load
    if "timeout" in error.lower() or "not found" in error.lower():
        perceive_result_wait = await perceive(url=url, browser_pool=browser_pool, extra_wait_ms=5000)
        elements_wait = perceive_result_wait.elements
        
        if len(elements_wait) > len(elements):
            ground_result = ground_fn(elements_wait, original_intent)
            if ground_result.target:
                return RecoverResult(
                    action={"action": ground_result.action, "x": ground_result.target["x"], "y": ground_result.target["y"], "target": ground_result.target},
                    recovery_type="wait_for_load",
                    confidence=ground_result.confidence
                )
                
    # Strategy 3: scroll_to_element
    intent_lower = original_intent.lower()
    if "scroll" in intent_lower or "down" in intent_lower or "up" in intent_lower:
        return RecoverResult(
            action={"action": "scroll"},
            recovery_type="scroll_to_element",
            confidence=0.75
        )
        
    # Strategy 4: retry_with_selector
    ground_result = ground_fn(elements, original_intent)
    if ground_result.target:
        return RecoverResult(
            action={"action": ground_result.action, "x": ground_result.target["x"], "y": ground_result.target["y"], "target": ground_result.target},
            recovery_type="retry_with_selector",
            confidence=ground_result.confidence
        )
        
    # Strategy 5: re_perceive (Last resort)
    if elements:
        return RecoverResult(
            action={"action": "re_perceive", "elements": elements},
            recovery_type="re_perceive",
            confidence=0.3
        )
        
    # Failed to recover
    return RecoverResult(
        action=None,
        recovery_type="failed",
        confidence=0.0
    )
