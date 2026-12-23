from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import tempfile
import runpy

# The exercise below uses only disposable worktrees and a fake GitHub client.
code = runpy.run_path(str(Path(__file__).resolve().parents[2] / "dot_local/bin/executable_rex-worktree-cleanup"))
inspect_tree = code["inspect_tree"]


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp).resolve()
    os.environ.update(GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
                      PATH=str(base) + ":" + os.environ["PATH"])
    fake = base / "gh"
    fake.write_text('#!/bin/sh\nprintf "%s" "$FAKE_GH"\n')
    fake.chmod(0o700)
    repo = base / "repo"
    repo.mkdir()
    tree = base / "scratch-TEST"

    def run(*args, cwd=tree):
        return subprocess.check_output(["git", *args], cwd=cwd, text=True).strip()

    run("init", "-q", "-b", "main", cwd=repo)
    (repo / ".gitignore").write_text("ignored/\n")
    run("add", ".gitignore", cwd=repo)
    run("-c", "user.name=test", "-c", "user.email=test@example.org", "commit", "-qm", "base", cwd=repo)
    run("remote", "add", "origin", "git@github.com:example/demo.git", cwd=repo)
    run("worktree", "add", "-q", "-b", "issue/test", str(tree), cwd=repo)
    head = run("rev-parse", "HEAD")
    now = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(days=8)
    merged = dict(headRefName="issue/test", headRefOid=head, isCrossRepository=False, state="MERGED",
                  mergedAt=(now - timedelta(hours=72)).strftime("%Y-%m-%dT%H:%M:%SZ"))

    def check(status, prs=[merged], when=now, path=tree):
        os.environ["FAKE_GH"] = json.dumps(prs)
        actual, why, tip = inspect_tree(path, when)
        assert (actual, tip) == (status, head), (status, actual, why)
        print(status, why)

    check("eligible")
    check("keep", path=repo)
    check("keep", when=now - timedelta(seconds=1))
    check("keep", [merged, merged])
    for key, value in (("state", "OPEN"), ("state", "CLOSED"), ("isCrossRepository", True),
                       ("headRefName", "other"), ("headRefOid", "1"*40)):
        check("keep", [dict(merged, **{key: value})])
    check("keep", [], now - timedelta(days=2))
    (tree / "ignored").mkdir()
    check("eligible")
    secret = tree / "ignored" / "secret"
    secret.touch()
    check("keep")
    check("remind", [])
    secret.unlink()
    scratch = tree / "new"
    scratch.touch()
    check("keep")
    run("add", "new")
    check("keep")
    run("restore", "--staged", "new")
    scratch.unlink()
    for flag in ("assume-unchanged", "skip-worktree"):
        run("update-index", "--" + flag, ".gitignore")
        check("keep")
        run("update-index", "--no-" + flag, ".gitignore")
    (tree / ".gitignore").write_text("changed")
    check("keep")
    run("restore", ".gitignore")
    run("worktree", "lock", str(tree), cwd=repo)
    check("keep")
    run("worktree", "unlock", str(tree), cwd=repo)
    run("config", "branch.issue/test.remote", "missing")
    run("config", "branch.issue/test.merge", "refs/heads/issue/test")
    check("keep")
    run("config", "branch.issue/test.remote", "origin")
    run("config", "branch.issue/test.merge", "refs/heads/other")
    check("keep")
    run("config", "branch.issue/test.merge", "refs/heads/issue/test")
    check("eligible")
    run("config", "core.sparseCheckout", "true")
    check("keep")
    run("config", "core.sparseCheckout", "false")
    run("switch", "-q", "--detach")
    check("keep")

    run("switch", "-q", "issue/test")
    # A new ignored file arriving during the activity probe must still protect the checkout.
    sandbox = base / ".worktrees"
    destination = sandbox / "demo" / tree.name
    destination.parent.mkdir(parents=True)
    run("worktree", "move", str(tree), str(destination), cwd=repo)
    check_tree = code["check"]
    check_tree.__globals__["ROOT"] = sandbox
    merged["mergedAt"] = "2020-01-01T00:00:00Z"
    os.environ["FAKE_GH"] = json.dumps([merged])
    def writer(path):
        (path / "ignored").mkdir(exist_ok=True)
        (path / "ignored" / "new").touch()
        return False
    check_tree.__globals__["in_use"] = writer
    assert check_tree(destination, True)[0] == "keep"
    (destination / "ignored" / "new").unlink()
    check_tree.__globals__["in_use"] = lambda path: False
    assert check_tree(destination, False)[0] == "would-remove"
    assert check_tree(destination, True)[0] == "removed"
    assert not destination.exists() and run("rev-parse", "issue/test", cwd=repo) == head
    print("PASS recheck, preview, removal and branch preservation")
