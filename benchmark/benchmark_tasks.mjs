import { chromium } from "playwright";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// ─────────────────────────────────────────────────────────────────────────────
// Gemini API Configuration
// ─────────────────────────────────────────────────────────────────────────────
const GEMINI_API_KEY = process.env.GEMINI_API_KEY || process.env.GOOGLE_API_KEY || "";
const GEMINI_MODEL = "gemini-1.5-flash"; // Free tier model

if (!GEMINI_API_KEY) {
  console.log("\n⚠️  WARNING: GEMINI_API_KEY environment variable is not set!");
  console.log("Run: export GEMINI_API_KEY=\"your-free-key-from-aistudio.google.com\"\n");
}

// ─────────────────────────────────────────────────────────────────────────────
// EYES DOM Extractor Function (With el.value & Center Coordinates)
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
        
        // Priority: current input value > innerText > placeholder > aria-label > title/alt/name
        let rawText = (el.value !== undefined && el.value !== '' ? el.value : '')
                      || el.innerText?.trim()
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
        
        // EXACT CENTER COORDINATES for 100% reliable mouse clicks
        const centerX = Math.round(rect.x + rect.width / 2);
        const centerY = Math.round(rect.y + rect.height / 2);
        const key = text + '-' + centerX + '-' + centerY;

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
                x:  centerX,
                y:  centerY
            });
        }
    });

    return interactive;
})()
`;

// Helper: Call Gemini REST API with structured response
async function callGemini(systemPrompt, userPrompt) {
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${GEMINI_MODEL}:generateContent?key=${GEMINI_API_KEY}`;
  
  const payload = {
    contents: [
      { role: "user", parts: [{ text: `${systemPrompt}\n\n${userPrompt}` }] }
    ],
    generationConfig: {
      temperature: 0.1,
      responseMimeType: "application/json"
    }
  };

  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });

  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`Gemini API Error (${res.status}): ${errText}`);
  }

  const data = await res.json();
  const text = data.candidates?.[0]?.content?.parts?.[0]?.text || "{}";
  const promptTokens = data.usageMetadata?.promptTokenCount || 0;
  const candidateTokens = data.usageMetadata?.candidatesTokenCount || 0;
  const totalTokens = data.usageMetadata?.totalTokenCount || (promptTokens + candidateTokens);

  return {
    parsed: JSON.parse(text),
    tokens: totalTokens
  };
}

// ─────────────────────────────────────────────────────────────────────────────
// Benchmark Tasks Definition
// ─────────────────────────────────────────────────────────────────────────────
const TASKS = [
  {
    id: "login_flow",
    name: "Task 1: Form Login & Verification",
    url: "https://the-internet.herokuapp.com/login",
    instruction: "Login using username 'tomsmith' and password 'SuperSecretPassword!'. Submit the form and verify you reach the secure area.",
    checkSuccess: async (page) => {
      const content = await page.content();
      return content.includes("You logged into a secure area!") || page.url().includes("/secure");
    }
  },
  {
    id: "ecommerce_price",
    name: "Task 2: Product Search & Price Extraction",
    url: "https://books.toscrape.com",
    instruction: "Find the book 'A Light in the Attic', click on it to open its details page, and extract its price.",
    checkSuccess: async (page) => {
      const content = await page.content();
      return content.includes("£51.77") || page.url().includes("a-light-in-the-attic");
    }
  },
  {
    id: "dropdown_select",
    name: "Task 3: Dropdown Selection",
    url: "https://the-internet.herokuapp.com/dropdown",
    instruction: "Select 'Option 2' from the dropdown list.",
    checkSuccess: async (page) => {
      const selected = await page.$eval("#dropdown", el => el.value);
      return selected === "2";
    }
  }
];

