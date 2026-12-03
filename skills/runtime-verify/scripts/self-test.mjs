#!/usr/bin/env node
// Self-test of runtime-verify.mjs against a local page. Skips (exit 0, says so) when Playwright is not found.
import http from "node:http";
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { mkdtempSync, readFileSync, existsSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const tool = join(here, "runtime-verify.mjs");
const pages = {
  "/ok": "<h1>Hello</h1><button onclick=\"document.body.insertAdjacentHTML('beforeend','<p>Clicked</p>')\">Go</button>",
  "/console-error": "<h1>Bad</h1><script>console.error('boom')</script>",
  "/missing-asset": "<h1>Asset</h1><script src=\"/nope.js\"></script>",
};
const server = http.createServer((req, res) => {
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
  const out = join(work, `out-${name}`);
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
  const named = [[e1, "console error: "], [e2, "http 404"], [e3, "step 2 failed"], [e4, "step 2 failed"]];
  for (const [dir, text] of named) {
    if (!readFileSync(join(dir, "report.md"), "utf8").includes(text)) {
      failed++;
      console.log(`FAIL ${dir}: report does not name "${text}"`);
    }
  }
}
server.close();
rmSync(work, { recursive: true, force: true });
console.log(failed ? `FAIL: ${failed} case(s)` : "PASS");
process.exit(failed ? 1 : 0);
