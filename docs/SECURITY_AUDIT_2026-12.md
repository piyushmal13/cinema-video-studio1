# Dependency security audit — 8 Dec 2026

## Source of truth

Alerts were read from the repository's Dependabot page:
`https://github.com/piyushmal13/cinema-video-studio1/security/dependabot`
Four open alerts, all transitive npm packages in `package-lock.json`.

## Findings

| # | Package | Severity | Advisory | Installed before | Fix |
|---|---|---|---|---|---|
| 1 | `cross-spawn` | Critical | Command injection on Windows when spawning batch files (CVE-2026-137199) | 7.0.6 | 7.1.2 |
| 2 | `cross-spawn` | High | Argument injection on Windows via backslashes before a double quote | 7.0.6 | 7.1.2 |
| 3 | `cross-spawn` | High | Command injection when the command is not a plain program name or path | 7.0.6 | 7.1.2 |
| 4 | `ws` | High | Memory exhaustion DoS via unbounded automatic pong responses (CVE-2026-140009 / GHSA-37g9-w4hg-h9qr) | 8.21.0 | 8.23.1 |

### Why each matters here

- `cross-spawn@7.0.6` arrives through `cross-env@7.0.3` (via `@react-three/drei`)
  and `execa@5.1.1` (via `@remotion/renderer`). Both are developer/render-time
  process launchers. On Windows, a crafted argument reaching a `.bat`/`.cmd`
  file can break out into `cmd.exe` — a real risk because this studio's CI and
  local runs are on Windows and spawn FFmpeg/Remotion commands.
- `ws@8.21.0` arrives through `@remotion/renderer`, which uses a WebSocket to
  coordinate parallel render workers. A hostile or compromised peer could send
  unbounded Ping frames and exhaust Node memory. The render workflow is short
  lived, but a long-running studio server would be exposed.

### Fix applied

`package.json` now pins safe transitive versions with npm overrides:

```json
"overrides": {
  "cross-spawn": "7.1.2",
  "ws": "8.23.1"
}
```

`npm install` regenerated `package-lock.json`. `npm ls` confirms both overrides
are active across every dependency path. No direct dependency version changed.

### Verification

- `npm ls cross-spawn ws --all` → 7.1.2 / 8.23.1 everywhere.
- `npm test`, `npx tsc --noEmit`, and a Remotion still render pass after the
  override (see commit history).
- GitHub alerts should be rechecked after the push; Dependabot closes them once
  it re-analyses the updated lockfile.

## Out of scope / not claimed

### Secret scanning (1 open alert)

The public secret-scanning page reported a Google API key (prefix `AIzaSyDQ…`)
detected in `scripts/generate_assets.py`, opened 11 days ago and labelled a
**public leak**. Git history shows commit `3662bc0` accidentally placed both a
Google key and an xAI-style key into `os.environ.get(...)` *names*; commit
`e695ebc` removed them, so the working tree is clean.

**Action required by the repository owner, not by code:** both keys must be
revoked/rotated at their providers. Deleting a commit does not un-leak a key.
Add the replacements only as GitHub Actions secrets / Cloudflare secrets, never
in source. Run `python scripts/secret_guard.py --root .` before pushing; it is
now a CI step in `.github/workflows/test.yml`.
- Code scanning findings (5) were not individually reviewed here.
- Hosted AI provider quotas, prompt injection from untrusted research context,
  and media licence compliance are separate concerns documented in
  `docs/REEL_VARIETY_AND_QUALITY.md` and `docs/FREE_HARDCORE_STACK.md`.
