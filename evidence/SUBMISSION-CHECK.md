# Coding Task Factory submission audit

**Technical result: passed on the team’s Linux Docker installation. Portal submission: pending.**

The organizer requires exactly one approved repository, five new feature tasks, a clean passing commit and two Harbor trials per task. The public FAQ accepts a CLI. The rubric assigns 25% each to implementation and validity, 20% to variation and 15% each to originality and impact. The jury assesses originality, quality and demo communication. [Technical guide](https://docs.google.com/document/d/1dk_C057AJFQsL5UzmNZ1YoQB7AWSml7go0NUrX-UrCM/edit) · [Judging criteria](https://hack2skill.com/event/innodata)

| Deliverable | Outcome | Evidence |
| --- | --- | --- |
| Approved source and repeatable generator | The Click 8.5.1 release tag resolves to `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. A fresh clone regenerated five package and control hashes. | [Public refs](organizer-replay/public-refs.txt) · [Independent regeneration](regeneration.json) |
| Substantive feature variation | Five authored behavior families cover precedence, alias migration, operation history, noninteractive prompting and context-sensitive completion. The generator varies their rules. A new seed changed the result on identical input. | [Task contracts](../release/audit) · [Fresh-seed run](withheld/decision.json) |
| Upstream novelty | Reviewed nearest built-in behavior at the baseline and the recorded public main revision. Custom extensions can implement similar behavior. | [Two-revision observations](upstream-observations/observations.json) |
| Container layout, licensing and solver isolation | Five standalone Harbor packages include the Git hash, BSD-3-Clause license metadata, test manifests, reference patch and runners. The cold-built base contains the clean checkout. Harbor introduces the private files at their grading stages. | [Layout](layout.json) · [Cold build](organizer-replay/cold-build.log) · [Isolation probe](organizer-replay/isolation.log) |
| Runnable source and declared tools | New host virtual environment, README dependency installation, pip consistency check, Harbor 0.25.0 and factory tests executed. Codex and Gemini use is documented. | [Installation](organizer-replay/setup-dependencies.log) · [Factory tests](organizer-replay/factory.xml) · [README](../README.md) |
| Validation and corrections | The grader emits a feature fraction, zero on a failed regression and no numeric reward on verifier failure. Fifty Docker trials tested two correct patches, the untouched baseline and two behavioral faults across five families. Historical model responses were regraded after the repair. | [Docker trials](release-controls/report.md) · [First model assessments](../history/first-model-assessments/model-reviews-results.json) · [Repair record](triage/README.md) |
| Technical explanation | Architecture, assumptions, reused components, five-family scope, limitations, model use and repair history are documented. | [PRD](../PRD.md) · [Model pilot](MODEL-PILOT.md) |

## Official commands on the audited packages

| Task | Feature checks | Upstream regression entries | NOP | Oracle | Full upstream suite with oracle |
| --- | ---: | ---: | ---: | ---: | ---: |
| [source-flags](organizer-replay/harbor/source-flags/summary.json) | 9 | 8 | 0 | 1 | [2,434 passed](organizer-replay/source-flags/upstream.xml) |
| [alias-warning](organizer-replay/harbor/alias-warning/summary.json) | 6 | 8 | 0 | 1 | [2,434 passed](organizer-replay/alias-warning/upstream.xml) |
| [ordered-events](organizer-replay/harbor/ordered-events/summary.json) | 8 | 6 | 0 | 1 | [2,434 passed](organizer-replay/ordered-events/upstream.xml) |
| [batch-prompts](organizer-replay/harbor/batch-prompts/summary.json) | 8 | 8 | 0 | 1 | [2,434 passed](organizer-replay/batch-prompts/upstream.xml) |
| [context-choices](organizer-replay/harbor/context-choices/summary.json) | 6 | 5 | 0 | 1 | [2,434 passed](organizer-replay/context-choices/upstream.xml) |

All 37 feature cases failed on the untouched baseline and passed with their respective reference patches. All 35 selected regression entries passed in both passes. Each full run also recorded 24 skips and 1 expected failure. Click excludes its 31,000 optional stress repetitions from its standard pytest command. These are results from the team’s environment. The organizer’s grading host and jury verdict are external. [Per-node validation](organizer-replay/summary.json)

## Portal checklist

| Field | Status |
| --- | --- |
| Challenge | Select **Coding Task Factory**. |
| Prototype brief | Ready to paste below, 420/1,024 characters. |
| Technology stack | Ready to paste below, 303/1,024 characters. |
| Public GitHub repository | Use [Team Maggi’s PatchWitness repository](https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory) for the submission form. The upstream Click URL identifies the input repository. |
| Demo video | Ready. The 2 min 26 sec recording shows fresh generation, both official Harbor trials, and a replayed faulty patch. The signed-out download matched the verified local MP4. [Public MP4 for the portal](https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory/releases/download/demo-v1/PatchWitness-demo.mp4) |
| Solution deck | Upload the [portal PDF](../submission/PatchWitness.pdf). Keep the [editable PowerPoint](../submission/PatchWitness.pptx) and [slide handoff](../submission/HANDOFF.md) for rehearsal and revisions. The portal limit is 5 MB. |
| Registered team and submission receipt | Unverified. The technical guide permits 1–4 members; the public FAQ says 3–4 and age 18+. A 3–4 member roster satisfies both size rules. The pasted dashboard gives 6 December 2026 at 11:55 PM IST. |

**Prototype brief**

PatchWitness generates five feature-development tasks from a clean Pallets Click release. Each task has public requirements, a reference patch and an offline Harbor grader. The factory tests an unchanged repository, valid implementations and plausible wrong patches, then shows the exact behavior that changed the score. A judge can supply a fresh seed, reproduce the packages and compare all five baselines and oracles.

**Technology stack**

Python 3.12, Pallets Click 8.5.1, pytest 9.0.2, Harbor 0.25.0, Docker, Docker Compose, Git and Linux. The deterministic generator runs without API credentials. OpenAI Codex assisted development. Google Gemini produced independent candidate patches. JSON, JUnit XML and Markdown retain the test evidence.

[Submission portal](https://hack2skill.com/event/innodata/dashboard/challenges) · [Organizer’s deck template](https://docs.google.com/presentation/d/1fXZJ86GvJ-UnR4C7CkeWoTnzNqC7-gznV7efty8Su50/edit) · [Public FAQ](https://hack2skill.com/event/innodata)
