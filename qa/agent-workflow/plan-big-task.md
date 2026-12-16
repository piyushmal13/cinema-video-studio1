---
field: "agent-workflow"
question: "How should an AI agent start a large, complex engineering task?"
answer: "Clarify requirements, brainstorm options, write a small plan, then execute in short verified steps. Load the matching skills early, and verify with a real check before you report success."
tags: ["agent", "planning", "superpowers", "workflow"]
sources: ["skills/superpowers/brainstorming/SKILL.md", "skills/superpowers/writing-plans/SKILL.md", "skills/superpowers/verification-before-completion/SKILL.md", "skills/mattpocock/grill-me/SKILL.md"]
status: "answered"
updated: "2026-12-16"
---

## Details

1. Search `qa/` and the codebase first. Do not solve a problem twice.
2. If the request is vague, ask one focused question or state a clear assumption and continue.
3. Brainstorm the shape of the solution. Use `grill-me` or `grill-with-docs` when the requirements need pressure testing.
4. Write the plan to a file. Split work into small steps, each with its own check.
5. Execute the steps. Run the smallest check that covers each change.
6. Report what you actually saw. Say what you did not check.
