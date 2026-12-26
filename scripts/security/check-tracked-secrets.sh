#!/usr/bin/env bash
# Report filenames only. Never echo matched credential values into CI logs.
set -euo pipefail

patterns=(
  'AKIA[0-9A-Z]{16}'
  'ghp_[A-Za-z0-9]{36}'
  'sk-[A-Za-z0-9]{48}'
  '(cfut|cfat|cfk|cfoat)_[A-Za-z0-9_-]{40,}'
  "CLOUDFLARE_API_TOKEN[[:space:]]*[:=][[:space:]]*['\"]?[A-Za-z0-9_-]{40}(['\"[:space:]]|$)"
)
args=()
for pattern in "${patterns[@]}"; do args+=(-e "$pattern"); done
if matches=$(git grep --cached -l -I -E "${args[@]}" --); then
  printf 'Potential credentials in tracked files (values redacted):\n%s\n' "$matches" >&2
  exit 1
else
  status=$?
  if [[ "$status" != 1 ]]; then exit "$status"; fi
fi
printf 'No obvious credentials found in tracked text files.\n'
