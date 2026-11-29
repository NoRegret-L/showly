#!/usr/bin/env bash
# Independently successful current-candidate jobs in Probe42. Exact reviewed
# outer and inner digests; on failure use full verified SDK.
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == "NoRegret-L/showly" ]] || exit 1
source_sha=75ce6ad792fbbbbdd114006219c8d1720a0b2e33
run=46273083552
proof=15314489679
proof_sha=d62dc2aa7c4510f860268399dcfbbab545a684cf6c8d50bba7d1e18015fb5faf
artifact=15314449886
outer_sha=fb91760b23b6d091c16286eac6a83b6a3d8e9e1e800b465f2fe21ca7c4d173dd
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
[[ "$sha" == "ad6aa4af378b7ea4cb96867c8dd86d19a2931658db238af7e5ba27324d5678ac" ]]
hap_sha=$(unzip -p "$temp/proof.zip" hap-sha256)
[[ "$hap_sha" =~ ^[a-f0-9]{64}$ ]]
printf 'key=%s\nsha=%s\nartifact=%s\nouter_sha=%s\n' "$key" "$sha" "$artifact" "$outer_sha" >> "$GITHUB_OUTPUT"
echo "Probe42 proof verification nanoseconds=$(( $(date +%s%N)-start ))"
