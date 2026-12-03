#!/usr/bin/env node
// Run a scenario against a running app in headless Chromium and write evidence.
// Usage: node runtime-verify.mjs <scenario.json> [--out evidence/<name>]
// Exit: 0 all checks passed, 1 a check or a log rule failed, 2 not run (no Playwright, bad scenario).
import { createRequire } from "node:module";
import { readFileSync, mkdirSync, writeFileSync, readdirSync, rmSync } from "node:fs";
import { join, resolve } from "node:path";

const SCENARIO_LIMIT_MS = 120000;
const STEP_LIMIT_MS = 15000;
const SETTLE_MS = Number(process.env.RUNTIME_VERIFY_SETTLE_MS ?? 1500);
const MIN_PLAYWRIGHT = [1, 38];

function notRun(why) {
  console.error(`not run: ${why}`);
  process.exit(2);
}

function loadPlaywright() {
  const roots = [process.env.PLAYWRIGHT_DIR, process.cwd()].filter(Boolean).map((d) => resolve(d));
  for (const root of roots) {
    try {
      const req = createRequire(join(root, "noop.js"));
      const [major, minor] = req("playwright/package.json").version.split(".").map(Number);
      if (major < MIN_PLAYWRIGHT[0] || (major === MIN_PLAYWRIGHT[0] && minor < MIN_PLAYWRIGHT[1])) {
        notRun(`Playwright ${major}.${minor} is too old: context-level console and page-error events need ${MIN_PLAYWRIGHT.join(".")} or newer`);
      }
      return req("playwright");
    } catch (e) {
      if (e.code !== "MODULE_NOT_FOUND") throw e;
    }
  }
  return null;
}

function parseArgs(argv) {
  const args = { scenario: null, out: null };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--out") args.out = argv[++i];
    else if (!args.scenario) args.scenario = argv[i];
    else notRun(`unknown argument ${argv[i]}`);
  }
  if (!args.scenario) notRun("usage: runtime-verify.mjs <scenario.json> [--out dir]");
  return args;
}

const STEP_KINDS = ["goto", "click", "fill", "expectText", "expectUrl", "screenshot"];

function readScenario(path) {
  let s;
  try {
    s = JSON.parse(readFileSync(path, "utf8"));
  } catch (e) {
    notRun(`cannot read scenario ${path}: ${e.message}`);
  }
  if (!s.name || !/^[a-z0-9][a-z0-9-]*$/.test(s.name)) notRun("scenario needs a `name` of lowercase letters, digits and dashes");
  if (!s.baseUrl) notRun("scenario needs a `baseUrl`");
  if (!Array.isArray(s.steps) || s.steps.length === 0) notRun("scenario needs a non-empty `steps` list");
  for (const [i, step] of s.steps.entries()) {
    const kinds = Object.keys(step).filter((k) => STEP_KINDS.includes(k));
    if (kinds.length !== 1) notRun(`step ${i + 1} must have exactly one of ${STEP_KINDS.join(", ")}`);
  }
  return s;
}

async function runStep(page, base, step, shotDir, shotNo) {
  if ("goto" in step) await page.goto(new URL(step.goto, base).href, { timeout: STEP_LIMIT_MS });
  else if ("click" in step) await page.click(step.click, { timeout: STEP_LIMIT_MS });
  else if ("fill" in step) await page.fill(step.fill[0], step.fill[1], { timeout: STEP_LIMIT_MS });
  else if ("expectText" in step) await page.getByText(step.expectText).first().waitFor({ timeout: STEP_LIMIT_MS });
  else if ("expectUrl" in step) {
    if (!page.url().includes(step.expectUrl)) throw new Error(`url ${page.url()} lacks ${step.expectUrl}`);
  } else if ("screenshot" in step) {
    const file = `shot-${String(shotNo).padStart(2, "0")}-${step.screenshot.replace(/[^a-z0-9-]/gi, "-")}.png`;
    await page.screenshot({ path: join(shotDir, file), fullPage: true });
    return file;
  }
  return null;
}

