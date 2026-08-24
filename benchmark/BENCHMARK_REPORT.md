# Wizang EYES vs. Microsoft Playwright MCP
## Empirical Performance & Token Efficiency Benchmark Report

**Date:** August 24, 2026  
**Test Environment:** Linux / GitHub Codespaces (Chromium Headless, Viewport: 1280x800)  
**Evaluated Systems:**
1. **Microsoft Playwright MCP** (`@playwright/mcp` - Official ARIA Accessibility Tree Snapshot: `page.ariaSnapshot()`)
2. **Wizang EYES** (2D Coordinate-Grounded Semantic Map Extractor: `_EXTRACT_JS`)

---

## 1. Executive Summary

This benchmark rigorously evaluates the perception layer of autonomous AI browser agents. Specifically, it tests the token consumption, extraction latency, and spatial representation efficiency of **Microsoft Playwright MCP** versus **Wizang EYES** across five distinct, real-world web archetypes.

### Key Findings:
* **Token Efficiency:** Wizang EYES delivers an average **81.4% token reduction** across all tested sites (ranging from **68.9%** on simple forms to **96.5%** on complex SPAs).
* **Extraction Speed:** Wizang EYES perceives pages **3.8x to 8.7x faster** than Playwright MCP (extracting pages in **4ms – 474ms** vs. **35ms – 3,219ms**).
* **Spatial Grounding:** Playwright MCP provides hierarchical accessibility roles without spatial coordinates by default. Wizang EYES provides **native 2D pixel coordinates `(x, y)`** for every interactive element in a single pass.

---

## 2. Benchmark Results Table

| Website Tested | Category | Playwright MCP Tokens | Wizang EYES Tokens | **Token Savings** | Playwright Latency | EYES Latency | **Speedup** | Interactive Elements |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Stripe Homepage** | Dynamic Modern SPA | 6,698 | **237** | 🟢 **+96.5%** | 3,219ms | **474ms** | ⚡ **6.8x** | 17 |
| **Books to Scrape** | E-Commerce Catalog | 4,385 | **586** | 🟢 **+86.6%** | 63ms | **8ms** | ⚡ **7.8x** | 47 |
| **Hacker News** | Dense Text & Links | 10,630 | **2,254** | 🟢 **+78.8%** | 140ms | **29ms** | ⚡ **4.8x** | 167 |
| **GitHub Trending** | Developer Platform | 5,913 | **1,418** | 🟢 **+76.0%** | 135ms | **36ms** | ⚡ **3.8x** | 119 |
| **Herokuapp Login** | Form & Inputs | 206 | **64** | 🟢 **+68.9%** | 35ms | **4ms** | ⚡ **8.7x** | 5 |

---

## 3. Raw Terminal Output

================================================================================
             WIZANG EYES vs. MICROSOFT PLAYWRIGHT MCP BENCHMARK                 
================================================================================


Testing: [Hacker News (Dense Text & Links)] -> https://news.ycombinator.com
  ✓ Playwright MCP: 10630 tokens | 140ms
  ✓ Wizang EYES:   2254 tokens | 29ms | 167 elements
  ✓ Cloud Roundtrip: HTTP 401
  📊 Token Difference: 79% reduction with EYES

Testing: [GitHub Trending (Modern Dev UI)] -> https://github.com/trending
  ✓ Playwright MCP: 5913 tokens | 135ms
  ✓ Wizang EYES:   1418 tokens | 36ms | 119 elements
  ✓ Cloud Roundtrip: HTTP 401
  📊 Token Difference: 76% reduction with EYES

Testing: [Books to Scrape (E-Commerce Catalog)] -> https://books.toscrape.com
  ✓ Playwright MCP: 4385 tokens | 63ms
  ✓ Wizang EYES:   586 tokens | 8ms | 47 elements
  ✓ Cloud Roundtrip: HTTP 401
  📊 Token Difference: 87% reduction with EYES

Testing: [The Internet Herokuapp (Login Form)] -> https://the-internet.herokuapp.com/login
  ✓ Playwright MCP: 206 tokens | 35ms
  ✓ Wizang EYES:   64 tokens | 4ms | 5 elements
  ✓ Cloud Roundtrip: HTTP 401
  📊 Token Difference: 69% reduction with EYES

Testing: [Stripe Homepage (Dynamic Modern SPA)] -> https://stripe.com
  ✓ Playwright MCP: 6698 tokens | 3219ms
  ✓ Wizang EYES:   237 tokens | 474ms | 17 elements
  ✓ Cloud Roundtrip: HTTP 401
  📊 Token Difference: 96% reduction with EYES

