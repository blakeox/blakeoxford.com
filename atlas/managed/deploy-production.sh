#!/usr/bin/env bash
# The Atlas Worker is separate from the portfolio Worker's Git deployment.
set -euo pipefail
cd "$(dirname "$0")"

readonly account='cc3bb24ae3c87cff38c2be85df3dab29'
if [[ -n "${CLOUDFLARE_ACCOUNT_ID:-}" && "$CLOUDFLARE_ACCOUNT_ID" != "$account" ]]; then
  echo 'Atlas deployment account does not match the pinned production account.' >&2
  exit 1
fi
if [[ ! "${ATLAS_APPROVED_COMMIT:-}" =~ ^[a-f0-9]{40}$ ]]; then
  echo 'Set ATLAS_APPROVED_COMMIT to the full, approved main commit.' >&2
  exit 1
fi
if [[ "$(git rev-parse HEAD)" != "$ATLAS_APPROVED_COMMIT" ]]; then
  echo 'Atlas checkout does not match the approved commit.' >&2
  exit 1
fi
if [[ -n "$(git status --porcelain)" ]]; then
  echo 'Atlas production deploys require a clean checkout (including untracked files).' >&2
  exit 1
fi
is_current_main() {
  local remote_main
  remote_main="$(git ls-remote --exit-code origin refs/heads/main | cut -f1)" || return 1
  [[ "$remote_main" == "$ATLAS_APPROVED_COMMIT" ]]
}
if ! is_current_main; then
  echo 'Approved commit is no longer the GitHub main tip, or main could not be verified.' >&2
  exit 1
fi
if [[ "${1:-}" == '--check-only' ]]; then
  echo 'Atlas release preflight passed; no deployment performed.'
  exit 0
elif [[ "$#" != 0 ]]; then
  echo 'Unknown Atlas deployment argument.' >&2
  exit 1
fi

export CLOUDFLARE_ACCOUNT_ID="$account"
# Rebuild from the verified checkout instead of trusting existing ignored output.
npm --prefix .. test
if ! is_current_main || [[ "$(git rev-parse HEAD)" != "$ATLAS_APPROVED_COMMIT" ]] ||
    [[ -n "$(git status --porcelain)" ]]; then
  echo 'Atlas release checkout or main changed during validation; stopped before deploy.' >&2
  exit 1
fi
../node_modules/.bin/cf deploy --prebuilt --mode production --no-provision
ATLAS_TEST_URL=https://atlas.blakeoxford.com npm --prefix .. run test:live
