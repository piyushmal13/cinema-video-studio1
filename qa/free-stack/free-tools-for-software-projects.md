---
field: "free-stack"
question: "Which free tools and models can complete a real software project end to end?"
answer: "Use open-source coding agents and free-tier model APIs, local models through Ollama or llama.cpp, n8n Community for automation, free MCP servers, SQLite/DuckDB/Chroma for data, and GitHub Actions or Cloudflare free tiers for CI and hosting. Check licences and quotas first; free tiers are not unlimited."
tags: ["free", "open-source", "stack", "tools"]
sources: ["stack/FREE_STACK.md", "stack/mcp.example.json"]
status: "answered"
updated: "2026-12-16"
---

## Details

The full layer-by-layer list is in `stack/FREE_STACK.md`. Quick rules:

- Prefer local open-source tools when your machine can run them: Ollama, llama.cpp, FFmpeg, SQLite, Playwright, n8n Community, Dagu, Chroma.
- Use free hosted tiers only within their limits: Gemini, Groq, Cerebras, Mistral, OpenRouter free models, GitHub Models, Pollinations, Cloudflare Workers, GitHub Actions, Hugging Face Spaces, Colab and Kaggle.
- Never commit keys. Put them in environment variables or repository secrets.
- Measure real cost and usage. "Free" means zero cash within the quota terms, not unlimited compute.
