#!/usr/bin/env python3
"""Trigger test for the python-stack-lookup description.

Sends each query in trigger-queries.json to `claude -p` several times and
checks whether the first tool call loads this skill. Scoring matches
skill-creator's scripts/run_eval.py, with one fix: run_eval.py writes every
concurrent run's temporary command into one shared project, so with more than
one worker each run also sees its siblings' copies, often loads one of those,
and is scored "not triggered". Here every concurrent run gets its own project
directory, so it sees only its own copy.

Usage (needs the claude CLI; each run is a real, billed request):
    python3 run_trigger_eval.py [--split tune|holdout] [--runs 3] [--workers 8]
                                [--model MODEL] [--description TEXT] [--out FILE]

--out writes run_eval.py's JSON shape, so skill-creator's report tools read it.
Exit status is 0 only when every query passes.
"""

from __future__ import annotations

import argparse
import json
import os
import queue
import select
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_NAME = "python-stack-lookup"


def read_description(skill_md: Path) -> str:
    lines = skill_md.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        sys.exit(f"{skill_md}: no frontmatter")
    for line in lines[1 : lines.index("---", 1)]:
        if line.startswith("description:"):
            return line.split(":", 1)[1].strip().strip("\"'")
    sys.exit(f"{skill_md}: no description in frontmatter")


def run_query(query: str, description: str, pool: queue.Queue, model: str | None, timeout: int) -> dict:
    project = pool.get()
    name = f"{SKILL_NAME}-skill-{uuid.uuid4().hex[:8]}"
    command = project / ".claude" / "commands" / f"{name}.md"
    indented = "\n  ".join(description.split("\n"))
    command.write_text(f"---\ndescription: |\n  {indented}\n---\n\n# {SKILL_NAME}\n\nThis skill handles: {description}\n", encoding="utf-8")
    cmd = ["claude", "-p", query, "--output-format", "stream-json", "--verbose", "--include-partial-messages"]
    if model:
        cmd += ["--model", model]
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    start = time.time()
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=project, env=env)
    stdout = proc.stdout
    assert stdout is not None  # stdout=PIPE
    buf, pending, acc, verdict, first_tool = "", None, "", None, None
    try:
        while verdict is None and time.time() - start < timeout:
            exited = proc.poll() is not None
            if exited:
                buf += stdout.read().decode("utf-8", "replace")
            elif select.select([stdout], [], [], 1.0)[0]:
                buf += os.read(stdout.fileno(), 65536).decode("utf-8", "replace")
            while "\n" in buf and verdict is None:
                line, buf = buf.split("\n", 1)
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if event.get("type") == "result":
                    verdict = False
                if event.get("type") != "stream_event":
                    continue
                se = event.get("event", {})
                kind = se.get("type")
                block = se.get("content_block", {})
                if kind == "content_block_start" and block.get("type") == "tool_use":
                    first_tool = first_tool or block.get("name")
                    if first_tool in ("Skill", "Read"):
                        pending, acc = first_tool, ""
                    else:
                        verdict = False
                elif kind == "content_block_delta" and pending:
                    acc += se.get("delta", {}).get("partial_json", "")
                elif kind in ("content_block_stop", "message_stop") and (pending or kind == "message_stop"):
                    verdict = bool(pending) and name in acc
            if exited and verdict is None:
                verdict = False
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        command.unlink(missing_ok=True)
        pool.put(project)
    return {
        "triggered": bool(verdict),
        "timed_out": verdict is None,
        "first_tool": first_tool,
        "other_skill": acc[:80] if pending and name not in acc else None,
        "seconds": round(time.time() - start, 1),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "Trigger test").splitlines()[0])
    ap.add_argument("--queries", type=Path, default=HERE / "trigger-queries.json")
    ap.add_argument("--skill-md", type=Path, default=HERE.parent / "SKILL.md")
    ap.add_argument("--description", help="test this text instead of the SKILL.md description")
    ap.add_argument("--split", choices=["tune", "holdout"], help="only queries from this split")
    ap.add_argument("--runs", type=int, default=3, help="runs per query (default 3)")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--timeout", type=int, default=120, help="seconds per run")
    ap.add_argument("--threshold", type=float, default=0.5, help="trigger rate that counts as triggered")
    ap.add_argument("--model", help="model for claude -p (default: the CLI's default)")
    ap.add_argument("--out", type=Path, help="write results as JSON")
    args = ap.parse_args()

    description = args.description or read_description(args.skill_md)
    items = [q for q in json.loads(args.queries.read_text(encoding="utf-8")) if not args.split or q.get("split") == args.split]
    root = Path(tempfile.mkdtemp(prefix="trigger-eval-"))
    pool: queue.Queue = queue.Queue()
    for i in range(args.workers):
        project = root / f"w{i}"
        (project / ".claude" / "commands").mkdir(parents=True)
        pool.put(project)

    jobs = [item for item in items for _ in range(args.runs)]
    try:
        with ThreadPoolExecutor(args.workers) as ex:
            outcomes = list(ex.map(lambda item: run_query(item["query"], description, pool, args.model, args.timeout), jobs))
    finally:
        shutil.rmtree(root, ignore_errors=True)

    grouped: dict[str, tuple[dict, list[dict]]] = {}
    for item, outcome in zip(jobs, outcomes):
        grouped.setdefault(item["query"], (item, []))[1].append(outcome)
    results = []
    n_pass = timeouts = 0
    for query, (item, runs) in grouped.items():
        triggers = sum(1 for r in runs if r["triggered"])
        rate = triggers / len(runs)
        passed = rate >= args.threshold if item["should_trigger"] else rate < args.threshold
        n_pass += passed
        timeouts += sum(1 for r in runs if r["timed_out"])
        results.append(
            {
                "query": query,
                "should_trigger": item["should_trigger"],
                "split": item.get("split"),
                "trigger_rate": rate,
                "triggers": triggers,
                "runs": len(runs),
                "pass": passed,
                "first_tools": [r["first_tool"] for r in runs],
                "timeouts": sum(1 for r in runs if r["timed_out"]),
                "other_skills": [r["other_skill"] for r in runs if r["other_skill"]],
            }
        )
        mark = "PASS" if passed else "FAIL"
        print(f"[{mark}] {triggers}/{len(runs)} want={item['should_trigger']!s:5} first={[r['first_tool'] for r in runs]} {query[:60]}")
    print(f"Results: {n_pass}/{len(results)} passed ({timeouts} timed-out runs)")
    if args.out:
        summary = {"total": len(results), "passed": n_pass, "failed": len(results) - n_pass}
        payload = {"skill_name": SKILL_NAME, "description": description, "results": results, "summary": summary}
        args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if n_pass == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
