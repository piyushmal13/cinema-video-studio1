# Upstream skills status

Generated: 2026-12-16T11:58:48Z by `python3 stack/track_upstream.py`.

Source of truth for pinned commits and licences: `skills/UPSTREAM.json`.
Tracking uses `git ls-remote` on public GitHub repositories. No API key, token or paid service is needed.
This file only reports status. It never changes files in `skills/`. Update a pack only after review.

Summary: 1 baseline, 10 current · 11 upstream repos.

| Vendor | Repository | Licence | Pinned | Latest HEAD | Status |
|---|---|---|---|---|---|
| n8n-official | [n8n-io/skills](https://github.com/n8n-io/skills) | Apache-2.0 | `626f50fdf293` | `626f50fdf293` | current |
| n8n-community | [czlonkowski/n8n-skills](https://github.com/czlonkowski/n8n-skills) | MIT | `f370a6c7085e` | `f370a6c7085e` | current |
| superpowers | [obra/superpowers](https://github.com/obra/superpowers) | MIT | `522986dabe61` | `522986dabe61` | current |
| mattpocock | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT | `0cf239c83ccd` | `0cf239c83ccd` | current |
| remotion | [remotion-dev/skills](https://github.com/remotion-dev/skills) | Remotion licence (see upstream) | `5aa7ec5dea3e` | `5aa7ec5dea3e` | current |
| anthropic | [anthropics/skills](https://github.com/anthropics/skills) | Apache-2.0 per skill | `c82f95bc9d46` | `c82f95bc9d46` | current |
| vercel | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) | MIT (see upstream) | `18e8440f8e9e` | `18e8440f8e9e` | current |
| uiux | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | MIT | `4c3e245ba35b` | `4c3e245ba35b` | current |
| agent-browser | [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser) | Apache-2.0 | `d0f06133e8e3` | `d0f06133e8e3` | current |
| security | [trailofbits/skills](https://github.com/trailofbits/skills) | CC BY-SA 4.0 | `c8b882174a4a` | `c8b882174a4a` | current |
| discovery | [vercel-labs/skills + LinklyAI/best-skills](https://github.com/vercel-labs/skills) | MIT / CC BY 4.0 | `snapshot best-100.csv 2026-1` | `aa68c188ed11` | baseline snapshot (not a commit pin) — latest aa68c188ed11 |

## How to act on an update

1. Open the upstream repository and review the diff from your pinned commit.
2. Check the licence still allows reuse and record it in `skills/UPSTREAM.json`.
3. Copy changed skill files into `skills/<vendor>/...`, update the pinned commit, then run
   `bash stack/install-free-stack.sh --skills` and `python3 qa/qa.py build`.
4. Re-run the ProfileForge tests if the change touches project-facing skills.

## Free-stack check

All recorded upstream licences are open source or free to reuse (Apache-2.0, MIT, CC BY-SA 4.0, CC BY 4.0,
or upstream-specific terms noted in the table). No paid service is required by the installed skills,
the Q&A base, the stack scripts or ProfileForge.
