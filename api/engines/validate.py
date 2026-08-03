from __future__ import annotations
from typing import Any, Optional
from pydantic import BaseModel
from .perceive import perceive

class ValidateResult(BaseModel):
    valid: bool
    state_changed: bool = False
    warnings: list[str] = []

class ExpectedState(BaseModel):
    url_contains: Optional[str] = None
    element_appeared: Optional[str] = None
    element_disappeared: Optional[str] = None

async def validate_action(
    url: str,
    expected_element: Optional[dict],
    action: str,
    mode: str,
    browser_pool: Any,
    expected_state: Optional[ExpectedState] = None
) -> ValidateResult:
    """
    Action validation engine for pre-flight and post-flight checks.
    """
    if mode not in ("pre", "post"):
        raise ValueError("Mode must be 'pre' or 'post'")
        
    warnings = []
    
    # Re-perceive the page
    perceive_result = await perceive(url=url, browser_pool=browser_pool)
    elements = perceive_result.elements
    
    if mode == "pre":
        valid = False
        
        # Check overlays: heuristics for cookie banners or modals based on text if dimensions aren't available
        overlay_keywords = ['cookie', 'accept all', 'modal', 'popup']
        for el in elements:
            if any(k in el.get("tx", "").lower() for k in overlay_keywords):
                warnings.append("overlay_detected")
                break
        
        if expected_element:
            expected_x = expected_element.get("x")
            expected_y = expected_element.get("y")
            
            found = False
            for el in elements:
                # Within 20px tolerance
                if abs(el.get("x", -1) - expected_x) <= 20 and abs(el.get("y", -1) - expected_y) <= 20:
                    found = True
                    if el.get("t") != expected_element.get("t"):
                        warnings.append("element_type_changed")
                    break
            
            if not found:
                for el in elements:
                    if el.get("tx") == expected_element.get("tx") and el.get("t") == expected_element.get("t"):
                        warnings.append("element_shifted")
                        found = True
                        break
            
            valid = found
            if not valid:
                warnings.append("page_loading")
        else:
            valid = True

        # Valid only if found AND no overlays detected
        if "overlay_detected" in warnings:
            valid = False
            
        return ValidateResult(valid=valid, warnings=warnings)
        
    elif mode == "post":
        state_changed = False
        
        if expected_state:
            if expected_state.url_contains and expected_state.url_contains in perceive_result.url:
                state_changed = True
            
            if expected_state.element_appeared:
                for el in elements:
                    if expected_state.element_appeared.lower() in el.get("tx", "").lower():
                        state_changed = True
                        break
                        
            if expected_state.element_disappeared:
                found = False
                for el in elements:
                    if expected_state.element_disappeared.lower() in el.get("tx", "").lower():
                        found = True
                        break
                if not found:
                    state_changed = True
                    
        return ValidateResult(valid=True, state_changed=state_changed, warnings=warnings)
    
    return ValidateResult(valid=False)
