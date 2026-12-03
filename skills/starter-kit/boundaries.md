# Module-boundary check: recipes by stack (CPB-25)

A rule in prose ("the UI never imports the database layer") is ignored under load; a check that fails the build is not. Pick the repo's layers in `/starter-kit` step 3, write them into the `## Boundaries` section of its `CLAUDE.md`, add one of these checks, and put its command in `## Verify` (and in a per-edit lint if the stack has a fast one). The failure message should say how to fix it, because an agent reads it, not the rule.

## Python: import-linter
`pyproject.toml`:
```toml
[tool.importlinter]
root_package = "app"

[[tool.importlinter.contracts]]
name = "ui does not reach infrastructure"
type = "forbidden"
source_modules = ["app.ui"]
forbidden_modules = ["app.infra", "app.db"]
```
Verify: `lint-imports`. A layered app uses `type = "layers"` with `layers = ["app.ui", "app.service", "app.infra"]`.

## TypeScript or JavaScript: dependency-cruiser
`.dependency-cruiser.cjs`:
```js
module.exports = {
  forbidden: [
    { name: "ui-not-to-main", severity: "error",
      comment: "The UI reaches the main process through the IPC wrapper, never by import.",
      from: { path: "^src/renderer" }, to: { path: "^src/main" } },
    { name: "no-circular", severity: "error", from: {}, to: { circular: true } },
  ],
};
```
Verify: `npx depcruise src --config .dependency-cruiser.cjs`. The same rule for ESLint users: `eslint-plugin-boundaries`.

## Any stack: a grep fallback
A script that fails when a forbidden import appears, run in Verify and kept at zero hits:
```sh
! grep -rnE "from ['\"].*(/infra|/db)" src/ui
```
Write it as a script with a message that names the fix, not a bare grep.

## Rules of thumb
- One boundary per real mistake you have seen, not a full architecture diagram on day one.
- A boundary check never gets a suppression comment to pass; fix the import, or change the contract in its own reviewed change.
- A repeated review FAIL about structure becomes a new contract (see `## Guardrails` in the sdlc skill).
