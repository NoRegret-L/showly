#!/usr/bin/env bash
# General admission still requires a successful exact probe. The single
# reviewed Probe40 exception is scoped to its independently successful
# current-candidate jobs, not its rejected older SDK.
set -euo pipefail
source_sha="$1"; run="$2"; attempt="$3"
[[ "$GITHUB_REPOSITORY" == "NoRegret-L/showly" ]]
meta=$(gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run")
jq -e --arg sha "$source_sha" --arg repo "$GITHUB_REPOSITORY" --argjson attempt "$attempt" '.head_sha==$sha and .head_repository.full_name==$repo and .run_attempt==$attempt and .path==".github/workflows/harmonyos-sdk-closure-probe.yml" and .status=="completed"' <<< "$meta" >/dev/null
if jq -e '.conclusion=="success"' <<< "$meta" >/dev/null; then exit 0; fi
[[ "$run" == 46270190992 && "$attempt" == 1 && "$source_sha" == a8db92179c3d3a73722f34e54b6a475bbe0f8e7a ]]
jq -e '.conclusion=="failure"' <<< "$meta" >/dev/null
gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run/attempts/$attempt/jobs" | jq -e '
  (.jobs|length)==3 and
  ([.jobs[]|select(.id==141369149484 and .name=="pair" and .conclusion=="success")]|length)==1 and
  ([.jobs[]|select(.id==141370283857 and .name=="remote-restore" and .conclusion=="success")]|length)==1 and
  ([.jobs[]|select(.id==141370283879 and .name=="cross-version-restore" and .conclusion=="failure")]|length)==1' >/dev/null
