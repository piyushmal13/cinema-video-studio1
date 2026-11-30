# Contributing

This repository uses a trunk-based workflow: `main` is always releasable and is
protected. Every change lands through a pull request with green CI.

## Local setup

```bash
npm ci
python -m pip install -r requirements.txt
```

Node 20 and Python 3.11 match CI. Optional heavy integrations (ComfyUI, WhisperX,
OTIO) are described in `docs/FREE_OPEN_SOURCE_AI_STACK.md`.

## Branch names

Use a type prefix and a short kebab-case summary:

```text
feat/telegram-reference-ingestion
fix/ocr-same-line-overlap
chore/ci-hardening
docs/provider-matrix
```

## Commits and PR titles

Both follow [Conventional Commits](https://www.conventionalcommits.org/):

```text
feat(renderer): add vertical safe-zone guard
fix(worker): dedupe Telegram retries by update_id
chore(deps): bump remotion packages
```

Allowed types: `feat`, `fix`, `chore`, `docs`, `refactor`, `test`, `perf`, `ci`,
`build`, `revert`. The PR title check enforces the same format, and squash merges
use the PR title as the commit subject.

## Before opening a PR

Run the same gates as CI:

```bash
npm test
python -m unittest discover -s tests
npx tsc --noEmit
```

For visual or rendering changes, include a screenshot, rendered sample, or the
relevant report from `out/` in the PR description. Do not commit generated media;
`out/`, `public/media/*`, and caches are ignored.

## Review and merge

- Keep PRs focused; split unrelated refactors from behavior changes.
- CI must pass: `test`, `conventional-title`, and CodeQL.
- Resolve all review conversations before merging.
- Merge with **Squash and merge**; the branch is deleted automatically.
- `main` is linear: no merge commits, force pushes, or direct pushes.

## Releases

Releases are tag-driven. Update `package.json` and `CHANGELOG.md`, merge to
`main`, then push a matching tag:

```bash
git tag v3.0.1
git push origin v3.0.1
```

The `Release` workflow verifies the tag matches `package.json` and publishes
generated release notes. The render workflow is dispatched separately by the
Telegram bridge and is not part of the release gate.
