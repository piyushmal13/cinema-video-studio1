window.QA_DATA = {
  "generated": "2026-12-16T11:58:44Z",
  "fields": [
    {
      "id": "n8n",
      "name": "n8n Automation",
      "description": "Workflows, nodes, expressions, AI agents, self-hosting and MCP."
    },
    {
      "id": "agent-workflow",
      "name": "Agent Workflow",
      "description": "Planning, delegation, verification and skills routing for AI agents."
    },
    {
      "id": "software-engineering",
      "name": "Software Engineering",
      "description": "Design, build, debug, review and ship reliable software."
    },
    {
      "id": "free-stack",
      "name": "Free Stack and Tools",
      "description": "Free and open-source tools, models, hosting and limits."
    },
    {
      "id": "ai-media",
      "name": "AI Media and Video",
      "description": "Free video generation, editing, voice and rendering."
    },
    {
      "id": "knowledge-base",
      "name": "Knowledge Base",
      "description": "How this question-and-answer base works."
    }
  ],
  "entries": [
    {
      "field": "agent-workflow",
      "question": "How does ProfileForge defend against prompt injection and made-up numbers?",
      "answer": "ProfileForge treats all ingested posts and profile text as untrusted: security.py detects instruction patterns, neutralises them and wraps text in <untrusted_data> blocks before any LLM call, filters injection-like model output, checks every draft number against the author's own source posts in the critic, runs one bounded revision pass, and still requires human approval before publishing.",
      "tags": [
        "profileforge",
        "security",
        "prompt-injection",
        "grounding",
        "multi-agent"
      ],
      "sources": [
        "profileforge/security.py",
        "profileforge/agents.py",
        "profileforge/docs/SECURITY.md",
        "profileforge/tests/test_v2.py"
      ],
      "status": "answered",
      "updated": "2026-12-16",
      "slug": "how-does-profileforge-defend-against-prompt-injection-and-made-up-numbers",
      "file": "agent-workflow/how-does-profileforge-defend-against-prompt-injection-and-made-up-numbers.md",
      "details": "## Details\n\nShield step (engine.run_pipeline): scans each post and profile field with security.scan_prompt_injection (ignore-instructions, role-override, prompt-extraction, secret-exfiltration, role-markers, tool-request). Findings are counted in analysis.security and logged by the Shield agent. Prompts in agents.enrich, draft_posts and revise_with_llm wrap every untrusted field with security.wrap_untrusted and include PROMPT_GUARD. LLM output is sanitised (HTML/script tags stripped) and dropped if injection patterns remain.\n\nGrounding: agents.critique compares numeric tokens in the draft body with the source posts (number words one..hundred included; structural numbers 1-5 allowed). Ungrounded numbers lower grounding_score (30 points each, min 20), add a critic note and revision instruction, can fail the draft, and appear in post.grounding.unsupported_numbers and the UI. One bounded Reviser pass runs (LLM revision or deterministic repair), then the critic re-scores.\n\nDefence in depth: human approval gate; editing resets approval and recomputes the critic; run logs and llm_calls record why any fallback happened. Tests: AgentV2Tests.test_llm_prompts_wrap_untrusted_text, test_critique_grounding_flags_invented_numbers, test_llm_draft_revision_loop, EngineV2Tests.test_feedback_memory_edit_grounding_and_export. Limits: pattern matching is not a formal proof; grounding checks numbers only."
    },
    {
      "field": "agent-workflow",
      "question": "How should an AI agent start a large, complex engineering task?",
      "answer": "Clarify requirements, brainstorm options, write a small plan, then execute in short verified steps. Load the matching skills early, and verify with a real check before you report success.",
      "tags": [
        "agent",
        "planning",
        "superpowers",
        "workflow"
      ],
      "sources": [
        "skills/superpowers/brainstorming/SKILL.md",
        "skills/superpowers/writing-plans/SKILL.md",
        "skills/superpowers/verification-before-completion/SKILL.md",
        "skills/mattpocock/grill-me/SKILL.md"
      ],
      "status": "answered",
      "updated": "2026-12-16",
      "slug": "plan-big-task",
      "file": "agent-workflow/plan-big-task.md",
      "details": "## Details\n\n1. Search `qa/` and the codebase first. Do not solve a problem twice.\n2. If the request is vague, ask one focused question or state a clear assumption and continue.\n3. Brainstorm the shape of the solution. Use `grill-me` or `grill-with-docs` when the requirements need pressure testing.\n4. Write the plan to a file. Split work into small steps, each with its own check.\n5. Execute the steps. Run the smallest check that covers each change.\n6. Report what you actually saw. Say what you did not check."
    },
    {
      "field": "agent-workflow",
      "question": "What is ProfileForge and how does it turn a LinkedIn profile into approved posts?",
      "answer": "ProfileForge (profileforge/) imports your own LinkedIn posts, reverse-engineers your voice with local signals and optional free-LLM enrichment, runs a multi-agent drafting pipeline, renders an SVG/PNG visual per post, and queues drafts for human approval before publishing manually or through the official LinkedIn API.",
      "tags": [
        "profileforge",
        "linkedin",
        "multi-agent",
        "n8n"
      ],
      "sources": [
        "profileforge/README.md",
        "profileforge/workflows/profileforge-run.json"
      ],
      "status": "answered",
      "updated": "2026-12-16",
      "slug": "what-is-profileforge-and-how-does-it-turn-a-linkedin-profile",
      "file": "agent-workflow/what-is-profileforge-and-how-does-it-turn-a-linkedin-profile.md",
      "details": "## Details\n\nRun: python3 -m profileforge.server --host 127.0.0.1 --port 8765. Open the UI, click Load demo profile, then Analyze & generate drafts. Drafts stay pending_approval; Approve -> Publish to LinkedIn gives a manual export when LINKEDIN_ACCESS_TOKEN / LINKEDIN_AUTHOR_URN are unset. Editing resets approval. Tests: python3 -m unittest discover -s profileforge/tests -v. No LinkedIn scraping is implemented by design; use a data export (Shares.csv), pasted posts or JSON."
    },
    {
      "field": "ai-media",
      "question": "What is actually free for AI video generation?",
      "answer": "Truly free generative video means running an open model yourself on your own or free-quota GPU hardware (for example Wan 2.2 or LTX-Video via ComfyUI). Hosted free video tiers have limits, watermarks, queues or trial credits. For default work without a GPU, use licensed or public-domain footage, Remotion/FFmpeg graphics and free TTS.",
      "tags": [
        "video",
        "free",
        "comfyui",
        "remotion"
      ],
      "sources": [
        "docs/FREE_HARDCORE_STACK.md",
        "docs/FREE_FIRST_PRODUCTION_MACHINE.md",
        "skills/remotion/remotion-best-practices/SKILL.md"
      ],
      "status": "answered",
      "updated": "2026-12-16",
      "slug": "free-video-generation",
      "file": "ai-media/free-video-generation.md",
      "details": "## Details\n\n- Local GPU route: ComfyUI with open models such as Wan 2.2 or LTX-Video. Check model weight licences separately from software licences.\n- Free GPU route: Google Colab and Kaggle free GPU sessions are opportunistic and can stop or queue. Do not assume a fixed quota.\n- No-GPU route: stock and public-domain footage (Pexels, Pixabay, Wikimedia Commons, Openverse, Internet Archive), Remotion motion graphics, FFmpeg mastering, Edge TTS, gTTS or Kokoro voice.\n- Check `docs/FREE_HARDCORE_STACK.md` and `python3 scripts/free_stack_doctor.py` in this repository for the current studio inventory."
    },
    {
      "field": "free-stack",
      "question": "Which free tools and models can complete a real software project end to end?",
      "answer": "Use open-source coding agents and free-tier model APIs, local models through Ollama or llama.cpp, n8n Community for automation, free MCP servers, SQLite/DuckDB/Chroma for data, and GitHub Actions or Cloudflare free tiers for CI and hosting. Check licences and quotas first; free tiers are not unlimited.",
      "tags": [
        "free",
        "open-source",
        "stack",
        "tools"
      ],
      "sources": [
        "stack/FREE_STACK.md",
        "stack/mcp.example.json"
      ],
      "status": "answered",
      "updated": "2026-12-16",
      "slug": "free-tools-for-software-projects",
      "file": "free-stack/free-tools-for-software-projects.md",
      "details": "## Details\n\nThe full layer-by-layer list is in `stack/FREE_STACK.md`. Quick rules:\n\n- Prefer local open-source tools when your machine can run them: Ollama, llama.cpp, FFmpeg, SQLite, Playwright, n8n Community, Dagu, Chroma.\n- Use free hosted tiers only within their limits: Gemini, Groq, Cerebras, Mistral, OpenRouter free models, GitHub Models, Pollinations, Cloudflare Workers, GitHub Actions, Hugging Face Spaces, Colab and Kaggle.\n- Never commit keys. Put them in environment variables or repository secrets.\n- Measure real cost and usage. \"Free\" means zero cash within the quota terms, not unlimited compute."
    },
    {
      "field": "knowledge-base",
      "question": "How do I add a new problem and its answer to this knowledge base?",
      "answer": "Run python3 qa/qa.py add with a field, question, answer and optional tags and sources. The command writes a Markdown file under qa/<field>/ and rebuilds qa/data.js. Open qa/index.html or run python3 qa/qa.py serve to browse it.",
      "tags": [
        "qa",
        "knowledge-base",
        "how-to"
      ],
      "sources": [
        "qa/README.md",
        "qa/qa.py"
      ],
      "status": "answered",
      "updated": "2026-12-16",
      "slug": "add-a-new-problem",
      "file": "knowledge-base/add-a-new-problem.md",
      "details": "## Details\n\n```bash\npython3 qa/qa.py add \\\n  --field free-stack \\\n  --question \"Which free database fits a small project?\" \\\n  --answer \"SQLite for one file and one writer; DuckDB for analytics; Chroma for embeddings.\" \\\n  --tags database,free,sqlite \\\n  --source https://sqlite.org/ \\\n  --details \"Switch to a server database only when you need concurrent writers or a network.\"\n\npython3 qa/qa.py build     # validate and rebuild the viewer data\npython3 qa/qa.py find \"database\"\npython3 qa/qa.py serve --port 8000\n```\n\nFields are defined in `qa/fields.json`. To add a new field, add an entry there first, then create files under `qa/<field>/`."
    },
    {
      "field": "n8n",
      "question": "Can I run n8n and its skills fully for free?",
      "answer": "Yes, for the skills layer: the official n8n skills are Apache-2.0 and the community n8n skills are MIT, so both are free to use here. For the runtime, self-host n8n Community edition on your own machine or server; you pay only for the hardware or hosting you choose.",
      "tags": [
        "n8n",
        "free",
        "self-hosting"
      ],
      "sources": [
        "https://docs.n8n.io/build/agentic-context-management/skills",
        "https://github.com/n8n-io/skills",
        "skills/n8n-community/n8n-self-hosting/SKILL.md"
      ],
      "status": "answered",
      "updated": "2026-12-16",
      "slug": "self-host-n8n-free",
      "file": "n8n/self-host-n8n-free.md",
      "details": "## Details\n\n- Skills: free and open source (Apache-2.0 for n8n-io/skills, MIT for czlonkowski/n8n-skills).\n- n8n runtime: Community edition is free to self-host. n8n Cloud has paid plans.\n- n8n Cloud free trials and other hosted free tiers have quotas and can change.\n- Read `skills/n8n-community/n8n-self-hosting/SKILL.md` before deploying for backup, update and secret-hygiene rules.\n- Free hosting does not mean unlimited resources. Measure CPU, memory and storage for your own instance."
    },
    {
      "field": "n8n",
      "question": "How do I build an n8n workflow that does not break in production?",
      "answer": "Follow the six-stage lifecycle: plan, build, validate, test, publish, handoff. Run validate_workflow, inspect get_workflow_details connections, test with pinned data, then publish. Put secrets only in n8n credentials. Prefer expressions and Edit Fields over Code nodes.",
      "tags": [
        "n8n",
        "validation",
        "testing",
        "workflow"
      ],
      "sources": [
        "skills/n8n-official/n8n-workflow-lifecycle-official/SKILL.md",
        "skills/n8n-official/using-n8n-skills-official/SKILL.md",
        "skills/n8n-community/n8n-validation-expert/SKILL.md"
      ],
      "status": "answered",
      "updated": "2026-12-16",
      "slug": "validate-before-publish",
      "file": "n8n/validate-before-publish.md",
      "details": "## Details\n\n`validate_workflow` checks schema and shape only. It does not catch dropped connections, wrong branch order, missing error outputs or wrong parameter values. The real gate is:\n\n1. `validate_workflow` passes.\n2. `get_workflow_details` returns a `connections` object that matches the plan.\n3. `test_workflow` gives the expected output on pinned data.\n\nAsk the user before `test_workflow` when downstream nodes have real side effects (Slack, email, payments, database writes). Load `n8n-error-handling-official` for webhook and production workflows, and `n8n-credentials-and-security-official` for any auth or token work."
    },
    {
      "field": "n8n",
      "question": "Which n8n skills give the best results, and where are they installed?",
      "answer": "Use the official n8n skills (15 skills) together with the czlonkowski/n8n-skills community set (15 skills). Both are installed in skills/n8n-official/, skills/n8n-community/ and .claude/skills/. Start with using-n8n-skills-official, then load the skill that matches the task.",
      "tags": [
        "n8n",
        "skills",
        "mcp",
        "install"
      ],
      "sources": [
        "https://github.com/n8n-io/skills",
        "https://github.com/czlonkowski/n8n-skills"
      ],
      "status": "answered",
      "updated": "2026-12-16",
      "slug": "install-best-n8n-skills",
      "file": "n8n/install-best-n8n-skills.md",
      "details": "## Details\n\nThe official pack covers the full workflow lifecycle: sub-workflows, expressions, node configuration, code nodes, loops, agents, AI nodes, error handling, credentials and security, binary data, data tables, debugging and extending MCP. The community pack adds expression syntax, MCP tools, validation, workflow patterns, JavaScript and Python code nodes, self-hosting and multi-instance setup.\n\nFor live editing, enable the instance-level MCP server on an n8n instance (minimum version 2.2.0): Settings → Instance-level MCP. The official routing rule is in `AGENTS.md`.\n\nInstall a single skill anywhere with:\n\n```bash\nnpx skills add https://github.com/n8n-io/skills --skill n8n-agents-official\nnpx skills add https://github.com/czlonkowski/n8n-skills --skill n8n-workflow-patterns\n```"
    },
    {
      "field": "software-engineering",
      "question": "What is the fastest reliable way to fix a failing test or bug?",
      "answer": "Reproduce the failure, read the real error, find the root cause, write the smallest fix, then re-run only the affected check. Do not guess, and do not weaken assertions to make a test pass.",
      "tags": [
        "debugging",
        "testing",
        "quality"
      ],
      "sources": [
        "skills/superpowers/systematic-debugging/SKILL.md",
        "skills/mattpocock/diagnosing-bugs/SKILL.md",
        "skills/superpowers/test-driven-development/SKILL.md"
      ],
      "status": "answered",
      "updated": "2026-12-16",
      "slug": "systematic-debugging",
      "file": "software-engineering/systematic-debugging.md",
      "details": "## Details\n\nLoad `systematic-debugging` or `diagnosing-bugs` before editing. Read the whole error, not only the last line. Check the failing input, the expected value and the actual value. Form one hypothesis, test it, then fix the cause. After the fix, run the focused test again. If the failure is environmental, say so and show the evidence."
    }
  ]
};
