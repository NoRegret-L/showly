#!/usr/bin/env bash
# Independent successful Probe39 artifact/proof identities; never trust an
# unpinned archive-provided hash. Failure returns to the previously committed pin.
set -euo pipefail
[[ "$GITHUB_REPOSITORY" == "NoRegret-L/showly" ]] || exit 1
source_sha=030264a0c3f7dcf9505515907ae7a47765354e70
run=46254656991
proof=15308185029
proof_sha=fca5fb9fa3c8598b06e2fe4a7891efc979f7b07264015159b4a784afbdde20b6
artifact=15307546590
outer_sha=01bdf75c04161f7d882456cfbeb20e58fc24625a0f9794d0cb9d5266078dc0b2
key="closure-6.1.1.280-Linux-X64-$source_sha-$run-1"
start=$(date +%s%N)
gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run" | jq -e --arg sha "$source_sha" --arg repo "$GITHUB_REPOSITORY" '.conclusion=="success" and .head_sha==$sha and .head_repository.full_name==$repo and .run_attempt==1 and .path==".github/workflows/harmonyos-sdk-closure-probe.yml"' >/dev/null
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
[[ "$sha" =~ ^[a-f0-9]{64}$ ]]
hap_sha=$(unzip -p "$temp/proof.zip" hap-sha256)
[[ "$hap_sha" =~ ^[a-f0-9]{64}$ ]]
printf 'key=%s\nsha=%s\nartifact=%s\nouter_sha=%s\n' "$key" "$sha" "$artifact" "$outer_sha" >> "$GITHUB_OUTPUT"
echo "Probe39 proof verification nanoseconds=$(( $(date +%s%N)-start ))"
