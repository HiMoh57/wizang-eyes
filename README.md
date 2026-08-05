# Wizang EYES 👁️

> **The real-time perception & grounding infrastructure for AI browser agents.**

[![FastAPI](https://img.shields.io/badge/FastAPI-1.0.0-009688.svg?style=flat-square&logo=fastapi)](https://fastapi.tiangolo.com)
[![Playwright](https://img.shields.io/badge/Playwright-Chromium-green.svg?style=flat-square&logo=playwright)](https://playwright.dev)
[![License](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)

Wizang EYES converts raw web pages into ultra-compact **Semantic Maps** (interactive DOM elements + pixel coordinates) in under 15 milliseconds. It gives AI agents exact `(x, y)` clicking coordinates while cutting LLM token usage by **60% - 85%** compared to native ARIA snapshots.

---

## 🚀 Quick Start in 3 Minutes

### 1. Python SDK

```bash
pip install wizang-eyes
```

```python
from wizang_eyes import WizangEyes

eyes = WizangEyes(api_key="ey_live_demo")

# 1. Perceive webpage (extract semantic map)
perception = eyes.perceive("https://news.ycombinator.com")
print(f"Extracted {perception.element_count} elements in {perception.extraction_time_ms}ms")

# 2. Ground intent to exact pixel coordinates
grounding = eyes.ground(
    url="https://news.ycombinator.com",
    intent="Click login link"
)
print(f"Target: {grounding.target.tx} at ({grounding.x}, {grounding.y}) [Confidence: {grounding.confidence}]")
```

---

### 2. cURL / REST API

#### Perceive Endpoint (`POST /v1/perceive`)
```bash
curl -X POST "https://wizang-eyes.onrender.com/v1/perceive" \
  -H "Authorization: Bearer ey_live_demo" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://github.com",
    "include_aria": true
  }'
```

**Response (`200 OK`):**
```json
{
  "url": "https://github.com",
  "elements": [
    { "t": "link", "tx": "Sign in", "x": 1200, "y": 18 },
    { "t": "button", "tx": "Sign up", "x": 1240, "y": 18 }
  ],
  "element_count": 25,
  "tokens": 443,
  "extraction_time_ms": 12.4,
  "timing": {
    "acquire_ms": 0.1,
    "navigate_ms": 1200.0,
    "wait_ms": 3000.0,
    "extract_ms": 12.4,
    "total_ms": 4212.4
  },
  "comparison": {
    "eyes_tokens": 443,
    "aria_tokens": 3200,
    "token_reduction_percent": 86.2,
    "verdict": "EYES uses 86.2% fewer tokens than ARIA"
  }
}
```

#### Ground Endpoint (`POST /v1/ground`)
```bash
curl -X POST "https://wizang-eyes.onrender.com/v1/ground" \
  -H "Authorization: Bearer ey_live_demo" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://github.com",
    "intent": "Click the Sign in button"
  }'
```

**Response (`200 OK`):**
```json
{
  "target": { "t": "link", "tx": "Sign in", "x": 1200, "y": 18 },
  "action": "click",
  "x": 1200,
  "y": 18,
  "confidence": 1.0,
  "fallback_selector": "text=Sign in",
  "reasoning": "Exact text match found."
}
```

---

## 🛠️ API Reference

| Endpoint | Method | Description |
|---|---|---|
| `/health` | `GET` | Service & Playwright browser pool health check |
| `/metrics` | `GET` | Telemetry, request counts, and pool stats |
| `/v1/perceive` | `POST` | Extract structured semantic map from web page |
| `/v1/ground` | `POST` | Match natural language intent to exact `(x, y)` coordinates |
| `/v1/validate` | `POST` | Pre/post action state validation |
| `/v1/recover` | `POST` | Heuristic recovery for popups, overlays, and failed clicks |

---

## 🔒 Security & Guardrails

- **SSRF Protection**: Blocks navigation to `127.0.0.1`, `localhost`, AWS Metadata (`169.254.169.254`), and private subnets (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`).
- **Protocol Restrictions**: Only `http://` and `https://` schemes permitted.
- **Request Tracing**: All requests & responses carry `X-Request-ID` headers for end-to-end tracing.
- **RFC 7807 Errors**: Standardized JSON error schema for all non-200 responses.

---

## 📊 Benchmark Comparison

Run the automated benchmark suite:
```bash
python benchmark_cli.py
```

| Target Site | EYES Tokens | ARIA Tokens | ARIA Savings | Vision Tokens | Vision Savings | EYES Latency |
|---|---|---|---|---|---|---|
| `google.com` | **807** | 3,200 | **74.7%** | 1,165 | **30.7%** | **9.2 ms** |
| `wizang.vercel.app` | **482** | 1,293 | **62.7%** | 1,165 | **58.6%** | **8.1 ms** |
| `gstcouncil.gov.in` | **1,882** | 11,520 | **83.7%** | 1,165 | **-61.5%** | **12.0 ms** |

---

## 📜 License

MIT License © 2026 Wizang AI
