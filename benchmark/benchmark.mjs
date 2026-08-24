import { chromium } from "playwright";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Results directory
const resultsDir = path.join(__dirname, "results");
if (!fs.existsSync(resultsDir)) {
  fs.mkdirSync(resultsDir, { recursive: true });
}

// ─────────────────────────────────────────────────────────────────────────────
// Wizang EYES Extraction Function (Direct from terazap_eyes/extractor.py)
// Self-executing function so it returns the extracted array directly.
// ─────────────────────────────────────────────────────────────────────────────
const EYES_EXTRACT_JS = `
(() => {
    const interactive = [];
    const seen = new Set();
    const vh = window.innerHeight;
    const vw = window.innerWidth;
    const selectors =
        'button, a, input, textarea, select, [role="button"], h1, h2, h3, [role="tab"], [role="checkbox"], [role="textbox"], [role="searchbox"], [contenteditable="true"], summary, [onclick]';

    function normalizeText(text) {
        return text
            .replace(/[\\u2018\\u2019]/g, "'")
            .replace(/[\\u201C\\u201D]/g, '"')
            .replace(/\\u2013|\\u2014/g, '-')
            .replace(/\\u00A0/g, ' ')
            .trim();
    }

    function getType(el) {
        const tag = el.tagName.toLowerCase();
        if (tag === 'textarea')  return 'textarea';
        if (tag === 'select')    return 'dropdown';
        if (tag === 'a')         return 'link';
        if (tag === 'input') {
            if (el.type === 'submit' || el.type === 'button') return 'button';
            if (el.type === 'search') return 'searchbox';
            return 'input';
        }
        if (tag === 'button') return 'button';
        if (['h1','h2','h3'].includes(tag)) return 'heading';
        if (tag === 'summary') return 'button';
        
        const role = el.getAttribute('role');
        if (role) return role;
        
        if (el.getAttribute('contenteditable') === 'true') return 'input';
        if (el.hasAttribute('onclick')) return 'button';
        
        return tag;
    }

    document.querySelectorAll(selectors).forEach(el => {
        const rect = el.getBoundingClientRect();
        
        let rawText = el.innerText?.trim()
                      || el.placeholder
                      || el.getAttribute('aria-label')
                      || el.title
                      || el.alt
                      || el.name
                      || '';
                      
        let text = normalizeText(rawText);
        let type = getType(el);
        
        if (text === '') {
            text = '[' + type.charAt(0).toUpperCase() + type.slice(1) + ']';
        }
        
        const key = text + '-' + Math.round(rect.x) + '-' + Math.round(rect.y);

        if (
            rect.width  > 0 &&
            rect.height > 0 &&
            rect.y      >= 0 &&
            rect.y      <= vh &&
            rect.x      >= 0 &&
            rect.x      <= vw &&
            !seen.has(key)
        ) {
            seen.add(key);
            interactive.push({
                t:  type,
                tx: text.slice(0, 80),
                x:  Math.round(rect.x),
                y:  Math.round(rect.y)
            });
        }
    });

    return interactive;
})()
`;

// Safe token estimator (Standard BPE ~ 3.8 chars/token)
function estimateTokens(text) {
  if (!text || typeof text !== "string") return 0;
  return Math.ceil(text.length / 3.8);
}

// ─────────────────────────────────────────────────────────────────────────────
// Test Sites
// ─────────────────────────────────────────────────────────────────────────────
const TEST_SITES = [
  { name: "Hacker News (Dense Text & Links)", url: "https://news.ycombinator.com" },
  { name: "GitHub Trending (Modern Dev UI)", url: "https://github.com/trending" },
  { name: "Books to Scrape (E-Commerce Catalog)", url: "https://books.toscrape.com" },
  { name: "The Internet Herokuapp (Login Form)", url: "https://the-internet.herokuapp.com/login" },
  { name: "Stripe Homepage (Dynamic Modern SPA)", url: "https://stripe.com" }
];

const CLOUD_API_URL = "https://wizang-eyes.victoriouspond-4f19581e.centralindia.azurecontainerapps.io/v1/perceive";

