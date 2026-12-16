#!/usr/bin/python3 -I
"""Add the Rex naming hooks, preserving local settings and hook order."""
import json
import sys

original = sys.stdin.read()
config = json.loads(original) if original.strip() else {}
command = '"$HOME/.config/rex/name-tab" hook'
changed = False
for event, options in (("UserPromptSubmit", {"timeout": 5}), ("Stop", {"async": True, "timeout": 10})):
    groups = config.setdefault("hooks", {}).setdefault(event, [])
    if not any(h.get("command") == command for group in groups for h in group["hooks"]):
        groups.append({"hooks": [{"type": "command", "command": command, **options}]})
        changed = True
if changed:
    print(json.dumps(config, ensure_ascii=False, indent=2))
else:
    sys.stdout.write(original)
