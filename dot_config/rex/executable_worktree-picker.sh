#!/bin/bash
# Keep the upstream picker and its removal checks intact.
set -eu
picker="$(dirname "$0")/rex-worktrunk/worktrunk.sh"
case "${1:-}" in
  create)
    # The skill chooses the destination session and agent after creation.
    if [[ $# != 2 ]] || ! git check-ref-format --branch "$2" >/dev/null; then
      echo "usage: worktree-picker.sh create BRANCH" >&2
      exit 2
    fi
    ;;
  pick|switch) ;;
  *) exec "$picker" "$@" ;;
esac

base=@
remote=$(git remote get-url origin 2>/dev/null || true)
shopt -s nocasematch
case "${remote%.git}" in
  */bebit-tech/omnisegment|*:bebit-tech/omnisegment|*/bebit-tech/omnitag|*:bebit-tech/omnitag)
    base=origin/develop ;;
  */bebit-tech/*|*:bebit-tech/*)
    base=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD || echo '^') ;;
esac

# Refresh only the base ref. Never change the checked-out branch or FETCH_HEAD.
if [[ $base == origin/* ]]; then
  if ! git fetch --quiet --no-tags --no-write-fetch-head origin "refs/heads/${base#origin/}:refs/remotes/$base"; then
    echo "Could not refresh $base. Check Git access and retry." >&2
    if [[ $1 != create && -t 0 ]]; then read -r -p "Press Enter to close." _; fi
    exit 1
  fi
fi
if [[ $1 == create ]]; then
  exec wt switch --create "$2" --base "$base" --no-cd --format=json
fi
exec "$picker" "$@" --base "$base"
