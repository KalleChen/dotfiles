---
name: rex-worktree
description: Open, create, or return to a Git worktree in Rex using Worktrunk, including scratch tabs, ticket checkouts, and handoffs to Claude Code or Codex. Use for requests like "開一個 worktree", "切回這張 ticket 的分頁", or "open a scratch worktree in Rex". Skip ordinary coding and PR reviews unless the user asks for a workspace.
---

# Rex worktrees

Run on the host that owns the repository and Rex session. A MacBook viewing a Mac mini session usually needs the worktree on the mini. Use the installed Rex skill for remote commands and client selection.

## Find the checkout first

- Resolve the requested repo independently of the control tab's cwd. For beBit, read `~/Develop/bebit/AGENTS.md` for the repo map and alternate clones. Otherwise start with the current repo or the named checkout under `~/Develop`. Verify the remote, status, and relevant checkout instructions.
- Run `git -C "$repo" worktree list --porcelain` and `git -C "$repo" branch -a`. Match the exact branch, path, or ticket token, including its number boundary. If several plausible targets remain, ask which. Reuse an existing match unless the user requested a fresh scratch checkout. For "find" or "switch back", report a missing target without creating one.
- Check `rex ls --json`, then `rex block ls -s "$sid" --json` and `rex block call -s "$sid" -b "$bid" process` for candidate terminals. Verify the foreground or child cwd against the actual worktree root. Use the window ID from the block, never the title alone. Reuse a matching tab with `rex window focus -s "$sid" "$wid"`. For a different session, select it on the verified requesting client with `rex -C "$client" do session.select session_id="$sid" window_id="$wid"`. Do not guess the client from focus or a shared daemon's REX_BLOCK.

## Prepare only when needed

Set `repo` to the absolute checkout path. Use a matching worktree's path directly. For a known branch without a checkout, use `wt -C "$repo" switch "$branch" --no-cd --format=json`. Verify remote-only branches before switching. For a new branch use the same base policy as Ctrl-A n and Ctrl-A g:

```sh
result=$(cd "$repo" && "$HOME/.config/rex/worktree-picker.sh" create "$branch") || exit
tree=$(printf '%s' "$result" | jq -er '.path') || exit
git -C "$tree" status -sb
```

- Use the requested name. For scratch or a new task without a branch name, run `id=$(uuidgen) && branch="scratch-${id%%-*}"`. This creates a local branch. Worktrunk chooses the path under `~/.worktrees`. Read `.path` from the JSON result and verify it against Git, including for older worktrees elsewhere.
- The wrapper refreshes origin/develop for OmniSegment and OmniTag, uses the remote default for other beBit origins and the calling checkout for other repos. For an explicit base, verify that ref and use `wt -C "$repo" switch --create "$branch" --base "$base" --no-cd --format=json` instead.
- For PR review workspaces, resolve the PR URL, `headRefName` and `headRefOid` first. Reuse the worktree on that exact source branch or prepare a named checkout using the verified PR head as its base. Keep the branch attached after review. Do not detach HEAD or substitute a generated scratch branch. Preserve any conflicting checkout or divergent branch.
- In the review pane's worktree, check `git branch --show-current` and `git rev-parse HEAD` against the PR. Verify `gh pr view --json url,headRefName,headRefOid` resolves the requested PR without a selector, as required by Ctrl-A p. If it fails, report the mismatch and use the explicit PR URL for review.
- Check the resulting branch, commit and path. If a fetch, hook or launch fails, inspect what already exists before retrying. Preserve local changes and hook approval prompts.

## Open and hand off

Prefer the requested session, then the existing `bebit` session for beBit or the repo's session for other projects. For a manual picker, Ctrl-A g switches or creates and Ctrl-A n creates scratch. When opening a tab for the user, target the exact session ID. Use Claude for repos under `~/Develop/bebit` or a beBit-tech origin, Codex elsewhere. Honor explicit overrides and shell-only requests.

```sh
# Set agent to claude or codex. For an empty workspace use the user's shell.
if [ "$agent" = codex ] && [ -x "$HOME/.config/rex/codex" ]; then agent="$HOME/.config/rex/codex"; fi
opened=$(rex run -s "$sid" -c "$tree" --focus=false --json -- "$agent") || exit
wid=$(printf '%s' "$opened" | jq -er '.window_id') || exit
left=$(printf '%s' "$opened" | jq -er '.block_ids[0]') || exit
rex split -s "$sid" -b "$left" --split=right --ratio 35 --focus=false -c "$tree" --json
```

If a new session is needed, use `rex new "$label" -c "$tree" --json -- "$agent"` for its first tab, then read `.session_id`, `.initial_windows[0].window_id` and `.initial_windows[0].block_ids[0]` from the result. Avoid an extra empty tab. Focus the requested window unless the user wants background work. For a shell-only placeholder, stop before task handoff. Leave tab naming to the normal hook.

Verify both pane directories and the agent with `process`. Inspect a short `rex capture -s "$sid" -b "$left" --trim | tail -15` before sending anything. If the ticket or task is unclear, clarify before sending. For an authorized handoff, give the ready agent a concise task, checkout, scope and verification goal. Use `printf '%s' "$task" | rex send -s "$sid" -b "$left"` then `rex send-key -s "$sid" -b "$left" enter`. Never paste into a shell, trust prompt or busy agent. Verify receipt. Keep one writer per checkout. Report the repo, branch, path, Rex session and whether work actually started. Opening a tab alone grants no permission to implement, commit or push.
