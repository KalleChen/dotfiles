#!/bin/bash
# Called by a Rex terminal layer with the source session, pane and optional preferred base.
set -euo pipefail
sid=$1 block=$2 preferred=${3:-HEAD}
unset FZF_DEFAULT_OPTS FZF_DEFAULT_OPTS_FILE

failed() {
  if [[ -n ${path:-} ]]; then echo "Check worktree at $path before retrying." >&2; fi
  if [[ -t 0 ]]; then read -r -p "Worktree failed. Press Enter to close." _; fi
  exit 1
}
trap failed ERR
from=$(git rev-parse --show-toplevel)
head=$(git rev-parse --verify HEAD)
refs=$(git for-each-ref --sort=-committerdate \
  --format='%(refname:short)%09%(objectname:short=7)%09%(refname)%09%(objectname)%09%(symref)' \
  refs/heads refs/remotes)

# Keep the full ref and the exact commit behind each displayed row. Skip aliases like origin/HEAD.
rows=$({
  printf 'HEAD\t%.7s\tHEAD\t%s\n' "$head" "$head"
  printf '%s\n' "$refs"
} | awk -F '\t' -v first="refs/remotes/$preferred" '
  $4 && !$5 { if ($3 == first) print; else rest[++n] = $0 }
  END { for (i = 1; i <= n; i++) print rest[i] }')
choice=$(fzf --layout reverse --delimiter '\t' --with-nth 1,2 \
  --prompt 'Worktree base > ' --header 'Enter create detached worktree  Esc cancel' <<<"$rows") || {
  case $? in 1|130) exit 0 ;; *) failed ;; esac
}
IFS=$'\t' read -r label short ref oid <<<"$choice"

if [[ $ref == refs/remotes/* ]]; then
  remote_branch=${ref#refs/remotes/}
  remote=${remote_branch%%/*}
  git remote get-url -- "$remote" >/dev/null
  git fetch --quiet --no-tags --no-write-fetch-head --no-recurse-submodules \
    -- "$remote" "refs/heads/${remote_branch#*/}:$ref"
  latest=$(git rev-parse --verify "$ref^{commit}")
  if [[ $latest != "$oid" ]]; then
    fzf --layout reverse --no-input --no-info --header "Branch updated. Enter use latest  Esc cancel" \
      <<<"$label  $short → ${latest:0:7}" >/dev/null || {
      case $? in 130) exit 0 ;; *) failed ;; esac
    }
    oid=$latest
  fi
fi

main=$(wt step eval '{{ primary_worktree_path }}')
parent="$HOME/.worktrees/${main##*/}"
wt hook pre-switch
mkdir -p "$parent"
path=$(mktemp -d "$parent/scratch-${oid:0:7}-XXXXXXXX")
git worktree add --detach "$path" "$oid"
wt -C "$path" hook pre-start
wt -C "$path" hook post-start
wt -C "$path" hook post-switch
rex --autostart=false do -s "$sid" -b "$block" worktree_go \
  path="$path" from="$from" main="$main" >/dev/null
