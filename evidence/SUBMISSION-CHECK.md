# Coding Task Factory validation results

All five submitted packages passed both official Harbor 0.25.0 checks. The untouched checkout earned 0 and the reference patch earned 1 for every task. The current records are tied to the package digests in the release manifest. [Participant guide](https://docs.google.com/document/d/1dk_C057AJFQsL5UzmNZ1YoQB7AWSml7go0NUrX-UrCM/edit) · [Release manifest](../release/manifest.json) · [Harbor trials and raw verifier paths](submission/harbor/summary.json)

| Task | Feature cases | Regression entries | Harbor NOP | Harbor Oracle | Full Click suite with reference |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Source-aware flags](../release/tasks/source-flags) | 9 | 8 | 0 | 1 | [2,434 passed](submission/full-reference/source-flags/pytest.log) |
| [Alias warnings](../release/tasks/alias-warning) | 6 | 8 | 0 | 1 | [2,434 passed](submission/full-reference/alias-warning/pytest.log) |
| [Ordered operations](../release/tasks/ordered-events) | 8 | 6 | 0 | 1 | [2,434 passed](submission/full-reference/ordered-events/pytest.log) |
| [Batch prompts](../release/tasks/batch-prompts) | 8 | 8 | 0 | 1 | [2,434 passed](submission/full-reference/batch-prompts/pytest.log) |
| [Contextual choices](../release/tasks/context-choices) | 6 | 5 | 0 | 1 | [2,434 passed](submission/full-reference/context-choices/pytest.log) |

All 37 feature cases distinguished NOP from Oracle, and all 35 selected regression entries passed on both. The untouched Click 8.5.1 checkout also passed 2,434 tests at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. Each full run used Click's default Linux pytest configuration and recorded 24 skips and one expected failure. [Baseline receipts](submission/baseline/summary.json) · [Baseline log](submission/baseline/pytest.log)

- **Repeatability.** A clean clone regenerated all five package and control hashes. The factory also passed 15 tests. [Regeneration](submission/regeneration.json) · [Factory tests](submission/factory.xml)
- **Grader validation.** Two Docker repetitions covered five controls per task, 50 trials in total. Reference and alternate solutions earned full credit, and each deliberately faulty patch lost credit. The 50 native control trials reproduced those outcomes. The current grader assigns zero when a completed regression check fails, including a call-phase exception raised outside the Click implementation. [Docker results](submission/docker/report.md) · [Native results](submission/native/summary.json) · [Example failure replay](submission/witness-source-flags/witness.json)
- **Design and variation.** Seed selection changes behavior rules across five authored task families. The upstream comparison evaluated the nearest existing Click behavior at two pinned revisions. [Task contracts](../release/audit) · [Upstream observations](upstream-observations/observations.json) · [Earlier fresh-seed comparison](withheld/comparison/comparison.json)
- **Earlier audits.** Only the verifier script changed inside each task package for the scoring correction. The earlier isolation probe, triage, witnesses, and blind Gemini pilot retain their original package digests. Their package snapshot is available at commit `14bbfe4`. [Isolation probe](organizer-replay/isolation.log) · [Repairs](triage/README.md) · [Model pilot](MODEL-PILOT.md) · [Earlier snapshot](https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory/tree/14bbfe4/release)

From the repository root, run the audit against the checked-in packages and records.

```bash
python -m task_factory release-report --run release --evidence evidence --out runs/submission-check
```
