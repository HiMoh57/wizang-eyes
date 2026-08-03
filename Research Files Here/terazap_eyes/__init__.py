# terazap_eyes/__init__.py

"""
Terazap Eyes
============
Semantic map extraction layer for AI browser agents.

Compresses webpage structure into token-efficient JSON representations —
4.7x fewer tokens than ARIA snapshots, 3x faster, with equal or higher
accuracy across 45 tasks on 15 diverse websites.

Quick start:
    from terazap_eyes import extract_sync

    semantic_map = extract_sync("https://github.com")
    print(semantic_map.to_json())
"""

from .extractor import extract, extract_sync, SemanticMap, SemanticElement
from .utils import normalize_text, count_tokens, parse_llm_action, check_prediction
from .agent import run_agent, AgentResult

__version__ = "0.1.0"
__all__ = [
    "extract",
    "extract_sync",
    "SemanticMap",
    "SemanticElement",
    "normalize_text",
    "count_tokens",
    "parse_llm_action",
    "check_prediction",
    "run_agent",
    "AgentResult",
]