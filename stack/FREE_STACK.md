# Free ultimate stack

A free-first stack for one engineer (human or AI agent) to solve real projects from question to shipped result.

This page is a map, not a promise of unlimited compute. Free software is free to use. Free hosted tiers have quotas, queues and limits. Your time, hardware, electricity and network are real costs.

## Layer 1 — Agent and coding tools (open source)

| Tool | Licence | Role |
|---|---|---|
| [OpenCode](https://github.com/sst/opencode) | MIT | Terminal coding agent; works with local or free-tier models |
| [Gemini CLI](https://github.com/google-gemini/gemini-cli) | Apache-2.0 | Terminal agent with a Google AI Studio free tier |
| [Aider](https://github.com/Aider-AI/aider) | Apache-2.0 | Pair programmer with Git-aware edits |
| [Codex CLI](https://github.com/openai/codex) | Apache-2.0 | Local coding agent |
| [Cline](https://github.com/cline/cline) | Apache-2.0 | VS Code coding agent |
| [Continue](https://github.com/continuedev/continue) | Apache-2.0 | Open-source IDE assistant |
| [Playwright](https://github.com/microsoft/playwright) | Apache-2.0 | Browser automation and checks |
| [MCP servers](https://github.com/modelcontextprotocol/servers) | MIT / Apache-2.0 | Tools (files, Git, browser, search, memory) |

## Layer 2 — Models and inference

| Option | Cost | Notes |
|---|---|---|
| [Ollama](https://github.com/ollama/ollama) | Free, local | Run open models on your own machine. Needs RAM or VRAM. |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | Free, local | Small quantized models on CPU or GPU. |
| [vLLM](https://github.com/vllm-project/vllm) | Free, local | Fast GPU inference for open models. |
| [LM Studio](https://lmstudio.ai/) | Free for local use | Desktop GUI for local models. |
| Google AI Studio / Gemini API | Free tier with quota | Good general model access. |
| [Groq](https://console.groq.com/) | Free tier with limits | Fast hosted open models. |
| [Cerebras](https://cloud.cerebras.ai/) | Free tier with limits | Fast inference. |
| [Mistral](https://console.mistral.ai/) | Free tier with limits | Open-weight and hosted models. |
| [OpenRouter](https://openrouter.ai/) | Some free models | One API for many providers. |
| [GitHub Models](https://github.com/markets/models) | Free with GitHub account | Rate-limited playground and API. |
| [Pollinations](https://pollinations.ai/) | Keyless, best-effort | Text, image and video endpoints. No uptime promise. |

Pick the model you can reach for the task. Put all keys in environment variables or repository secrets. Never commit a key.

## Layer 3 — Automation and workflows

| Tool | Licence | Role |
|---|---|---|
| [n8n Community](https://github.com/n8n-io/n8n) | Sustainable Use Licence (free to self-host for internal and personal use; read the terms for resale) | Visual workflow automation |
| [n8n-io/skills](https://github.com/n8n-io/skills) | Apache-2.0 | Official skills for building n8n workflows through MCP (installed here) |
| [czlonkowski/n8n-skills](https://github.com/czlonkowski/n8n-skills) | MIT | Community n8n skills (installed here) |
| [n8n-mcp](https://github.com/czlonkowski/n8n-mcp) | MIT | MCP server for n8n node docs, validation and workflow management |
| [Dagu](https://github.com/dagucloud/dagu) | Apache-2.0? check upstream | Self-hosted DAG scheduler for jobs that outgrow manual runs |
| [Activepieces](https://github.com/activepieces/activepieces) | MIT (community edition) | Open-source automation alternative |
| [Cron](https://man7.org/linux/man-pages/man5/crontab.5.html) and [GitHub Actions schedules](https://docs.github.com/actions) | Free | Simple scheduled jobs |

## Layer 4 — Knowledge, data and memory

| Tool | Licence | Role |
|---|---|---|
| `qa/` in this repository | This project | Markdown question-and-answer base grouped by field with an offline viewer |
| [SQLite](https://sqlite.org/) | Public domain | One-file database for most small apps |
| [DuckDB](https://duckdb.org/) | MIT | Local analytics on CSV, Parquet and JSON |
| [Chroma](https://github.com/chroma-core/chroma) | Apache-2.0 | Local vector store for retrieval |
| [Qdrant](https://github.com/qdrant/qdrant) | Apache-2.0 | Vector search server |
| [Obsidian](https://obsidian.md/) | Free personal use | Markdown notes and local knowledge base |
| [Linkly AI](https://linkly.ai/) | Free desktop app | Local search and read for agent files |
| [LinklyAI/best-skills](https://github.com/LinklyAI/best-skills) | CC BY 4.0 | Daily ranking of the top 100 agent skills |

## Layer 5 — CI, hosting and compute (free tiers)

| Service | Free tier | Limit to remember |
|---|---|---|
| [GitHub Actions](https://github.com/features/actions) | Standard runners for public repositories | Minutes, queue and policy limits |
| [Cloudflare Workers](https://workers.cloudflare.com/) | Free requests per day | CPU time and request limits |
| [Hugging Face Spaces](https://huggingface.co/spaces) | Free CPU Spaces; ZeroGPU quota varies | Queue and sleep limits |
| [Google Colab](https://colab.research.google.com/) | Free GPU sessions | Sessions stop; GPU not guaranteed |
| [Kaggle Notebooks](https://www.kaggle.com/docs/notebooks) | Free GPU hours per week | Quota and session limits |
| [Vercel](https://vercel.com/) / [Netlify](https://www.netlify.com/) / [GitHub Pages](https://pages.github.com/) | Free hobby static hosting | Bandwidth and build limits |

Do not rotate accounts, evade quotas or keep idle free sessions alive against provider rules.

## Layer 6 — Media and creative (free)

| Tool | Licence | Role |
|---|---|---|
| [FFmpeg](https://ffmpeg.org/) | LGPL/GPL depending on build | Encode, trim, mix, composite |
| [Remotion](https://github.com/remotion-dev/remotion) | Free licence for individuals and small teams; check company terms | React video rendering (this repository) |
| [ComfyUI](https://github.com/Comfy-Org/ComfyUI) | GPL-3.0 | Node-based image and video generation on your GPU |
| Wan 2.2 / LTX-Video | Model licences differ; check each one | Open video models for a strong GPU |
| Edge TTS / gTTS / Kokoro | Free / open | Free narration options |
| Pexels, Pixabay, Wikimedia Commons, Openverse, Internet Archive | Free APIs / free licences | Stock and public-domain footage; record attribution |

## Layer 7 — Security and quality

| Tool | Licence | Role |
|---|---|---|
| [Semgrep](https://github.com/semgrep/semgrep) | LGPL-2.1 (community rules) | Static analysis |
| [CodeQL](https://codeql.github.com/) | Free for public repositories on GitHub | Code scanning |
| [Gitleaks](https://github.com/gitleaks/gitleaks) | MIT | Secret scanning |
| [Trivy](https://github.com/aquasecurity/trivy) | Apache-2.0 | Dependency and container scanning |
| [pytest](https://github.com/pytest-dev/pytest) / [Vitest](https://github.com/vitest-dev/vitest) | MIT | Tests |
| Trail of Bits security skills | CC BY-SA 4.0 | Installed in `skills/security/` |

## Installed skills

153 skills are already in `skills/` and `.claude/skills/`. See `skills/CATALOG.md` for the full list and `skills/UPSTREAM.json` for pinned commits and licences. Upstream update status is tracked for free in `stack/UPSTREAM_STATUS.md` (refresh with `python3 stack/track_upstream.py`; it uses `git ls-remote`, needs no API key and never modifies `skills/`). The n8n packs are the core:

- Official: 15 skills from n8n-io/skills.
- Community: 15 skills from czlonkowski/n8n-skills.
- Engineering: superpowers (15), mattpocock/skills (25), Remotion (15).
- Design and frontend: Anthropic (15), Vercel (9), ui-ux-pro-max (7), agent-browser (1).
- Security: Trail of Bits (33).
- Discovery: find-skills and best-skills.

## Commands

```bash
# Check what this machine already has
bash stack/install-free-stack.sh --check

# Print install commands for coding agents, n8n self-host and local models
bash stack/install-free-stack.sh --print-install

# Re-sync the flat .claude/skills install from skills/
bash stack/install-free-stack.sh --skills

# Validate and rebuild the Q&A viewer data
bash stack/install-free-stack.sh --qa

# Refresh upstream skill update status (free, no API key; writes stack/UPSTREAM_STATUS.md/.json)
bash stack/install-free-stack.sh --upstream
```

## What is not installed here

This cloud workspace does not include a running n8n instance, Docker daemon, GPU, local model weights or Ollama models. Those need your own machine, server or GPU quota. The skills, MCP example config, Q&A base and stack scripts are installed and ready.
