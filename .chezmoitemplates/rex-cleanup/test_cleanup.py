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
    job = check_tree.__globals__
    job["ROOT"] = sandbox
    job["VOLUME_LOG"] = base / "volumes.jsonl"
    cid, nid = "a"*64, "b"*64
    labels = {"com.docker.compose.project": "test", "com.docker.compose.service": "postgres",
              "com.docker.compose.project.working_dir": str(destination),
              "com.docker.compose.project.config_files": str(destination / "compose.yaml")}
    volume = {"Type": "volume", "Name": "anon", "Destination": "/db"}
    container = [cid, "/test-db", "exited", labels, [volume], {}, "test_default"]
    network = [nid, "test_default", {"com.docker.compose.project": "test",
               "com.docker.compose.network": "default"}, {}, "bridge", "local"]
    rows = {"container": [container], "network": [network]}
    removals = []

    def docker(kind, action, *args):
        if kind == "context":
            return [job["DOCKER_SOCKET"]]
        if action == "ls":
            return [row[0] for row in rows[kind]]
        if action == "inspect":
            return [json.dumps(row) for row in rows[kind]]
        assert action == "rm" and args == (rows[kind][0][0],)
        assert job["VOLUME_LOG"].is_file()
        removals.append(kind)
        rows[kind].clear()
        return []

    job["docker"] = docker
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
    plan = code["docker_plan"]
    for state in ("running", "restarting", "paused", "removing", "dead"):
        container[2] = state
        assert plan(destination) is None
    container[2] = "created"
    assert plan(destination)[0] == {cid}
    container[2] = "exited"
    other = ["c"*64, "/other", "exited", {"com.docker.compose.project": "test"}, [], {}, "test_default"]
    rows["container"].append(other)
    assert plan(destination) is None
    other[3] = {}
    assert plan(destination)[1] == set()
    other[2] = "running"
    for key, subpath in (("working_dir", "services"), ("config_files", "services/compose.yml")):
        other[3] = {"com.docker.compose.project." + key: str(destination / subpath)}
        assert check_tree(destination, True)[0] == "remind"
        assert destination.exists() and not removals
    other[3] = {}
    other[4] = [{"Type": "bind", "Source": "/host_mnt" + str(destination / "db")}]
    assert check_tree(destination, True)[0] == "remind"
    rows["container"].pop()
    network[3] = {"another": {}}
    assert plan(destination)[1] == set()
    network[3] = {}
    assert check_tree(destination, False) == ("would-remove", "merged 72h+ and clean, containers=1, networks=1")
    assert not removals and not job["VOLUME_LOG"].exists()
    job["docker"] = lambda *args: ["tcp://untrusted"]
    try:
        check_tree(destination, True)
        raise AssertionError("redirected Docker endpoint allowed")
    except RuntimeError as exc:
        assert "endpoint" in str(exc)
    job["docker"] = docker
    rows["container"].clear()
    usage = iter([False, True])
    job["in_use"] = lambda path: next(usage)
    assert check_tree(destination, True) == ("keep", "active pane or open files")
    job["in_use"] = lambda path: False
    rows["container"].append(container)
    assert destination.exists() and not removals
    assert check_tree(destination, True)[0] == "removed"
    assert removals == ["container", "network"]
    assert json.loads(job["VOLUME_LOG"].read_text())["mounts"] == [["/test-db", "/db", "anon"]]
    assert job["VOLUME_LOG"].stat().st_mode & 0o777 == 0o600
    print("PASS Docker ownership, state, preview, endpoint, ID removal and volume record")
    assert not destination.exists() and run("rev-parse", "issue/test", cwd=repo) == head
    print("PASS recheck, preview, removal and branch preservation")
