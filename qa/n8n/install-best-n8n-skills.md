---
field: "n8n"
question: "Which n8n skills give the best results, and where are they installed?"
answer: "Use the official n8n skills (15 skills) together with the czlonkowski/n8n-skills community set (15 skills). Both are installed in skills/n8n-official/, skills/n8n-community/ and .claude/skills/. Start with using-n8n-skills-official, then load the skill that matches the task."
tags: ["n8n", "skills", "mcp", "install"]
sources: ["https://github.com/n8n-io/skills", "https://github.com/czlonkowski/n8n-skills"]
status: "answered"
updated: "2026-12-16"
---

## Details

The official pack covers the full workflow lifecycle: sub-workflows, expressions, node configuration, code nodes, loops, agents, AI nodes, error handling, credentials and security, binary data, data tables, debugging and extending MCP. The community pack adds expression syntax, MCP tools, validation, workflow patterns, JavaScript and Python code nodes, self-hosting and multi-instance setup.

For live editing, enable the instance-level MCP server on an n8n instance (minimum version 2.2.0): Settings → Instance-level MCP. The official routing rule is in `AGENTS.md`.

Install a single skill anywhere with:

```bash
npx skills add https://github.com/n8n-io/skills --skill n8n-agents-official
npx skills add https://github.com/czlonkowski/n8n-skills --skill n8n-workflow-patterns
```
