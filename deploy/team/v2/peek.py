#!/usr/bin/env python3
"""Show what a v2 team session did last, from its stream-json log.

    peek.py <card> [N]      last N actions (default 12) of ~/tacit/logs/team-v2/<card>.jsonl
"""
import json
import pathlib
import sys

card = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 12
log = pathlib.Path.home() / "tacit" / "logs" / "team-v2" / f"{card}.jsonl"
events = []
for line in log.read_text(errors="replace").splitlines():
    try:
        ev = json.loads(line)
    except json.JSONDecodeError:
        continue
    if ev.get("type") == "assistant":
        for block in ev.get("message", {}).get("content", []):
            if block.get("type") == "text" and block["text"].strip():
                events.append("say: " + block["text"].strip().replace("\n", " ")[:300])
            elif block.get("type") == "tool_use":
                inp = block.get("input", {})
                desc = (inp.get("description") or inp.get("command") or inp.get("file_path")
                        or inp.get("query") or inp.get("prompt", "")[:120] or "")
                events.append(f"tool {block.get('name')}: {str(desc)[:200]}")
    elif ev.get("type") == "result":
        events.append(f"RESULT ({ev.get('subtype')}): {str(ev.get('result', ''))[:400]}")
for e in events[-n:]:
    print(e)
