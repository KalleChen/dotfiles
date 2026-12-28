"""Run with python3 .chezmoitemplates/rex-tab/test_name_tab.py."""
import io
import json
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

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


def merge(original):
    with patch("sys.stdin", io.StringIO(original)), patch("sys.stdout", io.StringIO()) as out:
        runpy.run_path(str(folder / "merge.py"))
        return out.getvalue()


stop = dict(event, hook_event_name="Stop")
title = [conversation, "Check refund flow"]
lookup = Mock(side_effect=fake_rex)
with TemporaryDirectory() as temp, patch.dict(main.__globals__, rex=lookup, NAMES=Path(temp)), \
        patch("subprocess.check_output") as getconf, \
        patch("subprocess.run") as rename, patch("time.sleep") as sleep, \
        patch.dict(os.environ, CODEX_THREAD_ID=conversation, REX_BLOCK="other", clear=True):
    assert conversation in json.loads(prompt(event))["hookSpecificOutput"]["additionalContext"]
    assert not prompt(dict(event, agent_id="helper"))
    assert not prompt(dict(event, session_id="invalid"))
    owners = set()
    assert prompt(event)
    del os.environ["REX_BLOCK"]
    assert not prompt(event)
    os.environ["TERM_PROGRAM"] = "rex"
    assert prompt(event)
    lookup.reset_mock()
    main(title)
    lookup.assert_not_called()
    rename.assert_not_called()
    getconf.assert_not_called()
    pending = Path(temp) / conversation
    assert pending.stat().st_mode & 0o777 == 0o600
    assert pending.read_text() == title[1]
    assert not prompt(dict(stop, agent_id="helper"))
    assert pending.exists()
    sleep.side_effect = lambda _: owners.add("left")
    assert not prompt(stop)
    sleep.side_effect = None
    assert not pending.exists()
    assert rename.call_args.args[0][-4:] == ["-s", "s", window["window_id"], title[1]]
    rename.reset_mock()
    lookup.reset_mock()
    assert not prompt(stop)
    lookup.assert_not_called()
    for owners in (set(), {"right"}, {"left", "right"}):
        if owners:
            assert not prompt(event)
        main(title)
        assert not prompt(stop)
        assert not pending.exists()
    owners = {"left"}
    main(title)
    window["label"] = "My title"
    assert not prompt(event)
    assert not prompt(stop)
    window["label"] = "scratch-A0B12345"
    pending.write_text("Bad title 123")
    assert not prompt(stop)
    assert not pending.exists()
    with patch.dict(os.environ, CODEX_THREAD_ID="other"):
        main(title)
    for invalid in ("PR 123", "Fix TKT-42", "Fix\norders", "Fix; exit", "Single", "A " + "B"*63):
        try:
            main([conversation, invalid])
        except SystemExit:
            continue
        raise AssertionError(invalid)
    assert not pending.exists()
    rename.assert_not_called()
    for command in (command, ["claude", "--resume", conversation, "--model", "opus"]):
        assert prompt(event)
        main(title)
        assert not prompt(stop)
        assert rename.call_args.args[0][-4:] == ["-s", "s", window["window_id"], title[1]]
    assert rename.call_count == 2
    with patch("sys.stderr", io.StringIO()) as err:
        main.__globals__["report_failure"]("stage", PermissionError(13, "private details"))
    log = (Path(temp) / "errors.log").read_text()
    assert "stage PermissionError" in log and log == err.getvalue()
    assert "private details" not in log and title[1] not in log
    pending.symlink_to(Path(temp) / "errors.log")
    try:
        main(title)
    except OSError:
        pass
    else:
        raise AssertionError("staged through a symlink")
    assert (Path(temp) / "errors.log").read_text() == log

hook = '"$HOME/.config/rex/name-tab" hook'
existing = {"hooks": [{"type": "command", "command": "other"}]}
for source in ("", json.dumps({"language": "中文", "hooks": {"Stop": [existing],
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": hook, "timeout": 5}]}]}})):
    merged = merge(source)
    assert merge(merged) == merged
    config = json.loads(merged)
    groups = config["hooks"]
    assert groups["UserPromptSubmit"] == [{"hooks": [{"type": "command", "command": hook, "timeout": 5}]}]
    assert groups["Stop"][-1] == {"hooks": [{"type": "command", "command": hook, "async": True, "timeout": 10}]}
    if source:
        assert config["language"] == "中文" and groups["Stop"][:-1] == [existing]

print("Rex naming checks passed")