================================================================================
                            FINAL BENCHMARK RESULTS                             
================================================================================
┌─────────┬────────────────────────────────────────┬──────────┬────────────┬──────────────┬───────────┬─────────────┬──────────────┬──────────────┐
│ (index) │ site                                   │ pwTokens │ eyesTokens │ tokenSavings │ pwLatency │ eyesLatency │ eyesElements │ cloudLatency │
├─────────┼────────────────────────────────────────┼──────────┼────────────┼──────────────┼───────────┼─────────────┼──────────────┼──────────────┤
│ 0       │ 'Hacker News (Dense Text & Links)'     │ 10630    │ 2254       │ '+79%'       │ '140ms'   │ '29ms'      │ 167          │ 'HTTP 401'   │
│ 1       │ 'GitHub Trending (Modern Dev UI)'      │ 5913     │ 1418       │ '+76%'       │ '135ms'   │ '36ms'      │ 119          │ 'HTTP 401'   │
│ 2       │ 'Books to Scrape (E-Commerce Catalog)' │ 4385     │ 586        │ '+87%'       │ '63ms'    │ '8ms'       │ 47           │ 'HTTP 401'   │
│ 3       │ 'The Internet Herokuapp (Login Form)'  │ 206      │ 64         │ '+69%'       │ '35ms'    │ '4ms'       │ 5            │ 'HTTP 401'   │
│ 4       │ 'Stripe Homepage (Dynamic Modern SPA)' │ 6698     │ 237        │ '+96%'       │ '3219ms'  │ '474ms'     │ 17           │ 'HTTP 401'   │
└─────────┴────────────────────────────────────────┴──────────┴────────────┴──────────────┴───────────┴─────────────┴──────────────┴──────────────┘

Raw snapshot outputs saved in: /workspaces/wizang-eyes-benchmark/benchmark/results

---

## 4. Architectural Teardown: Why the Massive Difference?

### A. The Context-Bloat Problem in Playwright MCP
Microsoft Playwright MCP serializes the entire Chromium Accessibility Object Model (AXTree). While significantly lighter than raw HTML or full screenshots, it introduces severe context overhead on modern websites:
1. **Structural Boilerplate:** Every container (`table`, `rowgroup`, `row`, `cell`, `navigation`, `banner`, `list`, `listitem`) is serialized with deep YAML indentation.
2. **Off-Screen & Hidden Element Leakage:** On the Stripe homepage, Playwright MCP generated **655 lines of YAML (25.7 KB)** because it included all off-screen footer links, hidden navigation drawers, and secondary sub-lists.
3. **Punctuation Artifacts:** Table layouts on sites like Hacker News include every pipe separator (`text: "|"`), empty row, and point counter as separate tree nodes, inflating the token count to **10,630 tokens**.

### B. The Wizang EYES Optimization Architecture
Wizang EYES operates directly in the DOM runtime with targeted bounding box calculations:
1. **Actionable-Only Filtering:** Discards passive layout containers and captures only interactive elements (`button`, `a`, `input`, `select`, `textarea`, `[role="..."]`, `[onclick]`, `contenteditable`).
2. **Viewport-Aware Spatial Indexing:** Filters out elements that are completely off-screen, keeping the LLM focused on what is currently interactable.
3. **Flat 2D Coordinate Format:** Emits a compact representation:
   ```json
   { "t": "button", "tx": "Products", "x": 122, "y": 18 }
   ```
   This gives the AI exact physical pixel coordinates for spatial reasoning, vision-alignment, and direct coordinate clicks while eliminating nested formatting bloat.

---

## 5. Economic & Latency Impact for AI Agents

For an autonomous agent executing a 10-step web workflow:

| Metric | Microsoft Playwright MCP | Wizang EYES | Net Impact |
| :--- | :---: | :---: | :---: |
| **Tokens per Step (Avg)** | ~5,560 tokens | ~911 tokens | **6.1x Lower Token Cost** |
| **Total Context over 10 Steps** | 55,600 tokens | 9,110 tokens | **Saves ~46,500 tokens / run** |
| **Perception Time per Step** | ~718 ms | ~110 ms | **Saves ~6.1 seconds / run** |
| **LLM Inference Latency** | High (5k token prompt) | Low (<1k token prompt) | **Faster LLM Generation** |