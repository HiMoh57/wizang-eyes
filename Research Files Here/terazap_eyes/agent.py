# terazap_eyes/agent.py

"""
Terazap Eyes — Multi-Step Agent Loop

Proven in Stage 3: 6/6 tasks completed successfully.
Uses semantic maps for state, re-extracts after every action.
"""

from __future__ import annotations
import asyncio
import json
from dataclasses import dataclass, field
from typing import Callable, Optional

from playwright.async_api import async_playwright

from .extractor import _EXTRACT_JS, _extract_from_frame
from .utils import parse_llm_action


@dataclass
class AgentStep:
    step: int
    action: dict
    tokens: int
    url: str
    success: bool = False


@dataclass
class AgentResult:
    task: str
    url: str
    success: bool
    steps: list[AgentStep] = field(default_factory=list)
    total_tokens: int = 0
    error: Optional[str] = None

    @property
    def step_count(self) -> int:
        return len(self.steps)


async def run_agent(
    url: str,
    task: str,
    llm_fn: Callable[[list[dict], str, int, list[dict], str], dict],
    success_check: Optional[Callable[[str], bool]] = None,
    max_steps: int = 8,
    headless: bool = True,
    viewport_width: int = 1280,
    viewport_height: int = 800,
) -> AgentResult:
    """
    Run a multi-step browser agent using Terazap Eyes semantic maps.

    The agent loop:
        Page → Semantic Map → LLM → Action → Execute → New Page → repeat

    Args:
        url:           Starting URL.
        task:          Natural language task description.
        llm_fn:        Your LLM function. Signature:
                           fn(elements, task, step, history, current_url) -> dict
                       Must return one of:
                           {"action": "click", "x": 123, "y": 456}
                           {"action": "type",  "x": 123, "y": 456, "text": "..."}
                           {"action": "press", "key": "Enter"}
                           {"action": "done"}
                       Terazap Eyes is LLM-agnostic. Pass any provider.
                       See examples/ for OpenAI, Anthropic, and local model usage.
        success_check: Optional fn(current_url) -> bool to detect completion.
        max_steps:     Maximum steps before stopping. Default 8.
        headless:      Run browser headlessly. Default True.
        viewport_width:  Default 1280.
        viewport_height: Default 800.

    Returns:
        AgentResult with steps, token counts, and success status.

    Example:
        import asyncio
        from terazap_eyes import run_agent

        def my_llm_fn(elements, task, step, history, url):
            # Call your preferred LLM here — OpenAI, Anthropic, etc.
            # See examples/multi_step_agent.py for complete implementations.
            raise NotImplementedError("Provide your own LLM function")

        result = asyncio.run(run_agent(
            url="https://github.com",
            task="Click the Sign in link",
            llm_fn=my_llm_fn,
            success_check=lambda url: "login" in url
        ))
        print(f"Success: {result.success} in {result.step_count} steps")
        print(f"Total tokens used: {result.total_tokens}")
    """
    result = AgentResult(task=task, url=url, success=False)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        context = await browser.new_context(
            viewport={"width": viewport_width, "height": viewport_height}
        )
        page = await context.new_page()

        try:
            await page.goto(url, wait_until="load", timeout=20000)
        except Exception as e:
            result.error = f"Navigation failed: {e}"
            await browser.close()
            return result

        await page.wait_for_timeout(3000)
        history = []

        for step in range(1, max_steps + 1):
            # Extract current state
            elements_raw, error = await _extract_from_frame(
                page.main_frame, 0, page.url
            )
            elements = [el.__dict__ for el in elements_raw]
            tokens = len(json.dumps(elements)) // 4
            result.total_tokens += tokens
            current_url = page.url

            # Ask LLM
            try:
                action = llm_fn(elements, task, step, history, current_url)
            except Exception as e:
                result.error = f"LLM failed at step {step}: {e}"
                break

            if not action:
                result.error = f"LLM returned empty action at step {step}"
                break

            agent_step = AgentStep(
                step=step,
                action=action,
                tokens=tokens,
                url=current_url
            )

            # Done
            if action.get("action") == "done":
                agent_step.success = True
                result.steps.append(agent_step)
                break

            # Execute
            try:
                act = action.get("action", "")

                if act == "click":
                    await page.mouse.click(action["x"], action["y"])
                    try:
                        await page.wait_for_load_state(
                            "networkidle", timeout=5000
                        )
                    except Exception:
                        await page.wait_for_timeout(1500)
                    history.append({"action": "click",
                                    "x": action["x"], "y": action["y"]})

                elif act == "type":
                    await page.mouse.click(action["x"], action["y"])
                    await page.keyboard.type(action.get("text", ""))
                    await page.wait_for_timeout(500)
                    history.append({"action": "type",
                                    "text": action.get("text", "")})

                elif act == "press":
                    await page.keyboard.press(action.get("key", "Enter"))
                    try:
                        await page.wait_for_load_state(
                            "networkidle", timeout=5000
                        )
                    except Exception:
                        await page.wait_for_timeout(1500)
                    history.append({"action": "press",
                                    "key": action.get("key", "Enter")})

                agent_step.success = True

            except Exception as e:
                agent_step.success = False
                result.error = f"Execution failed at step {step}: {e}"
                result.steps.append(agent_step)
                break

            result.steps.append(agent_step)

            # Check success
            if success_check and success_check(page.url):
                result.success = True
                break

        await browser.close()

    return result