// ─────────────────────────────────────────────────────────────────────────────
// Agent Loop A: Microsoft Playwright MCP
// ─────────────────────────────────────────────────────────────────────────────
async function runPlaywrightAgent(task, browser) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  await page.goto(task.url, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(1000);

  let totalTokens = 0;
  let steps = 0;
  let success = false;
  const history = [];
  const startTime = performance.now();

  const systemPrompt = `
You are an autonomous web agent using Playwright accessibility snapshots.
Goal: ${task.instruction}

Choose ONE action from the following JSON formats:
1. Click element by visible name or text:
{"action": "click", "selector": "text=Login" or "button:has-text('Login')"}
2. Type text into an input:
{"action": "type", "selector": "input#username", "text": "tomsmith"}
3. Select option in a dropdown:
{"action": "select", "selector": "select#dropdown", "value": "2"}
4. Finish task:
{"action": "finish", "result": "summary"}

Respond strictly with valid JSON.
`;

  while (steps < 5) {
    steps++;
    const ariaSnapshot = (await page.locator("body").ariaSnapshot()) || "";
    const historyText = history.length > 0 ? `\nPrevious Actions Completed:\n${history.map((h, i) => `Step ${i + 1}: ${JSON.stringify(h)}`).join("\n")}\n` : "";
    const userPrompt = `Current Step: ${steps}${historyText}\nPage Snapshot:\n${ariaSnapshot}\nWhat is your next action?`;

    const { parsed, tokens } = await callGemini(systemPrompt, userPrompt);
    totalTokens += tokens;
    history.push(parsed);

    console.log(`    [PW Step ${steps}] Action: ${JSON.stringify(parsed)}`);

    if (parsed.action === "finish") {
      break;
    }

    try {
      if (parsed.action === "click") {
        await page.click(parsed.selector, { timeout: 4000 });
      } else if (parsed.action === "type") {
        await page.fill(parsed.selector, parsed.text, { timeout: 4000 });
      } else if (parsed.action === "select") {
        await page.selectOption(parsed.selector, parsed.value, { timeout: 4000 });
      }
      await page.waitForTimeout(1000);
    } catch (err) {
      console.log(`    ⚠️  Action failed: ${err.message}`);
    }

    if (await task.checkSuccess(page)) {
      success = true;
      break;
    }
  }

  const duration = Math.round(performance.now() - startTime);
  await page.close();
  return { success, steps, totalTokens, duration };
}

// ─────────────────────────────────────────────────────────────────────────────
// Agent Loop B: Wizang EYES (With Center Coordinates & History)
// ─────────────────────────────────────────────────────────────────────────────
async function runEyesAgent(task, browser) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  await page.goto(task.url, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(1000);

  let totalTokens = 0;
  let steps = 0;
  let success = false;
  const history = [];
  const startTime = performance.now();

  const systemPrompt = `
You are an autonomous web agent using Wizang EYES 2D coordinate maps.
Goal: ${task.instruction}

You will receive an array of interactive elements with exact {t, tx, x, y} center coordinates.
Choose ONE action from the following JSON formats:
1. Click element at coordinates:
{"action": "click", "x": 155, "y": 344}
2. Type text into an input element:
{"action": "type", "x": 155, "y": 234, "text": "tomsmith"}
3. Select dropdown option:
{"action": "select", "x": 155, "y": 200, "value": "2"}
4. Finish task:
{"action": "finish", "result": "summary"}

Respond strictly with valid JSON.
`;

  while (steps < 5) {
    steps++;
    const elements = (await page.evaluate(EYES_EXTRACT_JS)) || [];
    const historyText = history.length > 0 ? `\nPrevious Actions Completed:\n${history.map((h, i) => `Step ${i + 1}: ${JSON.stringify(h)}`).join("\n")}\n` : "";
    const userPrompt = `Current Step: ${steps}${historyText}\nInteractive Elements:\n${JSON.stringify(elements)}\nWhat is your next action?`;

    const { parsed, tokens } = await callGemini(systemPrompt, userPrompt);
    totalTokens += tokens;
    history.push(parsed);

    console.log(`    [EYES Step ${steps}] Action: ${JSON.stringify(parsed)}`);

    if (parsed.action === "finish") {
      break;
    }

    try {
      if (parsed.action === "click") {
        await page.mouse.click(parsed.x, parsed.y);
      } else if (parsed.action === "type") {
        await page.mouse.click(parsed.x, parsed.y);
        await page.keyboard.press("Control+A");
        await page.keyboard.press("Backspace");
        await page.keyboard.type(parsed.text);
      } else if (parsed.action === "select") {
        await page.evaluate(({ x, y, value }) => {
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
        }, { x: parsed.x, y: parsed.y, value: parsed.value });
      }
      await page.waitForTimeout(1000);
    } catch (err) {
      console.log(`    ⚠️  Action failed: ${err.message}`);
    }

    if (await task.checkSuccess(page)) {
      success = true;
      break;
    }
  }

  const duration = Math.round(performance.now() - startTime);
  await page.close();
  return { success, steps, totalTokens, duration };
}

