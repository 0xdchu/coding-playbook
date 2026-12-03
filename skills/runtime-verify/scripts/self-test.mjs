#!/usr/bin/env node
// Self-test of runtime-verify.mjs against a local page. Skips (exit 0, says so) when Playwright is not found.
import http from "node:http";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { mkdtempSync, readFileSync, existsSync, writeFileSync, rmSync, mkdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const tool = join(here, "runtime-verify.mjs");
const pages = {
  "/ok": "<h1>Hello</h1><button onclick=\"document.body.insertAdjacentHTML('beforeend','<p>Clicked</p>')\">Go</button>",
  "/console-error": "<h1>Bad</h1><script>console.error('boom')</script>",
  "/late-fetch": "<h1>Late</h1><script>setTimeout(()=>fetch('/nope.json'),400)</script>",
  "/timer-error": "<h1>Timer</h1><script>setTimeout(()=>{throw new Error('late boom')},300)</script>",
  "/assert": "<h1>Assert</h1><script>console.assert(false,'assert boom')</script>",
  "/popup-slow": "<h1>Popup</h1><button onclick=\"window.open('/slow-fail')\">Open</button>",
  "/slow-fail": "<h1>Slow</h1><script>fetch('/slow-500')</script>",
  "/popup": "<h1>Popup</h1><button onclick=\"window.open('/console-error')\">Open</button>",
  "/missing-asset": "<h1>Asset</h1><script src=\"/nope.js\"></script>",
};
const server = http.createServer((req, res) => {
  if (req.url === "/slow-500") {
    setTimeout(() => {
      res.statusCode = 500;
      res.end("slow");
    }, 8000);
    return;
  }
  const body = pages[req.url];
  res.statusCode = body ? 200 : 404;
  res.setHeader("content-type", req.url.endsWith(".js") ? "text/javascript" : "text/html");
  res.end(body ?? "");
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const base = `http://127.0.0.1:${server.address().port}`;
const work = mkdtempSync(join(tmpdir(), "rv-"));
let failed = 0;

const hasPlaywright = () => {
  for (const root of [process.env.PLAYWRIGHT_DIR, process.cwd()].filter(Boolean)) {
    try {
      createRequire(join(resolve(root), "noop.js"))("playwright");
      return true;
    } catch {}
  }
  return false;
};

function spawnTool(args, opts) {
  return new Promise((done) => {
    const child = spawn("node", [tool, ...args], opts);
    let text = "";
    child.stdout.on("data", (d) => (text += d));
    child.stderr.on("data", (d) => (text += d));
    child.on("close", (status) => done({ status, text }));
  });
}

async function run(name, steps, want, extra = {}) {
  const scenario = join(work, `${name}.json`);
  writeFileSync(scenario, JSON.stringify({ name, baseUrl: base, steps }));
  const out = extra.out ?? join(work, `out-${name}`);
  const p = await spawnTool([scenario, "--out", out], { cwd: extra.cwd ?? process.cwd(), env: { ...process.env, ...extra.env } });
  const ok = p.status === want && (!extra.contains || p.text.includes(extra.contains));
  console.log(`${ok ? "ok  " : "FAIL"} ${name}: exit ${p.status} (want ${want})`);
  if (!ok) {
    failed++;
    console.log(p.text);
  }
  return out;
}

const noPlaywright = join(work, "empty");
await run("no-playwright", [{ goto: "/ok" }], 2, { cwd: tmpdir(), env: { PLAYWRIGHT_DIR: noPlaywright }, contains: "not run: Playwright not found" });
await run("bad-settle", [{ goto: "/ok" }], 2, { env: { RUNTIME_VERIFY_SETTLE_MS: "abc" }, contains: "must be a number" });
await run("bad-step", [{ goto: "/ok", click: "x" }], 2, { contains: "exactly one of" });

if (!hasPlaywright()) {
  console.log("not run: Playwright not found here; the browser cases were skipped");
} else {
  const pass = await run("pass", [{ goto: "/ok" }, { expectText: "Hello" }, { click: "button" }, { expectText: "Clicked" }, { expectUrl: "/ok" }, { screenshot: "done" }], 0);
  for (const f of ["console.json", "network.json", "report.md", "shot-01-done.png"]) {
    if (!existsSync(join(pass, f))) {
      failed++;
      console.log(`FAIL pass: missing ${f}`);
    }
  }
  const e1 = await run("console-error", [{ goto: "/console-error" }], 1);
  const e2 = await run("missing-asset", [{ goto: "/missing-asset" }], 1);
  const e3 = await run("failed-check", [{ goto: "/ok" }, { expectText: "Nope" }], 1);
  const e4 = await run("bad-url", [{ goto: "/ok" }, { expectUrl: "/other" }], 1);
  const e5 = await run("late-fetch", [{ goto: "/late-fetch" }, { expectText: "Late" }, { screenshot: "late" }], 1);
  const e6 = await run("timer-error", [{ goto: "/timer-error" }, { expectText: "Timer" }], 1);
  const e7 = await run("assert", [{ goto: "/assert" }, { expectText: "Assert" }], 1);
  const e8 = await run("popup", [{ goto: "/popup" }, { click: "button" }, { screenshot: "popup" }], 1);
  const e9 = await run("popup-slow", [{ goto: "/popup-slow" }, { click: "button" }], 1);
  const named = [[e9, "http 500"], [e5, "http 404"], [e6, "page error: late boom"], [e7, "console assert"], [e8, "console error: boom"], [e1, "console error: "], [e2, "http 404"], [e3, "step 2 failed"], [e4, "step 2 failed"]];
  for (const [dir, text] of named) {
    if (!readFileSync(join(dir, "report.md"), "utf8").includes(text)) {
      failed++;
      console.log(`FAIL ${dir}: report does not name "${text}"`);
    }
  }
}
const fake = join(work, "fake-pw");
mkdirSync(join(fake, "node_modules", "playwright"), { recursive: true });
writeFileSync(join(fake, "node_modules", "playwright", "package.json"), '{"name":"playwright","version":"1.65.0","main":"index.js"}');
writeFileSync(join(fake, "node_modules", "playwright", "index.js"), "module.exports={chromium:{launch:async()=>{throw new Error('no chromium')}}}");
const staleNone = join(work, "out-stale-none");
mkdirSync(staleNone);
writeFileSync(join(staleNone, "report.md"), "Verdict: PASS\n");
await run("stale-no-playwright", [{ goto: "/ok" }], 2, { cwd: tmpdir(), env: { PLAYWRIGHT_DIR: noPlaywright }, contains: "Playwright not found", out: staleNone });
if (existsSync(join(staleNone, "report.md"))) {
  failed++;
  console.log("FAIL stale-no-playwright: an old report.md survived a run that found no Playwright");
}
const old = join(work, "old-pw");
mkdirSync(join(old, "node_modules", "playwright"), { recursive: true });
writeFileSync(join(old, "node_modules", "playwright", "package.json"), '{"name":"playwright","version":"1.20.0","main":"index.js"}');
writeFileSync(join(old, "node_modules", "playwright", "index.js"), "module.exports={}");
await run("old-playwright", [{ goto: "/ok" }], 2, { cwd: tmpdir(), env: { PLAYWRIGHT_DIR: old }, contains: "too old" });
const staleSettle = join(work, "out-stale-settle");
mkdirSync(staleSettle);
writeFileSync(join(staleSettle, "report.md"), "Verdict: PASS\n");
await run("stale-bad-settle", [{ goto: "/ok" }], 2, { env: { RUNTIME_VERIFY_SETTLE_MS: "abc" }, contains: "must be a number", out: staleSettle });
if (existsSync(join(staleSettle, "report.md"))) {
  failed++;
  console.log("FAIL stale-bad-settle: an old report.md survived a run with a bad settle value");
}
const stale = join(work, "out-stale");
mkdirSync(stale);
writeFileSync(join(stale, "report.md"), "Verdict: PASS\n");
await run("stale", [{ goto: "/ok" }], 2, { env: { PLAYWRIGHT_DIR: fake }, contains: "cannot start Chromium", out: stale });
if (existsSync(join(stale, "report.md"))) {
  failed++;
  console.log("FAIL stale: an old report.md survived a run that could not start");
}
server.close();
rmSync(work, { recursive: true, force: true });
console.log(failed ? `FAIL: ${failed} case(s)` : "PASS");
process.exit(failed ? 1 : 0);
