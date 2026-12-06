# PatchWitness

**Innodata AI Hackathon · Coding Task Factory · Team Maggi**

PatchWitness generates feature-development assignments for AI coding agents from a clean checkout of Pallets Click. Each assignment ships with a public specification, a working reference patch and a Harbor verifier. When a patch fails, a reviewer can replay the input that exposed it. [Demo video · 2 min 26 sec](https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory/releases/download/demo-v1/PatchWitness-demo.mp4) · [Solution deck (PDF)](submission/PatchWitness.pdf) · [Editable PowerPoint](submission/PatchWitness.pptx)

Judges can run the five packages in [release/tasks](release/tasks) and inspect the matching [submission audit](evidence/SUBMISSION-CHECK.md). From the installed environment below, `python -m task_factory harbor --run release --evidence runs/judge-harbor` runs both official agents for every package.

## Run the demo

Use Linux or WSL2 with Python 3.12, Git, Docker Engine and Docker Compose v2. Start Docker first. Setup and the first image build need internet access. The verifier runs offline. Choose fresh output directories each time to preserve earlier results.

```bash
git clone https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory.git
cd patchwitness-coding-task-factory
python3 -m venv .venv
. .venv/bin/activate
python -m pip install 'harbor==0.25.0' -r requirements-native.txt

mkdir -p work
git clone https://github.com/pallets/click.git work/click
git -C work/click checkout --detach cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
python -m task_factory generate --repo work/click --seed 0 --out runs/demo \
  --upstream-ref 08b803cf32ceb2ae6a772c62d5da42757a897d44
```

Open `runs/demo/tasks/source-flags/instruction.md`. The assignment asks what happens when the environment selects JSON but a user types `--table`. The explicit request should win. Grade the generated task twice using Harbor’s standard agents. The untouched repository (`nop`) should score **0** and the supplied reference patch (`oracle`) should score **1**.

```bash
harbor run -p runs/demo/tasks/source-flags -a nop -k 1 -o runs/nop --no-delete -y
harbor run -p runs/demo/tasks/source-flags -a oracle -k 1 -o runs/oracle --no-delete -y
python -m task_factory witness --run runs/demo --family source-flags \
  --case env-vs-cli --control fault-a --out runs/witness
```

In `runs/witness/witness.json`, the reference returns `table` and exits 0. A deliberately faulty implementation treats the environment and the explicit flag as a conflict, exits 2 and skips the callback. Both ran on the same input. [Recorded witness](evidence/submission/witness-source-flags/witness.json)

To grade the entire generated set, run `python -m task_factory harbor --run runs/demo --evidence runs/harbor-all`. To reproduce the full pipeline, including the upstream baseline suite and repeated control trials, run the following from the same checkout.

```bash
python -m task_factory pipeline --repo work/click --seed 0 --out runs/full \
  --evidence runs/audit --upstream-ref 08b803cf32ceb2ae6a772c62d5da42757a897d44 \
  --engine docker --repeat 2 --jobs 2
python -m task_factory report --evidence runs/audit/controls
python -m pytest -q
```

## The five released assignments

Each package starts independently at Click **8.5.1**, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. The separate `--upstream-ref` pins the revision used to check for existing behavior. [Release manifest](release/manifest.json) · [Upstream license](licenses/Click-BSD-3-Clause.txt)

| Assignment | Example requirement | Feature checks | Upstream regression entries |
| --- | --- | ---: | ---: |
| [Source-aware flags](release/tasks/source-flags/instruction.md) | An explicit output flag overrides an inherited value. Two conflicting explicit flags raise a usage error. | 9 | 8 |
| [Alias warnings](release/tasks/alias-warning/instruction.md) | A retired option spelling warns once per invocation, even when used twice. | 6 | 8 |
| [Ordered operations](release/tasks/ordered-events/instruction.md) | Record interleaved additions and removals in input order, including repeated values. | 8 | 6 |
| [Batch prompts](release/tasks/batch-prompts/instruction.md) | A nested command inherits batch mode and fails before reading stdin when a required value is missing. | 8 | 8 |
| [Contextual choices](release/tasks/context-choices/instruction.md) | Parsing and tab completion use the active workspace’s choices and respect case. | 6 | 5 |

## How the factory works

The generator checks the repository revision and clean working tree, inspects the relevant Click implementation and compiles one of two authored policies for each family. The seed determines the policies and fixtures. These five families provide 32 portfolio policy combinations. A separate table defines the inputs and expected behavior. [Generator](task_factory/generator.py) · [Contracts](task_factory/contracts.py) · [Behavior cases](task_factory/cases.py)

Each package contains `instruction.md`, a `task.toml` with the full baseline commit, a Docker build environment with an embedded Git snapshot, the reference implementation in `solution/`, and a pytest verifier in `tests/`. The verifier checks new behavior listed in `fail_to_pass.json` and existing Click tests listed in `pass_to_pass.json`. A regression failure earns zero. If regressions pass, the reward is the share of feature checks passed. An infrastructure or collection failure produces diagnostic evidence and no numeric reward. [Example package](release/tasks/source-flags) · [Grader](task_factory/templates/grade.py)

For a concrete variation, run `python -m task_factory challenge --repo work/click --run release --out runs/fresh --engine docker --seed 17`. On `--add=x --add=x --remove=x`, one contract records three operations and the other collapses the adjacent duplicate and records two. That change alters the expected behavior on identical input. [Recorded comparison](evidence/withheld/comparison/comparison.json)

## Validation and limits

- **Official grades.** Across all five packages, Harbor gave each untouched checkout 0 and each reference 1. All 37 feature checks distinguished them. All 35 selected regression entries passed on both. The clean baseline and each reference also passed 2,434 tests in Click's default Linux suite, with 24 skips and one expected failure. [Per-task results](evidence/submission/harbor/summary.json) · [Full audit](evidence/SUBMISSION-CHECK.md)
- **Fault detection.** Fifty fresh-container trials covered five families, five controls per family and two repetitions. The reference and alternate passed, and both deliberately faulty patches lost credit in each family. A completed regression test that raises an exception during its test call earns zero. Verifier setup and collection errors still invalidate the trial. [Control matrix](evidence/submission/docker/report.md) · [Repair evidence](evidence/triage/README.md)
- **Independent candidate patches.** Generation and grading use no model calls or API keys. Codex assisted development. In a separate blind pilot, Gemini produced candidate Click patches. One patch passed five of six alias-warning checks and all eight regressions, but suppressed the warning on a second invocation. Three families had unmodified full-credit model patches and detected model faults. The other two used documented local integration to obtain full-credit alternatives. [Pilot results and original patches](evidence/MODEL-PILOT.md)
