#!/usr/bin/env python3
"""First independently verified SDK ready wins; no heuristic timeout or retries."""
import concurrent.futures, os, pathlib, signal, subprocess, time
root=pathlib.Path(os.environ["RUNNER_TEMP"])
portable=root/"portable-sdk"
full=root/"race-full-sdk"
portable.mkdir();full.mkdir()
scripts={
"portable":r'''
set -euo pipefail
[[ "$PIN_KEY" =~ ^closure-6\.1\.1\.280-Linux-X64-([a-f0-9]{40})-([0-9]+)-([0-9]+)$ ]]
source=${BASH_REMATCH[1]}; run=${BASH_REMATCH[2]}; attempt=${BASH_REMATCH[3]}
gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run" | jq -e --arg sha "$source" --arg repo "$GITHUB_REPOSITORY" --argjson attempt "$attempt" '.conclusion=="success" and .head_sha==$sha and .head_repository.full_name==$repo and .run_attempt==$attempt and .path==".github/workflows/harmonyos-sdk-closure-probe.yml"' >/dev/null
gh run download "$run" --repo "$GITHUB_REPOSITORY" --name "sdk-portable-$source-$attempt" --dir .
printf '%s  %s\n' "$PIN_SHA" closure-sdk.tar.zst | sha256sum -c -
zstd -dc closure-sdk.tar.zst | tar -xf -
''',
"full":r'''
set -euo pipefail
file=ohos-sdk-linux-amd64.tar.gz
gh release download 6.1.1.280 --repo ErBWs/ohos-sdk --pattern "$file.a?" --pattern "$file.sha256"
digest="$(awk 'NR==1 {print $1}' "$file.sha256")"
[[ "$digest" =~ ^[a-fA-F0-9]{64}$ ]]
actual="$(cat "$file.aa" "$file.ab" | sha256sum | cut -d' ' -f1)"
[[ "$actual" == "$digest" ]]
cat "$file.aa" "$file.ab" | pigz -dc | tar -xf -
'''
}
start=time.monotonic()
children={}
winner=None
try:
    for kind,directory in (("portable",portable),("full",full)):
        children[kind]=subprocess.Popen(["bash","-c",scripts[kind]],cwd=directory,start_new_session=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(children)) as pool:
        futures={pool.submit(p.wait):kind for kind,p in children.items()}
        for future in concurrent.futures.as_completed(futures):
            kind=futures[future];code=future.result()
            directory=portable if kind=="portable" else full
            elapsed=time.monotonic()-start
            print(f"SDK race {kind}: exit={code}, elapsed={elapsed:.3f}s",flush=True)
            if code==0 and (directory/"command-line-tools/bin/hvigorw").is_file() and (directory/"command-line-tools/sdk").is_dir():
                winner=kind
                for other,p in children.items():
                    if other!=kind and p.poll() is None:
                        try:os.killpg(p.pid,signal.SIGKILL)
                        except ProcessLookupError:pass
                break
finally:
    for p in children.values():
        if p.poll() is None:
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
        p.wait()
if winner is None:raise SystemExit("Both verified SDK recovery paths failed")
if winner=="portable":
    (portable/"closure-sdk.tar.zst").replace(root/"closure-sdk.tar.zst")
with open(os.environ["GITHUB_OUTPUT"],"a") as out:out.write(f"kind={winner}\n")
with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as out:out.write(f"SDK race winner={winner}; ready seconds={time.monotonic()-start:.3f}\n")
