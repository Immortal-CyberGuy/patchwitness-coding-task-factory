#!/usr/bin/env bash
# Run from the repository root with Harbor 0.25.0, Docker and Compose v2.
set -eu
portfolio=${1:-release}
output=${2:-runs/linux}
python_bin=${PYTHON:-python3}
mkdir -p "$output"
docker version --format '{{.Server.Version}}'
docker compose version
"$python_bin" -m task_factory baseline --run "$portfolio" --evidence "$output/baseline"
"$python_bin" -m task_factory harbor --run "$portfolio" --evidence "$output/harbor"
"$python_bin" -m task_factory verify --run "$portfolio" --evidence "$output/controls" --engine docker --repeat 2 --jobs 2
