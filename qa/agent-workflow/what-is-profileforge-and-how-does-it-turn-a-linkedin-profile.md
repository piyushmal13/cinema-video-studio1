---
field: "agent-workflow"
question: "What is ProfileForge and how does it turn a LinkedIn profile into approved posts?"
answer: "ProfileForge (profileforge/) imports your own LinkedIn posts, reverse-engineers your voice with local signals and optional free-LLM enrichment, runs a multi-agent drafting pipeline, renders an SVG/PNG visual per post, and queues drafts for human approval before publishing manually or through the official LinkedIn API."
tags: ["profileforge", "linkedin", "multi-agent", "n8n"]
sources: ["profileforge/README.md", "profileforge/workflows/profileforge-run.json"]
status: "answered"
updated: "2026-12-16"
---

## Details

Run: python3 -m profileforge.server --host 127.0.0.1 --port 8765. Open the UI, click Load demo profile, then Analyze & generate drafts. Drafts stay pending_approval; Approve -> Publish to LinkedIn gives a manual export when LINKEDIN_ACCESS_TOKEN / LINKEDIN_AUTHOR_URN are unset. Editing resets approval. Tests: python3 -m unittest discover -s profileforge/tests -v. No LinkedIn scraping is implemented by design; use a data export (Shares.csv), pasted posts or JSON.
