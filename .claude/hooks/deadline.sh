#!/usr/bin/env bash
# Stop hook: refuse to end the turn before a timed session's deadline.
# .claude/deadline line 1 = end time (Unix epoch seconds), line 2 (optional) = checklist path.
# No file, or the deadline has passed: stopping is allowed.
dir="${CLAUDE_PROJECT_DIR:-$(pwd)}"
f="$dir/.claude/deadline"
[ -f "$f" ] || exit 0
end=$(head -n 1 "$f" | tr -dc '0-9')
[ -n "$end" ] || exit 0
list=$(sed -n 2p "$f" | tr -d '\r')
[ -n "$list" ] || list="the active checklist"
now=$(date +%s)
if [ "$now" -lt "$end" ]; then
  left=$(( (end - now + 59) / 60 ))
  printf '{"decision":"block","reason":"Timed session: %s min left (deadline %s). Do not stop, report or ask. Mark progress in %s and continue with its next unchecked item. A finished item or a natural stopping point is not the end."}\n' \
    "$left" "$(date -d "@$end" +%H:%M)" "$list"
fi
exit 0
