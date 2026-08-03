# Terazap Eyes

Semantic map extraction layer for AI browser agents.

Converts any webpage into a token-efficient JSON representation of interactive elements — giving agents **eyes** that are faster, cheaper, and more accurate than screenshots or ARIA snapshots.

---

## Why Terazap Eyes

Current approaches to giving AI agents vision into webpages have real costs:

| Approach | Problem |
|---|---|
| Screenshots | ~1,334 tokens per image. Expensive at scale. Coordinates hallucinated. |
| ARIA snapshots | 4–16K tokens per page. 5x slower. Still misses elements on complex sites. |
| Terazap Eyes | Semantic JSON. 977 tokens average. Precise coordinates. Works with any LLM. |

---

## Benchmark Results

**45 tasks × 3 runs across 15 diverse websites** including GitHub, Wikipedia, GST Council, Hacker News, Playwright, Hugging Face, Anthropic, DuckDuckGo, and Indian government portals.

| Metric | Semantic Map | ARIA Snapshot | Screenshot |
|---|---|---|---|
| **Accuracy** | **84.5%** | 82.2% | 74.8% |
| **Avg tokens** | **977** | 4,615 | — |
| **Avg latency** | **1.69s** | 5.14s | 2.70s |
| **Tasks failed** | **2** | 7 | 11 |

**Semantic Map: 4.7x fewer tokens than ARIA. 3.0x faster. Highest accuracy.**

Full benchmark data in `research/stage6/`.

---

## Installation

```bash
pip install terazap-eyes
playwright install chromium
```

Terazap Eyes has two dependencies: `playwright` (browser automation) and `tiktoken` (token counting). No LLM vendor dependency — bring your own.

---

## Quick Start

### Extract a semantic map

```python
from terazap_eyes import extract_sync

semantic_map = extract_sync("https://github.com")

print(f"Elements: {len(semantic_map.elements)}")
print(f"Tokens: ~{len(semantic_map.to_llm_format()) * 10}")

# Send to your LLM
llm_input = semantic_map.to_llm_format()
```

Output:
```json
[
  {"t": "link",   "tx": "Sign in",  "x": 1096, "y": 20},
  {"t": "link",   "tx": "Sign up",  "x": 1175, "y": 20},
  {"t": "button", "tx": "Solutions","x": 181,  "y": 16},
  {"t": "link",   "tx": "Pricing",  "x": 641,  "y": 16}
]
```

Element types: `link`, `button`, `input`, `textarea`, `searchbox`, `dropdown`, `heading`.

### Run a multi-step agent

```python
import asyncio
import json
from openai import OpenAI
from terazap_eyes import run_agent, parse_llm_action

client = OpenAI()

def llm_fn(elements, task, step, history, current_url):
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": f"""
You are a browser agent.
Task: {task}
URL: {current_url}
Step: {step}
History: {json.dumps(history)}
Semantic map: {json.dumps(elements)}

Reply ONLY with JSON:
{{"action": "click", "x": 123, "y": 456}}
{{"action": "type",  "x": 123, "y": 456, "text": "..."}}
{{"action": "press", "key": "Enter"}}
{{"action": "done"}}
"""}],
        max_tokens=64
    )
    return parse_llm_action(response.choices[0].message.content) or {}

result = asyncio.run(run_agent(
    url="https://github.com",
    task="Click the search box, type 'playwright', press Enter.",
    llm_fn=llm_fn,
    success_check=lambda url: "search" in url
))

print(f"Success: {result.success}")
print(f"Steps: {result.step_count}")
print(f"Tokens used: {result.total_tokens}")
```

Terazap Eyes is **LLM-agnostic**. See `examples/multi_step_agent.py` for Anthropic, Ollama, and other providers.

---

## How It Works

URL

│

▼

Playwright opens page (load + 3s wait)

│

▼

JavaScript extracts interactive elements from viewport

• Buttons, links, inputs, textareas, headings

• Filters invisible and off-screen elements

• Normalizes Unicode text (Stage 5.1 finding)

