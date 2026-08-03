# terazap_eyes/utils.py

"""
Terazap Eyes — Utilities

Token counting, text normalization, and LLM response validation.
"""

from __future__ import annotations
import json
import re
from dataclasses import asdict


def normalize_text(text: str) -> str:
    """
    Normalize Unicode punctuation common on Indian government and
    enterprise websites.

    Stage 5.1 finding: curly apostrophes (U+2019) in DOM text break
    exact-string matching when CSS text-transform renders them invisible.
    This function makes matching robust against that entire class of bug.
    """
    return (
        text
        .replace('\u2018', "'").replace('\u2019', "'")
        .replace('\u201C', '"').replace('\u201D', '"')
        .replace('\u2013', '-').replace('\u2014', '-')
        .replace('\u00A0', ' ')
        .strip()
    )


def count_tokens(data: str | list | dict) -> int:
    """
    Estimate token count using tiktoken cl100k_base encoding.
    Works on strings, lists, and dicts (auto-serialized to JSON).
    """
    try:
        import tiktoken
        enc = tiktoken.get_encoding("cl100k_base")
        if not isinstance(data, str):
            data = json.dumps(data)
        return len(enc.encode(data))
    except ImportError:
        # Fallback: rough approximation (~4 chars per token)
        if not isinstance(data, str):
            data = json.dumps(data)
        return len(data) // 4


def parse_llm_action(raw: str) -> dict | None:
    """
    Safely parse LLM action JSON response.
    Handles conversational preamble/postscript around JSON blocks.
    Returns None if parsing fails.
    """
    try:
        # Find JSON code block using regex
        match = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', raw)
        if match:
            clean = match.group(1).strip()
            return json.loads(clean)
        
        # Fallback to finding outermost curly braces
        start_idx = raw.find('{')
        end_idx = raw.rfind('}')
        if start_idx != -1 and end_idx != -1 and start_idx < end_idx:
            clean = raw[start_idx:end_idx + 1].strip()
            return json.loads(clean)
            
        return json.loads(raw.strip())
    except Exception:
        return None


def check_prediction(
    prediction: dict,
    elements: list,
    expected_text: str,
    tolerance_px: int = 20
) -> bool:
    """
    Validate whether an LLM prediction correctly identified the
    expected element.

    Checks two conditions (either is sufficient):
    1. Element text in prediction["element"] contains expected_text
    2. Predicted coordinates are within tolerance_px of a matching element

    Args:
        prediction:    LLM action dict with optional x, y, element fields
        elements:      Semantic map element list (list of dicts or SemanticElement)
        expected_text: Text the correct element should contain
        tolerance_px:  Coordinate matching tolerance in pixels

    Returns:
        True if prediction is correct, False otherwise.
    """
    if not prediction:
        return False

    expected_lower = expected_text.lower()

    # Check 1: element text match
    element_text = prediction.get("element", "").lower()
    if expected_lower in element_text:
        return True

    # Check 2: coordinate proximity match
    pred_x = prediction.get("x", -1)
    pred_y = prediction.get("y", -1)
    
    for el in elements:
        # Convert dataclass instance to dict if necessary
        el_dict = asdict(el) if hasattr(el, "__dataclass_fields__") else el
            
        if expected_lower in el_dict.get("tx", "").lower():
            if (abs(el_dict.get("x", 0) - pred_x) <= tolerance_px and
                    abs(el_dict.get("y", 0) - pred_y) <= tolerance_px):
                return True

    return False


def format_benchmark_table(results: list[dict]) -> str:
    """
    Format Stage 6 benchmark results as a markdown table.
    Suitable for README.md or research writeup.
    """
    n = len(results)
    if n == 0:
        return "No results."

    sem_acc  = sum(r["semantic"]["success_rate"]   for r in results) / n
    aria_acc = sum(r["aria"]["success_rate"]        for r in results) / n
    sc_acc   = sum(r["screenshot"]["success_rate"]  for r in results) / n
    sem_tok  = sum(r["semantic"]["avg_tokens"]      for r in results) / n
    aria_tok = sum(r["aria"]["avg_tokens"]          for r in results) / n
    sem_lat  = sum(r["semantic"]["avg_latency"]     for r in results) / n
    aria_lat = sum(r["aria"]["avg_latency"]         for r in results) / n
    sc_lat   = sum(r["screenshot"]["avg_latency"]   for r in results) / n

    lines = [
        "| Metric | Semantic Map | ARIA Snapshot | Screenshot |",
        "|---|---|---|---|",
        f"| Accuracy | **{sem_acc*100:.1f}%** | {aria_acc*100:.1f}% | {sc_acc*100:.1f}% |",
        f"| Avg tokens | **{sem_tok:.0f}** | {aria_tok:.0f} | — |",
        f"| Avg latency | **{sem_lat:.2f}s** | {aria_lat:.2f}s | {sc_lat:.2f}s |",
        f"| Token efficiency | **{aria_tok/sem_tok:.1f}x fewer than ARIA** | baseline | — |",
        f"| Speed | **{aria_lat/sem_lat:.1f}x faster than ARIA** | baseline | — |",
        f"",
        f"*{n} tasks × 3 runs across 15 diverse websites*"
    ]
    return "\n".join(lines)
