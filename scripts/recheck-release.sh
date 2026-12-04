#!/usr/bin/env bash
# Run on Linux with Docker, Compose v2, Git and the README's Python dependencies.
set -eu
if [ "$#" -ne 2 ]; then echo "Usage: $0 <release.zip> <new-evidence-directory>" >&2; exit 2; fi
archive=$(realpath "$1")
out=$(realpath -m "$2")
mkdir "$out"
scratch=$(mktemp -d /var/tmp/maggi-judge-XXXXXX)
echo "$scratch" > "$out/scratch.txt"
project="$scratch/product"
fresh="$scratch/results"
mkdir "$project" "$fresh"
native=${FACTORY_PYTHON:-python}
runner=${HARBOR_PYTHON:-python}
finish() {
    status=$?
    trap - EXIT
    cp -a "$fresh/." "$out/" || status=1
    echo "$status" > "$out/driver-exit.txt"
    exit "$status"
}
trap 'exit 143' TERM
trap 'exit 130' INT
trap finish EXIT
cd "$project"
stage() {
    local label=$1
    shift
    echo "$(date -u +%FT%TZ) $label started" >> "$out/progress.log"
    local code=0
    "$@" > "$fresh/$label.log" 2>&1 || code=$?
    echo "$code" > "$fresh/$label.exit"
    echo "$(date -u +%FT%TZ) $label exit=$code" >> "$out/progress.log"
    return "$code"
}
sha256sum "$archive" | cut -d' ' -f1 > "$fresh/archive.sha256"
stage extract "$native" -m zipfile -e "$archive" .
"$native" -c 'import os,sys,zipfile; z=zipfile.ZipFile(sys.argv[1]); assert z.testzip() is None; [os.chmod(i.filename,(i.external_attr>>16)&0o777) for i in z.infolist()]' "$archive"
stage factory "$native" -m pytest -q --junitxml="$fresh/factory.xml"
base=cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
upstream=08b803cf32ceb2ae6a772c62d5da42757a897d44
stage clone git clone --quiet https://github.com/pallets/click.git "$scratch/click"
git -C "$scratch/click" checkout --quiet --detach "$base"
test -z "$(git -C "$scratch/click" status --porcelain)"
git -C "$scratch/click" rev-parse HEAD '8.5.1^{commit}' origin/main > "$fresh/source-revisions.txt"
stage regenerate "$native" -m task_factory generate --repo "$scratch/click" --out "$scratch/regenerated" --upstream-ref "$upstream"
cp "$scratch/regenerated/manifest.json" "$fresh/regenerated.json"
stage compare-generation "$native" -c 'import json,sys; a,b=(json.load(open(p)) for p in sys.argv[1:]); assert a["tasks"]==b["tasks"] and a["generator_digest"]==b["generator_digest"]; print("All five package and control digests match.")' release/manifest.json "$fresh/regenerated.json"
stage cold-build docker build --no-cache --progress=plain -t "maggi-audit:$(basename "$scratch")" release/tasks/source-flags/environment || true
stage baseline "$native" -m task_factory baseline --run release --evidence "$fresh/baseline" || true
stage native-controls "$native" -m task_factory verify --run release --evidence "$fresh/native" --engine native --family source-flags --repeat 1 --jobs 2 || true
families=(source-flags alias-warning ordered-events batch-prompts context-choices)
official() {
    stage "harbor-$1" "$runner" -m task_factory harbor --run release --family "$1" --evidence "$fresh/harbor/$1" || true
}
for ((i=0; i<${#families[@]}; i+=2)); do
    official "${families[i]}" & pid=$!
    if ((i+1 < ${#families[@]})); then official "${families[i+1]}"; fi
    wait "$pid"
done
stage controls "$native" -m task_factory verify --run release --evidence "$fresh/controls" --engine docker --repeat 2 --jobs 2 || true
image=$("$native" -c 'import json,sys; print(json.load(open(sys.argv[1]))["image"])' "$fresh/baseline/summary.json")
for family in "${families[@]}"; do
    mkdir "$fresh/$family"
    stage "upstream-$family" docker run --rm --network none -v "$project/release/tasks/$family/solution:/solution:ro" -v "$fresh/$family:/audit" "$image" bash -ec 'bash /solution/solve.sh; python -m pytest -q --junitxml=/audit/upstream.xml' || true
done
stage decision "$native" -m task_factory release-report --run release --evidence evidence --out "$fresh/decision" || true
for p in "$fresh"/*.exit; do test "$(cat "$p")" = 0 || exit 1; done
