from __future__ import annotations
import difflib
from typing import Optional
from pydantic import BaseModel

class GroundResult(BaseModel):
    target: Optional[dict]
    action: str
    x: Optional[int]
    y: Optional[int]
    confidence: float
    fallback_selector: str
    alternatives: list[dict]
    reasoning: str

def ground_intent(elements: list[dict], intent: str) -> GroundResult:
    """
    Grounds a natural language intent to exact element coordinates.
    Maps natural language intent to exact element coordinates algorithmically.
    """
    intent_lower = intent.lower()
    
    # 1. Parse intent and determine action type
    action = "click"
    if any(verb in intent_lower for verb in ["type", "enter", "write", "search"]):
        action = "type"
    elif any(verb in intent_lower for verb in ["select", "choose", "pick", "dropdown"]):
        action = "select"
    elif any(verb in intent_lower for verb in ["check", "toggle"]):
        action = "click" 
    elif any(verb in intent_lower for verb in ["press", "hit"]):
        action = "press"
        
    # Extract noun phrase
    target_text = intent_lower
    for verb in ["click on ", "click ", "press ", "select ", "choose ", "pick ", "type in ", "type ", "enter ", "write in ", "write ", "search for ", "search ", "check ", "toggle "]:
        if target_text.startswith(verb):
            target_text = target_text[len(verb):].strip()
            break
            
    # Strip common articles and filler words
    for filler in ["the ", "a ", "an "]:
        if target_text.startswith(filler):
            target_text = target_text[len(filler):].strip()
    for filler in [" button", " link", " field", " input", " checkbox", " tab", " dropdown", " option"]:
        if target_text.endswith(filler):
            target_text = target_text[:-len(filler)].strip()
            
    if not target_text:
        target_text = intent_lower

    best_match = None
    best_score = 0.0
    candidates = []

    # Center of typical viewport for positional heuristics
    cx, cy = 1280 / 2, 800 / 2

    for el in elements:
        text = el.get("tx", "").lower()
        el_type = el.get("t", "")
        
        score = 0.0
        
        # 1. Exact match
        if text == target_text:
            score = 0.95
        # 2. Contains match
        elif target_text in text or text in target_text and len(text) > 3:
            score = 0.85
        # 4. Fuzzy match
        else:
            similarity = difflib.SequenceMatcher(None, target_text, text).ratio()
            if similarity > 0.6:
                score = 0.40 + (similarity * 0.25)
                
        # 3. Type-aware matching
        if score > 0:
            if action == "type" and el_type in ["input", "textarea", "searchbox"]:
                score += 0.05
            elif action == "select" and el_type in ["dropdown", "select"]:
                score += 0.10
            elif action == "click" and el_type in ["button", "link", "tab", "checkbox"]:
                score += 0.05
                
        if score > 0:
            # 5. Positional heuristics (prefer elements closer to center)
            dist_sq = (el.get("x", 0) - cx)**2 + (el.get("y", 0) - cy)**2
            pos_boost = max(0, 0.05 * (1 - (dist_sq / (cx**2 + cy**2))))
            score = min(1.0, score + pos_boost)
            
            candidates.append((score, el))

    candidates.sort(key=lambda x: x[0], reverse=True)
    
    if candidates:
        best_score, best_match = candidates[0]
        alternatives = [c[1] for c in candidates[1:4]]
    else:
        alternatives = []
        
    reasoning = ""
    if best_match:
        if best_score >= 0.95:
            reasoning = "Exact text match found."
        elif best_score >= 0.80:
            reasoning = "Partial text match found."
        else:
            reasoning = "Fuzzy text match found."
    else:
        reasoning = "No suitable match found."
            
    return GroundResult(
        target=best_match,
        action=action,
        x=best_match.get("x") if best_match else None,
        y=best_match.get("y") if best_match else None,
        confidence=best_score,
        fallback_selector=f"text={target_text}",
        alternatives=alternatives,
        reasoning=reasoning
    )