async function main() {
  if (!Number.isFinite(SETTLE_MS) || SETTLE_MS < 0) notRun("RUNTIME_VERIFY_SETTLE_MS must be a number of milliseconds, 0 or more");
  const args = parseArgs(process.argv.slice(2));
  const scenario = readScenario(args.scenario);
  const out = resolve(args.out ?? join("evidence", scenario.name));
  mkdirSync(out, { recursive: true });
  for (const f of readdirSync(out)) {
    if (f === "report.md" || f === "console.json" || f === "network.json" || /^shot-\d+-.*\.png$/.test(f)) rmSync(join(out, f));
  }
  const pw = loadPlaywright();
  if (!pw) notRun("Playwright not found: install it in the repo being verified, or set PLAYWRIGHT_DIR");
  const base = new URL(scenario.baseUrl).href;
  const origin = new URL(base).origin;

  let browser;
  try {
    browser = await pw.chromium.launch({ headless: true });
  } catch (e) {
    notRun(`cannot start Chromium: ${e.message.split("\n")[0]}`);
  }
  const context = await browser.newContext();
  const consoleLog = [];
  const network = [];
  const problems = [];
  context.on("console", (m) => {
    consoleLog.push({ type: m.type(), text: m.text() });
    if (m.type() === "error" || m.type() === "assert") problems.push(`console ${m.type()}: ${m.text()}`);
  });
  context.on("weberror", (w) => {
    consoleLog.push({ type: "pageerror", text: w.error().message });
    problems.push(`page error: ${w.error().message}`);
  });
  context.on("requestfailed", (r) => {
    network.push({ url: r.url(), status: null, failure: r.failure()?.errorText ?? "failed" });
    problems.push(`request failed: ${r.url()}`);
  });
  context.on("response", (r) => {
    network.push({ url: r.url(), status: r.status() });
    if (r.status() >= 400) problems.push(`http ${r.status()}: ${r.url()}`);
  });
  const page = await context.newPage();

  const steps = [];
  const deadline = Date.now() + SCENARIO_LIMIT_MS;
  let shots = 0;
  for (const [i, step] of scenario.steps.entries()) {
    const label = JSON.stringify(step);
    if (Date.now() > deadline) {
      steps.push({ n: i + 1, step: label, ok: false, error: "scenario time limit" });
      problems.push("scenario time limit");
      break;
    }
    try {
      const file = await runStep(page, base, step, out, "screenshot" in step ? ++shots : shots);
      steps.push({ n: i + 1, step: label, ok: true, ...(file ? { file } : {}) });
    } catch (e) {
      const error = e.message.split("\n")[0];
      steps.push({ n: i + 1, step: label, ok: false, error });
      problems.push(`step ${i + 1} failed: ${error}`);
      break;
    }
  }
  if (!problems.length) {
    for (let round = 0; round < 3; round++) {
      await Promise.all(context.pages().map((p) => p.waitForLoadState("networkidle", { timeout: STEP_LIMIT_MS }).catch(() => {})));
      await page.waitForTimeout(500);
    }
    await page.waitForTimeout(SETTLE_MS);
  }
  await browser.close();

  const verdict = problems.length === 0 ? "PASS" : "FAIL";
  writeFileSync(join(out, "console.json"), JSON.stringify(consoleLog, null, 2) + "\n");
  writeFileSync(join(out, "network.json"), JSON.stringify(network.filter((n) => n.url.startsWith(origin) || n.failure), null, 2) + "\n");
  const report = [
    `# Runtime verification: ${scenario.name}`,
    "",
    `Verdict: ${verdict}`,
    `Base URL: ${base}`,
    `Settle after the last step: ${SETTLE_MS} ms`,
    `Steps: ${steps.filter((s) => s.ok).length} of ${scenario.steps.length} passed`,
    "",
    ...steps.map((s) => `${s.n}. ${s.ok ? "PASS" : "FAIL"} ${s.step}${s.error ? ` (${s.error})` : ""}${s.file ? ` -> ${s.file}` : ""}`),
    "",
    problems.length ? "Problems:" : "Problems: none",
    ...problems.map((p) => `- ${p}`),
    "",
  ].join("\n");
  writeFileSync(join(out, "report.md"), report);
  console.log(report);
  process.exit(verdict === "PASS" ? 0 : 1);
}

main().catch((e) => notRun(e.message));
