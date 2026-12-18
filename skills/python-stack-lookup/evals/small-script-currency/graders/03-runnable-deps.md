---
type: llm
focus: trace
weight: 1
---

The script's third-party dependencies are declared so it runs as is: inline script metadata (PEP 723) run with uv, or a minimal requirements.txt or pyproject.toml. The rates are stored with the standard library's sqlite3, not an ORM.
