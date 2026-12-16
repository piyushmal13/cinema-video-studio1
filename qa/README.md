# Questions and answers by field

This folder is the starting point for solving real-world problems one by one. Each solved problem is one Markdown file under `qa/<field>/<slug>.md`:

```markdown
---
field: "n8n"
question: "How do I validate a workflow before publishing?"
answer: "Run validate_workflow, check get_workflow_details connections, then test with pinned data."
tags: ["n8n", "validation", "testing"]
sources: ["https://github.com/n8n-io/skills"]
status: "answered"
updated: "2026-12-16"
---

## Details

Optional notes, commands, links or caveats.
```

Fields live in `fields.json`. Each field has an id, a display name and a description.

## Commands

```bash
# Rebuild the viewer data and check every entry
python3 qa/qa.py build

# Search questions, answers and tags
python3 qa/qa.py find "expression"

# List fields with counts
python3 qa/qa.py fields

# Add a new problem (writes the file and rebuilds data.js)
python3 qa/qa.py add \
  --field n8n \
  --question "How do I handle a webhook error?" \
  --answer "Use an error branch and return 5xx for execution errors." \
  --tags n8n,error-handling \
  --source https://docs.n8n.io/ \
  --details "Optional longer explanation."

# Open the viewer locally
python3 qa/qa.py serve --port 8000
```

Open `qa/index.html` directly or use the local server. The viewer is fully offline: it loads `data.js`, has no CDN or tracker, and works on any static host.

## Rules

1. Search first, so the same problem is not answered twice.
2. One problem per file. Use a clear question and a short direct answer.
3. Put the answer first. Put commands, edge cases and caveats under `## Details`.
4. Add sources when an answer depends on an external fact.
5. Set `status` to `open` when only the question is known, then update it to `answered` when the answer is ready.
