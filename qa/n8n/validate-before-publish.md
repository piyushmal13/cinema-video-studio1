---
field: "n8n"
question: "How do I build an n8n workflow that does not break in production?"
answer: "Follow the six-stage lifecycle: plan, build, validate, test, publish, handoff. Run validate_workflow, inspect get_workflow_details connections, test with pinned data, then publish. Put secrets only in n8n credentials. Prefer expressions and Edit Fields over Code nodes."
tags: ["n8n", "validation", "testing", "workflow"]
sources: ["skills/n8n-official/n8n-workflow-lifecycle-official/SKILL.md", "skills/n8n-official/using-n8n-skills-official/SKILL.md", "skills/n8n-community/n8n-validation-expert/SKILL.md"]
status: "answered"
updated: "2026-12-16"
---

## Details

`validate_workflow` checks schema and shape only. It does not catch dropped connections, wrong branch order, missing error outputs or wrong parameter values. The real gate is:

1. `validate_workflow` passes.
2. `get_workflow_details` returns a `connections` object that matches the plan.
3. `test_workflow` gives the expected output on pinned data.

Ask the user before `test_workflow` when downstream nodes have real side effects (Slack, email, payments, database writes). Load `n8n-error-handling-official` for webhook and production workflows, and `n8n-credentials-and-security-official` for any auth or token work.
