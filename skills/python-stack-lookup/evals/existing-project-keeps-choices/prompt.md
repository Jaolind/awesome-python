---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

mit lille værktøj (ghtool) fejler en gang imellem fordi GitHub-API'et svarer 502 eller 503. kan du tilføje automatiske genforsøg med backoff?
Input files: pyproject.toml, src/ghtool/__init__.py, src/ghtool/client.py
