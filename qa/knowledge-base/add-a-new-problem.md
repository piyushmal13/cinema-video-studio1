---
field: "knowledge-base"
question: "How do I add a new problem and its answer to this knowledge base?"
answer: "Run python3 qa/qa.py add with a field, question, answer and optional tags and sources. The command writes a Markdown file under qa/<field>/ and rebuilds qa/data.js. Open qa/index.html or run python3 qa/qa.py serve to browse it."
tags: ["qa", "knowledge-base", "how-to"]
sources: ["qa/README.md", "qa/qa.py"]
status: "answered"
updated: "2026-12-16"
---

## Details

```bash
python3 qa/qa.py add \
  --field free-stack \
  --question "Which free database fits a small project?" \
  --answer "SQLite for one file and one writer; DuckDB for analytics; Chroma for embeddings." \
  --tags database,free,sqlite \
  --source https://sqlite.org/ \
  --details "Switch to a server database only when you need concurrent writers or a network."

python3 qa/qa.py build     # validate and rebuild the viewer data
python3 qa/qa.py find "database"
python3 qa/qa.py serve --port 8000
```

Fields are defined in `qa/fields.json`. To add a new field, add an entry there first, then create files under `qa/<field>/`.
