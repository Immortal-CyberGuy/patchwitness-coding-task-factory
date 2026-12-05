# Coding Task Factory validation results

**All ten official Harbor trials passed on the team’s Linux Docker installation.** For each of five assignments, unchanged Click earned a reward of 0 and the reference patch earned 1.

The audit followed the organizer’s requirement to generate five new features from one clean, passing commit and run each task twice under Harbor. The table links the claims to the recorded tests and outputs. [Participant guide](https://docs.google.com/document/d/1dk_C057AJFQsL5UzmNZ1YoQB7AWSml7go0NUrX-UrCM/edit)

| Deliverable | Outcome | Evidence |
| --- | --- | --- |
| Approved source and repeatable generator | The Click 8.5.1 release tag resolves to `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. A fresh clone regenerated five package and control hashes. | [Public refs](organizer-replay/public-refs.txt) · [Independent regeneration](regeneration.json) |
| Substantive feature variation | Five authored behavior families cover precedence, alias migration, operation history, noninteractive prompting and context-sensitive completion. The generator varies their rules. A new seed changed the result on identical input. | [Task contracts](../release/audit) · [Fresh-seed run](withheld/decision.json) |
| Upstream novelty | Reviewed nearest built-in behavior at the baseline and the recorded public main revision. Custom extensions can implement similar behavior. | [Two-revision observations](upstream-observations/observations.json) |
| Container layout, licensing and solver isolation | Five standalone Harbor packages include the Git hash, BSD-3-Clause license metadata, test manifests, reference patch and runners. The cold-built base contains the clean checkout. Harbor introduces the private files at their grading stages. | [Layout](layout.json) · [Cold build](organizer-replay/cold-build.log) · [Isolation probe](organizer-replay/isolation.log) |
| Runnable source and declared tools | New host virtual environment, README dependency installation, pip consistency check, Harbor 0.25.0 and factory tests executed. Codex and Gemini use is documented. | [Installation](organizer-replay/setup-dependencies.log) · [Factory tests](organizer-replay/factory.xml) · [README](../README.md) |
| Validation and corrections | The grader awards the fraction of feature checks passed when regressions pass. A failed regression earns zero. Verifier failure produces no numeric reward. Fifty Docker trials covered two correct patches, the untouched baseline and two behavioral faults across five families. The team regraded historical model patches after repairing the verifier. | [Docker trials](release-controls/report.md) · [First model assessments](https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory/blob/92b7b71e652eff4639519c85ce6af4cf65d5db59/history/first-model-assessments/model-reviews-results.json) · [Repair record](triage/README.md) |
| Technical explanation | The implementation notes document the five authored families, seed selection, package layout, model use and limits of the measurements. | [How the factory works](../README.md#how-the-factory-works) · [Validation and limits](../README.md#validation-and-limits) · [Model pilot](MODEL-PILOT.md) |

## Official commands on the audited packages

| Task | Feature checks | Upstream regression entries | NOP | Oracle | Full upstream suite with oracle |
| --- | ---: | ---: | ---: | ---: | ---: |
| [source-flags](organizer-replay/harbor/source-flags/summary.json) | 9 | 8 | 0 | 1 | [2,434 passed](organizer-replay/source-flags/upstream.xml) |
| [alias-warning](organizer-replay/harbor/alias-warning/summary.json) | 6 | 8 | 0 | 1 | [2,434 passed](organizer-replay/alias-warning/upstream.xml) |
| [ordered-events](organizer-replay/harbor/ordered-events/summary.json) | 8 | 6 | 0 | 1 | [2,434 passed](organizer-replay/ordered-events/upstream.xml) |
| [batch-prompts](organizer-replay/harbor/batch-prompts/summary.json) | 8 | 8 | 0 | 1 | [2,434 passed](organizer-replay/batch-prompts/upstream.xml) |
| [context-choices](organizer-replay/harbor/context-choices/summary.json) | 6 | 5 | 0 | 1 | [2,434 passed](organizer-replay/context-choices/upstream.xml) |

All 37 feature cases failed on the untouched baseline and passed with their respective reference patches. All 35 selected regression entries passed in both runs. Each full upstream run also recorded 24 skips and one expected failure. Click excludes its 31,000 optional stress repetitions from its standard pytest command. [Per-node validation](organizer-replay/summary.json)
