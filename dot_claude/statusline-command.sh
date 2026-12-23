#!/bin/bash
# Statusline: model | folder (branch) | ctx % | 5h / 7d rate limits
J=/opt/homebrew/bin/jq
in=$(cat)
model=$(echo "$in" | $J -r '.model.display_name // empty')
effort=$(echo "$in" | $J -r '.effort.level // empty')
dir=$(echo "$in" | $J -r '.workspace.current_dir // .cwd // empty')
ctx=$(echo "$in" | $J -r '.context_window.used_percentage // empty')
h5=$(echo "$in" | $J -r '.rate_limits.five_hour.used_percentage // empty')
d7=$(echo "$in" | $J -r '.rate_limits.seven_day.used_percentage // empty')

out="$model"
[ -n "$effort" ] && out="$out ($effort)"
if [ -n "$dir" ]; then
  out="$out | $(basename "$dir")"
  br=$(/usr/bin/git --no-optional-locks -C "$dir" branch --show-current 2>/dev/null)
  [ -n "$br" ] && out="$out ($br)"
fi
[ -n "$ctx" ] && out="$out | $(printf 'ctx %.0f%%' "$ctx")"
rl=""
[ -n "$h5" ] && rl="$(printf '5h %.0f%%' "$h5")"
[ -n "$d7" ] && rl="${rl:+$rl · }$(printf '7d %.0f%%' "$d7")"
[ -n "$rl" ] && out="$out | $rl"
echo "$out"
