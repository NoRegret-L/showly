#!/usr/bin/env bash
# Independently successful current-candidate jobs in Probe46. Exact reviewed
# outer and inner digests; on failure use full verified SDK.
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == "NoRegret-L/showly" ]] || exit 1
source_sha=85628a94b47d81f56ddc2d7f59f89f3c01c03343
run=46426853288
proof=15383265323
proof_sha=b444c007fb354922335b295d2f2a9b7ba470c8d572d051042a810617e6baab01
artifact=15382521491
outer_sha=67a4982ba1afe885d43b76443e9327a9f68a6409c03b9cd95970f14d8a5713c6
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
echo "Probe46 proof verification nanoseconds=$(( $(date +%s%N)-start ))"