• Translates iframe coordinates to page-level (Stage 5.2)

│

▼

Semantic JSON — token-efficient, coordinate-precise

│

▼

Your LLM reasons over the map → action

│

▼

Playwright executes → next page state → repeat

---

## Research Findings

This package is the result of a structured 8-stage research pipeline. Key findings applied directly to the codebase:

**Stage 5.1 — Unicode normalization**
Indian government websites frequently use curly apostrophes (U+2019) in UI text. CSS `text-transform: uppercase` renders them invisible, breaking exact-string matching. All text is normalized before storage.

**Stage 5.2 — Iframe coordinate translation**
Frame-extracted coordinates are relative to the iframe's internal viewport, not the page. Terazap Eyes translates to page-level coordinates automatically. Limitation: dynamically re-rendered iframes (YouTube embeds) return unreliable bounding boxes — documented as a known framework constraint.

**Stage 5.3 — Click-triggered elements**
Elements injected into the DOM after a click (dropdowns, modals) are invisible to a static extraction. The multi-step agent loop in `agent.py` re-extracts after every action, mitigating this entirely.

**Stage 5.4 — Shadow DOM**
Standard `querySelectorAll` cannot pierce Shadow DOM. Testing across GitHub, Anthropic, and WebComponents.org found zero genuinely missed elements in practice — modern React/Next.js sites use minimal Shadow DOM. Shadow-piercing extraction adds ~29% token overhead with no benefit on tested sites. Available as opt-in.

**Stage 5.5 — SPA wait strategy**
`networkidle` times out permanently on persistent applications (Google Maps, Figma). `load` + 3-second fixed wait achieves equivalent element counts without hanging. This is the default strategy in Terazap Eyes.

**Stage 5.5 — Mobile viewport**
Desktop extraction on mobile-rendered pages misses 34–50% of navigation elements hidden behind hamburger menus. Match `viewport_width` to your agent's actual rendering environment.

Full research pipeline: `research/`

---

## API Reference

### `extract(url, **kwargs) -> SemanticMap`
```python
# All arguments with defaults
semantic_map = await extract(
    url,
    include_frames=True,   # extract from embedded iframes
    headless=True,
    viewport_width=1280,   # match your agent's environment
    viewport_height=800,
    extra_wait_ms=3000,    # fixed wait after load (SPA-safe)
)
```

### `extract_sync(url, **kwargs) -> SemanticMap`
Synchronous wrapper. Same arguments as `extract()`.

### `SemanticMap`
```python
semantic_map.url              # str
semantic_map.elements         # list[SemanticElement]
semantic_map.frame_count      # int
semantic_map.extraction_errors  # list[str]
semantic_map.to_dict()        # full dict with metadata
semantic_map.to_json()        # formatted JSON string
semantic_map.to_llm_format()  # minimal list[dict] for LLM consumption
```

### `run_agent(url, task, llm_fn, ...) -> AgentResult`
```python
result = await run_agent(
    url,
    task,
    llm_fn,               # your LLM function
    success_check=None,   # optional fn(url) -> bool
    max_steps=8,
    headless=True,
    viewport_width=1280,
    viewport_height=800,
)

result.success       # bool
result.step_count    # int
result.total_tokens  # int
result.steps         # list[AgentStep]
result.error         # Optional[str]
```

---

## Project Structure

terazap_eyes/

├── extractor.py    — core semantic map extraction

├── agent.py        — multi-step agent loop

├── benchmark.py    — benchmarking utilities

└── utils.py        — text normalization, token counting
examples/

├── basic_extraction.py     — extraction without an LLM

└── multi_step_agent.py     — agent with OpenAI, Anthropic, Ollama
research/           — frozen research pipeline (read-only)

├── stage1_2_3/     — token compression experiments

├── stage4/         — benchmark design and failure analysis

├── stage5/         — robustness testing (5 sub-stages)

└── stage6/         — large-scale evaluation (45 tasks)

---

## License

MIT — Terazap Eyes is free to use, modify, and build on.

---

Built by [Terazap](https://terazap.com) — AI applied research and product.