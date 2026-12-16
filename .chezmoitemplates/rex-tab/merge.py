#!/usr/bin/python3 -I
"""Add just the Rex prompt hook, preserving local settings and hook order."""
import json
import sys

original = sys.stdin.read()
config = json.loads(original) if original.strip() else {}
groups = config.setdefault("hooks", {}).setdefault("UserPromptSubmit", [])
command = '"$HOME/.config/rex/name-tab" hook'
if any(h.get("command") == command for group in groups for h in group["hooks"]):
    sys.stdout.write(original)
else:
    groups.append({"hooks": [{"type": "command", "command": command, "timeout": 5}]})
    print(json.dumps(config, ensure_ascii=False, indent=2))
