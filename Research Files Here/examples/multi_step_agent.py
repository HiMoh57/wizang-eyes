"""
Multi-Step Agent Example
========================
Shows how to build a browser agent using Terazap Eyes
with your own LLM provider.

Terazap Eyes is LLM-agnostic. Examples below show:
  - OpenAI
  - Anthropic
  - Any OpenAI-compatible endpoint (Groq, Together, Ollama, etc.)
"""

import asyncio
import json
from terazap_eyes import run_agent


# ─────────────────────────────────────────
# LLM FUNCTIONS
# Each wraps a different provider.
# Pick one. They all work the same way.
# ─────────────────────────────────────────

def make_openai_llm_fn(client, model: str = "gpt-4o"):
    """
    Build an LLM function using OpenAI.

    Requirements:
        pip install openai
        export OPENAI_API_KEY=your_key

    Usage:
        from openai import OpenAI
        llm_fn = make_openai_llm_fn(OpenAI())
    """
    def llm_fn(elements, task, step, history, current_url):
        prompt = f"""You are a browser agent.

Task: {task}
Current URL: {current_url}
Step: {step}
Previous steps: {json.dumps(history)}

Semantic map:
{json.dumps(elements, indent=2)}

Element types:
  textarea/searchbox/input = type here
  button/link = click

If the task appears complete based on the URL, return done.
Reply with ONLY valid JSON — no explanation, no markdown:
{{"action": "click", "x": 123, "y": 456}}
{{"action": "type",  "x": 123, "y": 456, "text": "..."}}
{{"action": "press", "key": "Enter"}}
{{"action": "done"}}"""

        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=64
        )
        from terazap_eyes import parse_llm_action
        return parse_llm_action(
            response.choices[0].message.content
        ) or {}

    return llm_fn


def make_anthropic_llm_fn(client, model: str = "claude-sonnet-4-6"):
    """
    Build an LLM function using Anthropic.

    Requirements:
        pip install anthropic
        export ANTHROPIC_API_KEY=your_key

    Usage:
        from anthropic import Anthropic
        llm_fn = make_anthropic_llm_fn(Anthropic())
    """
    def llm_fn(elements, task, step, history, current_url):
        prompt = f"""You are a browser agent.

Task: {task}
Current URL: {current_url}
Step: {step}
Previous steps: {json.dumps(history)}

Semantic map:
{json.dumps(elements, indent=2)}

Element types:
  textarea/searchbox/input = type here
  button/link = click

If the task appears complete based on the URL, return done.
Reply with ONLY valid JSON — no explanation, no markdown:
{{"action": "click", "x": 123, "y": 456}}
{{"action": "type",  "x": 123, "y": 456, "text": "..."}}
{{"action": "press", "key": "Enter"}}
{{"action": "done"}}"""

        message = client.messages.create(
            model=model,
            max_tokens=64,
            messages=[{"role": "user", "content": prompt}]
        )
        from terazap_eyes import parse_llm_action
        return parse_llm_action(message.content[0].text) or {}

    return llm_fn


def make_openai_compatible_llm_fn(
    client,
    model: str,
    base_url: str = None
):
    """
    Build an LLM function for any OpenAI-compatible endpoint.
    Works with: Groq, Together AI, Ollama, local models, etc.

    Usage (Ollama local):
        from openai import OpenAI
        client = OpenAI(
            base_url="http://localhost:11434/v1",
            api_key="ollama"
        )
        llm_fn = make_openai_compatible_llm_fn(client, "llama3.2")

    Usage (any other provider):
        client = OpenAI(
            base_url="https://your-provider.com/v1",
            api_key="your_key"
        )
        llm_fn = make_openai_compatible_llm_fn(client, "your-model")
    """
    return make_openai_llm_fn(client, model)


# ─────────────────────────────────────────
# EXAMPLES
# ─────────────────────────────────────────

async def example_search(llm_fn):
    """Multi-step task: search for something on GitHub."""
    print("\n=== Example: Search on GitHub ===")

    result = await run_agent(
        url="https://github.com",
        task="Click the search box, type 'playwright', press Enter.",
        llm_fn=llm_fn,
        success_check=lambda url: "search" in url or "playwright" in url.lower(),
        max_steps=6
    )

    print(f"Success: {result.success}")
    print(f"Steps taken: {result.step_count}")
    print(f"Total tokens: {result.total_tokens}")
    for step in result.steps:
        print(f"  Step {step.step}: {step.action} ({step.tokens} tokens)")
    if result.error:
        print(f"Error: {result.error}")


async def example_navigate(llm_fn):
    """Single-step task: click a link."""
    print("\n=== Example: Navigate to English Wikipedia ===")

    result = await run_agent(
        url="https://wikipedia.org",
        task="Click the English link to go to English Wikipedia.",
        llm_fn=llm_fn,
        success_check=lambda url: "en.wikipedia.org" in url,
        max_steps=3
    )

    print(f"Success: {result.success}")
    print(f"Steps taken: {result.step_count}")
    print(f"Total tokens: {result.total_tokens}")


# ─────────────────────────────────────────
# MAIN — swap in your preferred LLM client
# ─────────────────────────────────────────

async def main():
    # ── Uncomment your preferred provider ──

    # Option 1: OpenAI
    # from openai import OpenAI
    # llm_fn = make_openai_llm_fn(OpenAI())

    # Option 2: Anthropic
    # from anthropic import Anthropic
    # llm_fn = make_anthropic_llm_fn(Anthropic())

    # Option 3: Ollama (local, free)
    # from openai import OpenAI
    # client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
    # llm_fn = make_openai_compatible_llm_fn(client, "llama3.2")

    # Option 4: Any OpenAI-compatible provider
    # from openai import OpenAI
    # client = OpenAI(base_url="https://your-provider/v1", api_key="your_key")
    # llm_fn = make_openai_compatible_llm_fn(client, "your-model")

    # ── Replace this with your chosen option above ──
    raise RuntimeError(
        "Choose an LLM provider above and uncomment it before running."
    )

    await example_navigate(llm_fn)
    await example_search(llm_fn)


if __name__ == "__main__":
    asyncio.run(main())