async function runBenchmark() {
  console.log("================================================================================");
  console.log("             WIZANG EYES vs. MICROSOFT PLAYWRIGHT MCP BENCHMARK                 ");
  console.log("================================================================================\n");

  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    viewport: { width: 1280, height: 800 },
    userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
  });

  const page = await context.newPage();
  const summaryResults = [];

  for (const site of TEST_SITES) {
    console.log(`\nTesting: [${site.name}] -> ${site.url}`);
    const siteSlug = site.name.toLowerCase().replace(/[^a-z0-9]+/g, "_");

    try {
      // 1. Load Page with consistent state
      await page.goto(site.url, { waitUntil: "domcontentloaded", timeout: 25000 });
      await page.waitForTimeout(1500); // Allow dynamic hydration to settle

      // ───────────────────────────────────────────────────────────────────────
      // METHOD A: Microsoft Playwright MCP (ariaSnapshot)
      // ───────────────────────────────────────────────────────────────────────
      const pwStart = performance.now();
      let ariaSnapshot = "";
      
      try {
        if (typeof page.locator === "function") {
          ariaSnapshot = (await page.locator("body").ariaSnapshot()) || "";
        }
      } catch (pwErr) {
        try {
          ariaSnapshot = (await page.locator(":root").ariaSnapshot()) || "";
        } catch (e2) {
          ariaSnapshot = `[ARIA Snapshot Error: ${e2.message}]`;
        }
      }
      
      const pwEnd = performance.now();
      const pwLatency = Math.round(pwEnd - pwStart);
      const pwTokens = estimateTokens(ariaSnapshot);

      // Save raw Playwright snapshot
      fs.writeFileSync(path.join(resultsDir, `${siteSlug}_playwright_mcp.yaml`), ariaSnapshot || "", "utf8");

      // ───────────────────────────────────────────────────────────────────────
      // METHOD B: Wizang EYES (Semantic 2D Coordinate Extractor)
      // ───────────────────────────────────────────────────────────────────────
      const eyesStart = performance.now();
      const rawElements = (await page.evaluate(EYES_EXTRACT_JS)) || [];
      const eyesEnd = performance.now();
      const eyesLatency = Math.round(eyesEnd - eyesStart);

      // Format EYES minimal LLM representation
      const eyesOutput = JSON.stringify(rawElements);
      const eyesTokens = estimateTokens(eyesOutput);
      const eyesElementCount = rawElements.length;

      // Save raw EYES snapshot
      fs.writeFileSync(path.join(resultsDir, `${siteSlug}_eyes.json`), JSON.stringify(rawElements, null, 2), "utf8");

      // ───────────────────────────────────────────────────────────────────────
      // METHOD C: Live Cloud API Test
      // ───────────────────────────────────────────────────────────────────────
      let cloudLatency = "N/A";
      try {
        const cloudStart = performance.now();
        const response = await fetch(CLOUD_API_URL, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url: site.url, viewport_width: 1280, viewport_height: 800 })
        });
        const cloudEnd = performance.now();
        if (response.ok) {
          cloudLatency = `${Math.round(cloudEnd - cloudStart)}ms`;
        } else {
          cloudLatency = `HTTP ${response.status}`;
        }
      } catch (err) {
        cloudLatency = "Unreachable (Dev mode)";
      }

      // Calculate Savings
      const tokenDiff = pwTokens - eyesTokens;
      const tokenPercent = pwTokens > 0 ? Math.round((tokenDiff / pwTokens) * 100) : 0;

      summaryResults.push({
        site: site.name,
        pwTokens,
        eyesTokens,
        tokenSavings: `${tokenPercent > 0 ? "+" : ""}${tokenPercent}%`,
        pwLatency: `${pwLatency}ms`,
        eyesLatency: `${eyesLatency}ms`,
        eyesElements: eyesElementCount,
        cloudLatency
      });

      console.log(`  ✓ Playwright MCP: ${pwTokens} tokens | ${pwLatency}ms`);
      console.log(`  ✓ Wizang EYES:   ${eyesTokens} tokens | ${eyesLatency}ms | ${eyesElementCount} elements`);
      console.log(`  ✓ Cloud Roundtrip: ${cloudLatency}`);
      console.log(`  📊 Token Difference: ${tokenPercent}% reduction with EYES`);

    } catch (err) {
      console.error(`  ✗ Error testing ${site.name}:`, err);
    }
  }

  await browser.close();

  // Print Summary Table
  console.log("\n================================================================================");
  console.log("                            FINAL BENCHMARK RESULTS                             ");
  console.log("================================================================================");
  console.table(summaryResults);

  console.log(`\nRaw snapshot outputs saved in: ${resultsDir}`);
}

runBenchmark().catch(console.error);
