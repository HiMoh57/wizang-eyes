"""
Basic Extraction Example
========================
Shows how to extract a semantic map from any webpage.
No LLM required — this is just the extraction layer.
"""

import asyncio
import json
from terazap_eyes import extract, extract_sync, count_tokens


# ── Option A: Synchronous (simplest) ──────────────────────────────
def example_sync():
    print("Extracting semantic map from GitHub...")
    semantic_map = extract_sync("https://github.com")

    print(f"\nURL: {semantic_map.url}")
    print(f"Elements found: {len(semantic_map.elements)}")
    print(f"Frames scanned: {semantic_map.frame_count}")
    print(f"Tokens: {count_tokens(semantic_map.to_llm_format())}")

    print("\nFirst 5 elements:")
    for el in semantic_map.elements[:5]:
        print(f"  [{el.t}] '{el.tx}' at ({el.x}, {el.y})")

    if semantic_map.extraction_errors:
        print(f"\nExtraction warnings: {semantic_map.extraction_errors}")


# ── Option B: Async ────────────────────────────────────────────────
async def example_async():
    # Multiple pages concurrently
    urls = [
        "https://github.com",
        "https://playwright.dev",
        "https://huggingface.co",
    ]

    results = await asyncio.gather(*[extract(url) for url in urls])

    print("\nConcurrent extraction results:")
    print(f"{'URL':<35} {'Elements':>9} {'Tokens':>7}")
    print("-" * 55)
    for sm in results:
        tokens = count_tokens(sm.to_llm_format())
        print(f"{sm.url.replace('https://', ''):<35} "
              f"{len(sm.elements):>9} {tokens:>7}")


# ── Option C: Export for LLM ───────────────────────────────────────
def example_llm_format():
    """
    The to_llm_format() output is what you send to your LLM.
    This is the token-efficient representation Terazap Eyes is built around.
    """
    semantic_map = extract_sync("https://wikipedia.org")
    llm_input = semantic_map.to_llm_format()

    print(f"\nReady-to-send LLM format ({count_tokens(llm_input)} tokens):")
    print(json.dumps(llm_input[:3], indent=2))
    print(f"... ({len(llm_input)} total elements)")

    print("\nYou can now send this to any LLM:")
    print('  response = openai_client.chat.completions.create(')
    print('      model="gpt-4o",')
    print('      messages=[{')
    print('          "role": "user",')
    print('          "content": f"Semantic map: {json.dumps(llm_input)}\\n'
          'Task: Click the English link"')
    print('      }]')
    print('  )')


if __name__ == "__main__":
    print("=== Sync Example ===")
    example_sync()

    print("\n=== Async Concurrent Example ===")
    asyncio.run(example_async())

    print("\n=== LLM Format Example ===")
    example_llm_format()