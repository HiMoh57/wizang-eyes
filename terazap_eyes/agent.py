# terazap_eyes/agent.py

"""
Terazap Eyes — Multi-Step Agent Runner & Action Executor

Executes actions based on 2D coordinate semantic maps.
Supports click, type, select (dropdowns), press, scroll, and done.
"""

from __future__ import annotations
import asyncio
import json
from dataclasses import dataclass, field
from typing import Callable, Optional, Dict, Any, List

from playwright.async_api import async_playwright, Page

from .extractor import _EXTRACT_JS, _extract_from_frame, extract
from .utils import parse_llm_action


@dataclass
class AgentStep:
    step: int
    action: dict
    tokens: int
    url: str
    success: bool = False
    error: Optional[str] = None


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


async def execute_action(page: Page, action: Dict[str, Any]) -> bool:
    """
    Executes an action on a Playwright Page instance based on 2D coordinates.
    
    Supported Actions:
      - click: {"action": "click", "x": 120, "y": 200}
      - type: {"action": "type", "x": 120, "y": 200, "text": "value"}
      - select: {"action": "select", "x": 120, "y": 200, "value": "Option 2"}
      - press: {"action": "press", "key": "Enter"}
      - scroll: {"action": "scroll", "delta_y": 500}
    """
    act = action.get("action", "").lower()

    if act == "click":
        x = action.get("x", 0)
        y = action.get("y", 0)
        await page.mouse.click(x, y)
        await page.wait_for_timeout(500)
        return True

    elif act == "type":
        x = action.get("x", 0)
        y = action.get("y", 0)
        text = action.get("text", "")
        # Focus element, clear existing value, and type
        await page.mouse.click(x, y)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(text)
        await page.wait_for_timeout(300)
        return True

    elif act == "select":
        x = action.get("x", 0)
        y = action.get("y", 0)
        value = str(action.get("value", ""))
        
        # Native coordinate-based select execution
        await page.evaluate("""
            ({ x, y, value }) => {
                const el = document.elementFromPoint(x, y);
                if (el) {
                    const selectEl = el.tagName.toLowerCase() === 'select' ? el : el.closest('select');
                    if (selectEl) {
                        for (const opt of selectEl.options) {
                            if (opt.value === value || opt.text.trim() === value || opt.text.toLowerCase().includes(value.toLowerCase())) {
                                selectEl.value = opt.value;
                                selectEl.dispatchEvent(new Event('change', { bubbles: true }));
                                break;
                            }
                        }
                    }
                }
            }
        """, {"x": x, "y": y, "value": value})
        await page.wait_for_timeout(300)
        return True

    elif act == "press":
        key = action.get("key", "Enter")
        await page.keyboard.press(key)
        await page.wait_for_timeout(500)
        return True

    elif act == "scroll":
        delta_y = action.get("delta_y", action.get("deltaY", 500))
        await page.mouse.wheel(0, delta_y)
        await page.wait_for_timeout(500)
        return True

    return False


async def run_agent(
    url: str,
    task: str,
    llm_fn: Callable[[list[dict], str, int, list[dict], str], dict],
    success_check: Optional[Callable[[Page], Any]] = None,
    max_steps: int = 8,
    headless: bool = True,
    viewport_width: int = 1280,
    viewport_height: int = 800,
) -> AgentResult:
    """
    Run an end-to-end multi-step browser agent loop using Terazap Eyes.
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

        await page.wait_for_timeout(1500)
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

            # Query LLM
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
            if action.get("action") in ["done", "finish"]:
                agent_step.success = True
                result.steps.append(agent_step)
                break

            # Execute
            try:
                ok = await execute_action(page, action)
                agent_step.success = ok
                history.append(action)
            except Exception as e:
                agent_step.success = False
                agent_step.error = str(e)
                result.error = f"Execution failed at step {step}: {e}"
                result.steps.append(agent_step)
                break

            result.steps.append(agent_step)

            # Check success condition
            if success_check:
                try:
                    is_done = success_check(page)
                    if asyncio.iscoroutine(is_done):
                        is_done = await is_done
                    if is_done:
                        result.success = True
                        break
                except Exception:
                    pass

        await browser.close()

    return result
