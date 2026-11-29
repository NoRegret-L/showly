#!/usr/bin/env bash
# Admission requires the exact successful probe, no failed-run exception.
set -euo pipefail
source_sha="$1"; run="$2"; attempt="$3"
[[ "$GITHUB_REPOSITORY" == "NoRegret-L/showly" ]]
gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run" | jq -e --arg sha "$source_sha" --arg repo "$GITHUB_REPOSITORY" --argjson attempt "$attempt" '.head_sha==$sha and .head_repository.full_name==$repo and .run_attempt==$attempt and .path==".github/workflows/harmonyos-sdk-closure-probe.yml" and .status=="completed" and .conclusion=="success"' >/dev/null
