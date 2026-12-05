# PatchWitness

**A coding-task factory for the Innodata AI Hackathon · Team Maggi**

PatchWitness turns a clean checkout of [Pallets Click](https://github.com/pallets/click) into five feature-development tasks for evaluating coding agents. Each task gives a solver a public specification and a starting commit. Harbor grades its patch against new behavior and existing Click tests. For a broken implementation, a reviewer can replay the command that exposed the defect.

[Submission materials and form entries](submission/README.md) · [Download the 2 min 26 sec demo (MP4)](https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory/releases/download/demo-v1/PatchWitness-demo.mp4) · [Open the solution deck](submission/PatchWitness.pdf) · [Read the measured results](evidence/decision/report.md)

## A bug that passed the happy path

A blinded Gemini candidate implemented a warning for a retired option. The first time a caller used `--old-output=x`, the warning appeared on stderr. The same application then invoked its command again with `--old-output=y`. It received the right value, but stderr was empty. The patch stored warning history on the reusable option object. The requirement gives each invocation its own warning history.

That patch passed **5 of 6 feature checks and all 8 upstream regression checks**. Only `fresh-invocation` failed. A judge can inspect the original patch, the exact assertion, and the measured verdict. [Model case study and receipts](evidence/MODEL-PILOT.md)

## Five tasks from one real commit

All five start independently at Click **8.5.1**, commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. The table counts upstream regression entries per package. [Release manifest](release/manifest.json)

| Public task | Behavior under test | Feature checks | Regression entries |
| --- | --- | ---: | ---: |
| [Source-aware flags](release/tasks/source-flags/instruction.md) | An explicit output flag overrides an inherited setting. Two explicit conflicting choices fail before the callback. | 9 | 8 |
| [Alias warnings](release/tasks/alias-warning/instruction.md) | Warn once per invocation when the retired spelling is used. A literal value that looks like the alias stays quiet. | 6 | 8 |
| [Ordered operations](release/tasks/ordered-events/instruction.md) | Preserve the order of interleaved additions and removals, including repeated values. | 8 | 6 |
| [Batch prompts](release/tasks/batch-prompts/instruction.md) | A nested command in batch mode fails on missing required input before reading stdin. Ordinary interactive commands still prompt. | 8 | 8 |
| [Contextual choices](release/tasks/context-choices/instruction.md) | Tab completion and parsing use the active workspace. An uppercase value still fails an exact, case-sensitive choice. | 6 | 5 |

## What ran

| Check | Measured outcome | Evidence |
| --- | --- | --- |
| Official Harbor 0.25.0 commands | **10/10**. For every task, the untouched checkout scored 0 and the reference patch scored 1. All 37 feature checks distinguished the two. All 35 selected regression entries passed in both. | [Per-task audit](evidence/organizer-replay/summary.json) |
| Correct and faulty implementations | **50/50** fresh-container trials produced the expected outcomes. Each family ran five controls twice. Both correct implementations passed and both faulty ones lost credit. | [Control matrix](evidence/release-controls/report.md) · [Ten failure witnesses](evidence/witnesses/index.json) |
| Compatibility | Each of the five reference patches passed **2,434** tests in Click’s default Linux suite, with 24 skipped and one expected failure per run. The factory passed **14** tests. | [Full suite results](evidence/SUBMISSION-CHECK.md) · [Factory tests](evidence/organizer-replay/factory.xml) |
| Repeatability | All five package and control hashes matched across Windows and Linux. An OS-chosen seed changed observable behavior after the generator digest was recorded. | [Regeneration](evidence/regeneration.json) · [Fresh-seed run](evidence/withheld/decision.json) |

## Run it from a clean clone

Use Linux or WSL2 with Python 3.12+, Git, Docker Engine and Compose v2. Run the commands below in the same shell. The initial dependency installation, clone and Docker build require network access. Task evaluation runs offline. [Tested runtime](evidence/runtime.json)

```bash
git clone https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory.git
cd patchwitness-coding-task-factory
python3 -m venv .venv
. .venv/bin/activate
python -m pip install 'harbor==0.25.0' 'pytest==9.0.2'
```

**Replay one failure.** In the saved fixture, `REPORT_JSON=1` sets an inherited preference and `--table` selects a format explicitly. The reference selects `table` and exits 0. The faulty patch treats both values as competing flags, exits 2 and skips the callback. This command reruns both patches on that input and writes `runs/flag-witness/witness.json`. It uses the Git snapshot inside the task.

```bash
python -m task_factory witness --run release --family source-flags \
  --case env-vs-cli --control fault-a --out runs/flag-witness
```

**Run the two official Harbor checks.** NOP leaves Click untouched. The oracle applies the supplied reference patch. Each command creates a trial directory with the verifier’s output.

```bash
harbor run -p release/tasks/source-flags -a nop -k 1 -o runs/nop --no-delete -y
harbor run -p release/tasks/source-flags -a oracle -k 1 -o runs/oracle --no-delete -y
```

**Build and grade all five tasks.** Clone the upstream repository separately, pin the release, then run the pipeline. The upstream reference below reproduces the novelty screen used for the submission. The pipeline checks the clean baseline, generates the packages, runs Click’s default suite in Docker, and grades the five controls per family twice.

```bash
mkdir -p work
git clone https://github.com/pallets/click.git work/click
git -C work/click checkout --detach cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
python -m task_factory pipeline --repo work/click --out runs/new \
  --evidence runs/audit --engine docker --repeat 2 --jobs 2 \
  --upstream-ref 08b803cf32ceb2ae6a772c62d5da42757a897d44
python -m task_factory report --evidence runs/audit/controls
```

The generated tasks are in `runs/new/tasks/`. For the organizer’s checks across the new portfolio, run `python -m task_factory harbor --run runs/new --evidence runs/harbor`. Use fresh output directories on subsequent runs to preserve earlier receipts.

## How task generation and scoring work

1. **Check the starting code.** The generator verifies the exact clean checkout, inspects a relevant implementation path and searches for an existing public API. Each family records its nearest upstream behavior and the developer demand behind it. [Task audits](release/audit) · [Upstream observations](evidence/upstream-observations/observations.json)
2. **Compile a behavioral contract.** Each of five authored families offers two policies. The seed selects their combination, giving 32 possible portfolio policies. The compiler emits requirements and patches. A separate behavior table supplies concrete inputs and expected results. [Contracts](task_factory/contracts.py) · [Behavior cases](task_factory/cases.py)
3. **Package the task for Harbor.** Each folder contains `instruction.md`, `task.toml`, the pinned build environment, `solution/solve.sh` with a reference patch, and `tests/test.sh` with explicit feature and regression node IDs. A Git pack restores the baseline and original upstream tests. Harbor introduces the solution and private verifier at their respective stages. [Example package](release/tasks/source-flags)
4. **Grade observed behavior.** A failing regression gives reward **0**. If all regressions pass, reward is **feature cases passed ÷ feature cases declared**. Missing test nodes, setup errors and verifier failures produce diagnostics and no numeric reward. Each recorded trial identifies the package digest and individual outcomes. [Grading code](task_factory/templates/grade.py)

The generator and grader use **zero model calls**. The built-in alternate and faulty patches share the factory author. A separate blinded pilot used Gemini for candidate patches. Three families had both an unmodified full-credit model patch and a detected model fault. The other two had full-credit alternatives after documented local repairs. Codex assisted development. The pilot measured these specific tasks and attempts. [Pilot and limitations](evidence/MODEL-PILOT.md) · [Repairs](evidence/triage/README.md)

## Try a fresh seed

```bash
python -m task_factory challenge --repo work/click --run release --out runs/fresh --engine docker
```

The challenge records the generator digest before drawing a positive odd seed. It generates an ordered-operations variant and runs the same input on both contracts. On `--add=x --add=x --remove=x`, the submitted task retains three events and the variant collapses the adjacent duplicate to two. The verifier then runs five controls twice. To choose the seed yourself, append `--seed 17`. [Shared input and observed outputs](evidence/withheld/comparison/comparison.json)

<details>
<summary><strong>Developer and reviewer commands</strong></summary>

Run the factory tests, native controls, and an offline reconstruction of the release decision.

```bash
python -m pip install -r requirements-native.txt
python -m pytest -q
python -m task_factory verify --run release --evidence runs/native --engine native --repeat 2 --jobs 2
python -m task_factory release-report --run release --evidence evidence --out runs/decision
```

Build a selected family and compare two contracts on one input. The calibration command shows how a weak grader can accept a fault and how a grader requiring an exact patch can reject a valid alternate.

```bash
python -m task_factory generate --repo work/click --out runs/variant --family ordered-events --seed 1
python -m task_factory contrast --run release --variant runs/variant --out runs/contrast
python -m task_factory calibrate --run release --evidence runs/native --out runs/calibration
```

To evaluate another author's work, give them only the folder created by `prepare`. It contains the public requirements, the clean Click checkout, and a package receipt. Save their patch and pre-grading rationale, then run `assess` in a fresh evidence store.

```bash
python -m task_factory prepare --run release --family source-flags --out runs/solver
python -m task_factory assess --run release --family source-flags --patch candidate.patch \
  --author reviewer --expected correct --basis "Reviewed explicit overrides and tied sources" \
  --evidence runs/external
```

Replay the saved model candidates and the separately reviewed integration repairs without contacting a model. The raw-candidate audit returns a nonzero exit on an invalid trial or a disagreement with a reviewer's expectation and retains the results. A new `model-control` request uses `GEMINI_API_KEY` and can incur provider charges. The submitted pilot used its 15-request allowance. [Request ledger](evidence/model-final/request-ledger.json)

```bash
python scripts/assess_captures.py --run release --previous-run history/pre-pager \
  --previous-run history/before-submission-audit --regrade --captures evidence \
  --reviews evidence/model-reviews.json --evidence runs/raw-external
python scripts/reviewed_controls.py --run release --captures evidence --repo work/click --out runs/integration
python scripts/assess_captures.py --run release --captures runs/integration \
  --reviews runs/integration/integration-reviews.json --evidence runs/integrated-external
```

To export a source-only snapshot, run `git archive --format=zip -o PatchWitness-source.zip HEAD`. To rebuild the complete handoff, download the published MP4 to `submission/PatchWitness-demo.mp4` and run `python scripts/package_release.py --video submission/PatchWitness-demo.mp4 --out dist/PatchWitness-submission.zip` from a clean checkout. Use an unused output path. To audit the complete bundle on Linux, run `bash scripts/recheck-release.sh dist/PatchWitness-submission.zip runs/submission-audit`. The script extracts the archive, cold-builds Docker and exercises the organizer’s per-task commands and upstream regression suites.

</details>

## Submission materials

The submission folder collects the six portal fields, PDF, editable slides, and video link. The full ZIP also includes the MP4 and all code and verification evidence for offline inspection. [Submission folder](submission/README.md) · [Complete submission ZIP](https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory/releases/download/submission-v1/PatchWitness-submission.zip) · [Team handoff](HANDOFF.md) · [Technical audit](evidence/SUBMISSION-CHECK.md)

The embedded upstream source is distributed under Click’s BSD-3-Clause license. Each restored Click checkout includes the original license. [Click license](licenses/Click-BSD-3-Clause.txt)
