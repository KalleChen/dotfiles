"""Run with python3 .chezmoitemplates/rex-tab/test_name_tab.py."""
import io
import json
import os
from pathlib import Path
import runpy
from unittest.mock import patch

folder = Path(__file__).resolve().parent
path = folder.parents[1] / "dot_config/rex/executable_name-tab"
main = runpy.run_path(str(path))["main"]
conversation = "00000000-0000-4000-8000-000000000001"
event = {"hook_event_name": "UserPromptSubmit", "session_id": conversation}
window = {"window_id": "window:12345678", "label": "Window 12345678", "layers": [
    {"kind": "overlay", "layout": {"block_id": "other"}},
    {"kind": "tiled", "layout": {"split": {
        "before": {"block_id": "left"}, "after": {"block_id": "right"}}}}]}
owners = {"left"}
command = ["/opt/homebrew/bin/codex", "resume", conversation]


def fake_rex(*args):
    if args[0] == "ls":
        return {"sessions": [{"session_id": "s"}]}
    if args[:2] == ("session", "inspect"):
        return {"windows": [window]}
    if args[:2] == ("block", "ls"):
        return {"blocks": [{"creator_name": "com.superlogical.terminal",
                            "window_id": window["window_id"], "block_id": b}
                           for b in ("left", "right")]}
    if args[:2] == ("block", "call"):
        assert args[2:5] == ("-s", "s", "-b")
        return {"records": [{"chosen": args[5] in owners, "command": command}]}
    assert args == ("window", "inspect", "-s", "s", window["window_id"], "--json")
    return window


def prompt(payload):
    with patch("sys.stdin", io.StringIO(json.dumps(payload))), patch("sys.stdout", io.StringIO()) as out:
        main(["hook"])
        return out.getvalue()


with patch.dict(main.__globals__, rex=fake_rex), patch("subprocess.run") as rename, \
        patch.dict(os.environ, CODEX_THREAD_ID=conversation, REX_BLOCK="other"):
    title = [conversation, "Check refund flow"]
    assert conversation in json.loads(prompt(event))["hookSpecificOutput"]["additionalContext"]
    assert not prompt(dict(event, agent_id="helper"))
    assert not prompt(dict(event, session_id="invalid"))
    for owners in (set(), {"right"}, {"left", "right"}):
        main(title)
    owners = {"left"}
    window["label"] = "My title"
    assert not prompt(event)
    main(title)
    for invalid in ("PR 123", "Fix TKT-42", "Fix\norders", "Fix; exit"):
        try:
            main([conversation, invalid])
        except SystemExit:
            continue
        raise AssertionError(invalid)
    rename.assert_not_called()
    window["label"] = "scratch-A0B12345"
    for command in (command, ["claude", "--resume", conversation, "--model", "opus"]):
        assert prompt(event)
        main(title)
        assert rename.call_args.args[0][-4:] == ["-s", "s", window["window_id"], title[1]]
    assert rename.call_count == 2

print("Rex naming checks passed")
