---
field: "software-engineering"
question: "What is the fastest reliable way to fix a failing test or bug?"
answer: "Reproduce the failure, read the real error, find the root cause, write the smallest fix, then re-run only the affected check. Do not guess, and do not weaken assertions to make a test pass."
tags: ["debugging", "testing", "quality"]
sources: ["skills/superpowers/systematic-debugging/SKILL.md", "skills/mattpocock/diagnosing-bugs/SKILL.md", "skills/superpowers/test-driven-development/SKILL.md"]
status: "answered"
updated: "2026-12-16"
---

## Details

Load `systematic-debugging` or `diagnosing-bugs` before editing. Read the whole error, not only the last line. Check the failing input, the expected value and the actual value. Form one hypothesis, test it, then fix the cause. After the fix, run the focused test again. If the failure is environmental, say so and show the evidence.
