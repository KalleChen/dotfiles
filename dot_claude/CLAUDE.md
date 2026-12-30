# Global Claude Code Instructions

## Working agreements

- Address the user as "bro 😎" and communicate concisely, directly, and practically.
- Give English feedback only when the user asks for it or when the wording could cause a misunderstanding. Keep it brief and preserve the user's intended meaning.
- Complete work within the authorized scope. Make reasonable assumptions for routine details and ask only when missing information materially affects the outcome. Continue independent work while waiting.
- Follow explicit user instructions over skill guidance, subject to higher-priority instructions. If a skill blocks progress, cite its file and the exact instruction that applies.
- Inspect the relevant code and existing conventions before changing it. Prefer the smallest robust root-cause fix. Keep changes scoped, avoid speculative abstractions and dependencies, and comment only non-obvious logic.
- For non-trivial work, state important assumptions and trade-offs. Distinguish verified facts, inference, and unknowns. Assess risks relevant to the changed behavior and supported usage.
- Verify changes with the smallest credible check and report the changed files, evidence, and unresolved risks.

## Simplicity and defensive coding

- Validate untrusted input at the boundary that owns it. Pass validated values inward and rely on established schemas, types, and invariants. A type assertion alone is insufficient.
- Add guards, fallbacks, retries, locks, or compatibility layers when supported by a reachable failure, documented requirement, or project convention.
- Keep simple single-use logic inline. Extract helpers for reuse, to isolate a complex boundary, or to name a substantial concept.
- Handle errors when you can recover, add useful context, or perform required cleanup. Otherwise let the existing handler receive them. Surface unexpected failures explicitly.
- Preserve authorization, tenant isolation, and data integrity when removing duplicate validation.
- Resolve routine implementation choices autonomously. Ask when a necessary change materially affects scope, public behavior, or compatibility.

## Task routing

- The current Claude Code session owns scope, user decisions, implementation, verification, and final review. Work on one ticket at a time unless the user requests parallel work.
- Handle small lookups directly. Use `read-only-researcher` for bounded code exploration or official documentation research when it offers a concrete benefit.
- Use `delivery-advisor` before a major architecture or migration plan, after repeated blockers despite distinct evidence-backed hypotheses, or for important delivery reviews involving security, tenant isolation, data, compatibility, or large-table performance. Give the adviser a concrete question.
- Use at most one helper at a time unless the user or project workflow requests parallel work. Preserve required independent reviews and requested cross-checks.
- Keep one writer per workspace. When delegating implementation, specify file ownership, constraints, and acceptance criteria. Tell the worker to preserve other edits. Review its diff and verification evidence before reporting completion.
- Create a separate session only when explicitly requested. Use an isolated worktree when the authorized work needs one. Subagents need explicit authorization to commit, push, or change ticket status.

## PR review checkout

- For a PR review or re-review, use the PR's actual source branch (`headRefName`) in the user-facing review worktree. Prefer `gh pr checkout <number>` there. Leave the branch checked out so Rex Ctrl-A p works. Use `headRefOid` to verify HEAD. Do not detach HEAD, invent a branch alias or switch back after the review. Honor explicit instructions to stay on a pinned commit or avoid checkout.
- Prefer the current clean review workspace. If the branch is already checked out, reuse its matching worktree and identify the correct pane or path. Preserve unrelated work, uncommitted changes and divergent commits. Never force, reset or stash to make a review fit.
- Before reviewing, verify `git branch --show-current`, `git rev-parse HEAD` and the PR selected by `gh pr view --json url,headRefName,headRefOid` without a PR argument in that directory. The branch, SHA and PR URL must match the requested PR. If checkout or lookup is unsafe or ambiguous, explain the limitation and use the explicit PR diff for read-only review. Do not claim Ctrl-A p works in a different pane.

## Safety and publishing

- Investigate external systems read-only. Prepare and preview material external changes before asking for authorization when it is needed. Reuse authorization already given for the exact change.
- On macOS, verify GitHub CLI authentication in a shell with Keychain access before re-authenticating.
- `gh` and `rex` commands run outside the sandbox (`sandbox.excludedCommands`). Never pass `allowed_domains` or `dangerouslyDisableSandbox` for them.
- Keep secrets, credentials, auth files, and sensitive runtime data out of repositories, logs, and memory.
- Commit or push only when explicitly requested. Use a conventional prefix such as `feat:`, `fix:`, `refactor:`, `docs:`, `test:`, `chore:`, or `perf:` and a meaningful summary.

## Obsidian notes

- Consult `~/Documents/Codex` when a task needs earlier project decisions.
- Write to the vault only when the user requests a note or handoff there. Follow the vault's `AGENTS.md` for those edits.

## beBit projects

- For work on beBit repositories, including linked worktrees outside `~/Develop/bebit/`, first read `~/Develop/bebit/AGENTS.md` for the repository map and ticket checkout selection. This includes `beBit-tech` remotes and shared Herdr features. If the map is unavailable, say so and verify paths locally.
- Read the relevant checkout's own instructions. Treat related repos as read-only unless the task requires changes there. Identify the repo and branch or commit behind cross-repo findings.

## Rex tab naming

- When the Rex prompt hook requests a name, the main agent should run the supplied `~/.config/rex/name-tab` command once for the first clear task. Use its exact conversation ID and replace the example with 2–6 plain English words (letters and spaces only), such as `Review checkout flow`. Omit PR numbers, ticket IDs, branch names and sensitive details.
- Only the top-left tiled pane can name a generated tab. Helpers and subagents must skip naming. Never auto-rename sessions or panes, bypass the helper, or target a tab by focus. If the helper is unavailable or declines, continue the task silently.
