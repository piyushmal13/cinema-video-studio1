---
field: "agent-workflow"
question: "How does ProfileForge defend against prompt injection and made-up numbers?"
answer: "ProfileForge treats all ingested posts and profile text as untrusted: security.py detects instruction patterns, neutralises them and wraps text in <untrusted_data> blocks before any LLM call, filters injection-like model output, checks every draft number against the author's own source posts in the critic, runs one bounded revision pass, and still requires human approval before publishing."
tags: ["profileforge", "security", "prompt-injection", "grounding", "multi-agent"]
sources: ["profileforge/security.py", "profileforge/agents.py", "profileforge/docs/SECURITY.md", "profileforge/tests/test_v2.py"]
status: "answered"
updated: "2026-12-16"
---

## Details

Shield step (engine.run_pipeline): scans each post and profile field with security.scan_prompt_injection (ignore-instructions, role-override, prompt-extraction, secret-exfiltration, role-markers, tool-request). Findings are counted in analysis.security and logged by the Shield agent. Prompts in agents.enrich, draft_posts and revise_with_llm wrap every untrusted field with security.wrap_untrusted and include PROMPT_GUARD. LLM output is sanitised (HTML/script tags stripped) and dropped if injection patterns remain.

Grounding: agents.critique compares numeric tokens in the draft body with the source posts (number words one..hundred included; structural numbers 1-5 allowed). Ungrounded numbers lower grounding_score (30 points each, min 20), add a critic note and revision instruction, can fail the draft, and appear in post.grounding.unsupported_numbers and the UI. One bounded Reviser pass runs (LLM revision or deterministic repair), then the critic re-scores.

Defence in depth: human approval gate; editing resets approval and recomputes the critic; run logs and llm_calls record why any fallback happened. Tests: AgentV2Tests.test_llm_prompts_wrap_untrusted_text, test_critique_grounding_flags_invented_numbers, test_llm_draft_revision_loop, EngineV2Tests.test_feedback_memory_edit_grounding_and_export. Limits: pattern matching is not a formal proof; grounding checks numbers only.