// ─────────────────────────────────────────────────────────────────────────────
// Main Runner
// ─────────────────────────────────────────────────────────────────────────────
async function runTaskBenchmark() {
  console.log("================================================================================");
  console.log("             BENCHMARK 2: END-TO-END AGENT TASK COMPLETION                      ");
  console.log("             Powered by Google Gemini 1.5 Flash (Free Tier)                     ");
  console.log("================================================================================");

  if (!GEMINI_API_KEY) {
    console.error("❌ ERROR: Please export your free GEMINI_API_KEY before running.");
    console.error("Get a free key at: https://aistudio.google.com/app/apikey");
    process.exit(1);
  }

  const browser = await chromium.launch({ headless: true });
  const results = [];

  for (const task of TASKS) {
    console.log(`\n================================================================================`);
    console.log(`▶ Running: ${task.name}`);
    console.log(`  Goal: ${task.instruction}`);
    console.log(`================================================================================`);

    console.log("\n  [1] Executing with Microsoft Playwright Agent Loop...");
    const pwResult = await runPlaywrightAgent(task, browser);
    console.log(`  ➔ Playwright Result: Success=${pwResult.success ? "✅ YES" : "❌ NO"} | Steps=${pwResult.steps} | Tokens=${pwResult.totalTokens} | Time=${pwResult.duration}ms`);

    console.log("\n  [2] Executing with Wizang EYES Coordinate Agent Loop...");
    const eyesResult = await runEyesAgent(task, browser);
    console.log(`  ➔ EYES Result:       Success=${eyesResult.success ? "✅ YES" : "❌ NO"} | Steps=${eyesResult.steps} | Tokens=${eyesResult.totalTokens} | Time=${eyesResult.duration}ms`);

    const tokenSavings = pwResult.totalTokens > 0
      ? `${Math.round(((pwResult.totalTokens - eyesResult.totalTokens) / pwResult.totalTokens) * 100)}%`
      : "0%";

    const speedup = pwResult.duration > 0
      ? `${(pwResult.duration / eyesResult.duration).toFixed(1)}x`
      : "1.0x";

    results.push({
      task: task.name,
      pwSuccess: pwResult.success ? "✅ PASS" : "❌ FAIL",
      eyesSuccess: eyesResult.success ? "✅ PASS" : "❌ FAIL",
      pwTokens: pwResult.totalTokens,
      eyesTokens: eyesResult.totalTokens,
      tokenSavings: `${tokenSavings.startsWith("-") ? "" : "+"}${tokenSavings}`,
      pwTime: `${pwResult.duration}ms`,
      eyesTime: `${eyesResult.duration}ms`,
      speedup
    });
  }

  await browser.close();

  console.log("\n================================================================================");
  console.log("                     BENCHMARK 2: FINAL RESULTS SUMMARY                         ");
  console.log("================================================================================");
  console.table(results);
}

runTaskBenchmark().catch(console.error);
