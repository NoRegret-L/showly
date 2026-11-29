#!/usr/bin/env bash
# Independently successful current-candidate jobs in Probe43. Exact reviewed
# outer and inner digests; on failure use full verified SDK.
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == "NoRegret-L/showly" ]] || exit 1
source_sha=50abd08f734dcb0356bec894922806b6bf3b2577
run=46274671469
proof=15315424087
proof_sha=667bfbe319a79e7adff471de3b943d1236b0b3826500570d75249e2491c168a5
artifact=15315653202
outer_sha=b1c3398fe6418e137f1a81c172e029d271ce4b31b6677bf64f41fd3f7e3ecb60
key="closure-6.1.1.280-Linux-X64-$source_sha-$run-1"
start=$(date +%s%N)
bash "$(dirname "$0")/sdk_candidate_run.sh" "$source_sha" "$run" 1
for entry in "$proof:$proof_sha:sdk-closure-proof-$source_sha" "$artifact:$outer_sha:sdk-portable-$source_sha-1"; do
  IFS=: read -r id sha name <<< "$entry"
  gh api "repos/$GITHUB_REPOSITORY/actions/artifacts/$id" | jq -e --arg digest "sha256:$sha" --arg name "$name" --argjson run "$run" '.expired==false and .digest==$digest and .name==$name and .workflow_run.id==$run' >/dev/null
done
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
gh api "repos/$GITHUB_REPOSITORY/actions/artifacts/$proof/zip" > "$temp/proof.zip"
printf '%s  %s\n' "$proof_sha" "$temp/proof.zip" | sha256sum -c -
[[ "$(unzip -p "$temp/proof.zip" source)" == "$source_sha" && "$(unzip -p "$temp/proof.zip" key)" == "$key" ]]
sha=$(unzip -p "$temp/proof.zip" sha256)
[[ "$sha" == "0e2216073c16f6a64d694e8b5984a60c532ee6b2a40d0ecdeb5bd16988ddb213" ]]
hap_sha=$(unzip -p "$temp/proof.zip" hap-sha256)
[[ "$hap_sha" =~ ^[a-f0-9]{64}$ ]]
printf 'key=%s\nsha=%s\nartifact=%s\nouter_sha=%s\n' "$key" "$sha" "$artifact" "$outer_sha" >> "$GITHUB_OUTPUT"
echo "Probe43 proof verification nanoseconds=$(( $(date +%s%N)-start ))"
