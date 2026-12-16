# Installed skills library

153 free skills from open-source upstream repositories, selected from the daily cross-platform top-100 ranking at [LinklyAI/best-skills](https://github.com/LinklyAI/best-skills) (10,000+ skills tracked) plus the official n8n skill repositories.

- Full list with descriptions: [CATALOG.md](CATALOG.md)
- Exact upstream repositories, licences and pinned commits: [UPSTREAM.json](UPSTREAM.json)
- Licence texts: `_licenses/`

## Layout

| Folder | Skills | Upstream | Licence |
|---|---|---|---|
| `n8n-official/` | 15 | [n8n-io/skills](https://github.com/n8n-io/skills) | Apache-2.0 |
| `n8n-community/` | 15 | [czlonkowski/n8n-skills](https://github.com/czlonkowski/n8n-skills) | MIT |
| `superpowers/` | 15 | [obra/superpowers](https://github.com/obra/superpowers) | MIT |
| `mattpocock/` | 25 | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT |
| `remotion/` | 15 | [remotion-dev/skills](https://github.com/remotion-dev/skills) | Remotion licence |
| `anthropic/` | 15 | [anthropics/skills](https://github.com/anthropics/skills) | Apache-2.0 per skill |
| `vercel/` | 9 | [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) | see upstream |
| `uiux/` | 7 | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | MIT |
| `agent-browser/` | 1 | [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser) | Apache-2.0 |
| `discovery/` | 2 | vercel-labs/skills, LinklyAI/best-skills | MIT / CC BY 4.0 |
| `security/` | 33 | [trailofbits/skills](https://github.com/trailofbits/skills) | CC BY-SA 4.0 |

## Local install

Every skill folder is also copied flat to `.claude/skills/<skill-name>/SKILL.md` so Claude-compatible agents find it. The existing studio skill stays at `.claude/skills/SKILL.md`.

To install a single skill elsewhere with the official skills CLI:

```bash
npx skills add https://github.com/n8n-io/skills --skill n8n-agents-official
npx skills add https://github.com/czlonkowski/n8n-skills --skill n8n-workflow-patterns
```

To refresh a whole vendor later, clone the upstream repository and copy its skill folders again. Keep `UPSTREAM.json` in sync with the new commit.
