#!/bin/bash
# Keep the upstream picker and its removal checks intact.
set -eu
picker="$(dirname "$0")/rex-worktrunk/worktrunk.sh"
case "${1:-}" in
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
    echo "Could not refresh $base. Check Git access and retry. Press Enter to close." >&2
    if [[ -t 0 ]]; then read -r _; fi
    exit 1
  fi
fi
exec "$picker" "$@" --base "$base"
