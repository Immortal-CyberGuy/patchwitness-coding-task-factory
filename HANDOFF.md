# PatchWitness team handoff

**Team Maggi · Coding Task Factory · Led by Shubham**

We built a tool for people who evaluate AI coding agents. Give it the original Click library and it writes five different feature-development assignments. Each assignment has public requirements, a working answer, tests for the new behavior, and tests for old behavior that must keep working. A judge can give the assignment to another solver, grade its patch in Docker, and inspect the input responsible for a lost point.

For the slides, use the separate [slide-by-slide handoff](submission/HANDOFF.md), [editable PowerPoint](submission/PatchWitness.pptx), and [submission PDF](submission/PatchWitness.pdf).

## How to read this repo

| If you need to… | Start here |
| --- | --- |
| Understand one assignment as a solver | [Source-aware flags requirements](release/tasks/source-flags/instruction.md). Look at what `--table` should do when JSON is already enabled by the environment. |
| See the grader explain a failure | [Recorded witness](evidence/witnesses/source-flags/fault-a/witness.json). Read `steps`, then compare `runs.reference.observed` with `runs.fault-a.observed`. |
| Find the implementation | [Contract definitions](task_factory/contracts.py) contain the supported policies. The [generator](task_factory/generator.py) reads the Click checkout and assembles packages. The [compiler](task_factory/compiler.py) produces patches. [Behavior cases](task_factory/cases.py) define the inputs and expected observations. |
| See what Harbor receives | [Five released packages](release/tasks). Each has a Docker environment, public instructions, oracle patch and verifier. The separate [audit folders](release/audit) hold controls used to test the grader. |
| Explain our numbers | [Submission audit](evidence/SUBMISSION-CHECK.md) for the exact commands and results, [control matrix](evidence/release-controls/report.md) for partial scores, and [model pilot](evidence/MODEL-PILOT.md) for independent patch results. |
| Change or reproduce the product | [README](README.md) for setup and commands, [PRD](PRD.md) for the release criteria, and [repair history](evidence/triage/README.md) for bugs found during testing. |

## Show a judge the factory working

The published walkthrough follows the steps below. It uses a fresh terminal capture, a locally synthesized English voiceover and synchronized captions. Harbor's two trials took 96 seconds. The edit condenses that wait and labels the saved variation and portfolio evidence. [Download the 1080p demo](https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory/releases/download/demo-v1/PatchWitness-demo.mp4)

To reproduce the demo, complete the README's environment setup and upstream checkout first. Have Docker running and use fresh output directories for each run.

1. **Generate a fresh assignment on screen.** Run the command below and open `runs/demo-task/tasks/source-flags/instruction.md`. Point out the rule about the strongest source winning. Show the full baseline commit in `runs/demo-task/manifest.json`.

   ```bash
   python -m task_factory generate --repo work/click --family source-flags \
     --upstream-ref 08b803cf32ceb2ae6a772c62d5da42757a897d44 \
     --seed 0 --out runs/demo-task
   ```

2. **Run the two official agents.** Explain that NOP leaves the repository untouched and the oracle applies the reference patch. Show their actual rewards. The expected pair is 0 and 1 respectively.

   ```bash
   python -m task_factory harbor --run runs/demo-task --family source-flags \
     --evidence runs/demo-harbor
   ```

3. **Expose a plausible wrong answer.** Replay this input through the reference and the deliberately faulty patch. In the fixture, `REPORT_JSON=1` is inherited and `--table` is explicit. The reference runs the callback with `table` and exits 0. The faulty patch reports a conflict and exits 2. Show the two `observed` records in `runs/demo-witness/witness.json`.

   ```bash
   python -m task_factory witness --run runs/demo-task --family source-flags \
     --case env-vs-cli --control fault-a --out runs/demo-witness
   ```

4. **Show how the factory varies a task.** Open the saved comparison. The same `--add=x --add=x --remove=x` produces three events under one contract and two under the other. The fresh-seed command is in the README if a judge wants to choose a seed. Label the saved run when showing its evidence. [Actual comparison](evidence/withheld/comparison/comparison.json)

## Answers to likely judge questions

| Question | Answer we can substantiate |
| --- | --- |
| Why Click when three repositories were listed? | The guide asks for one approved repository. Click offers observable interactions across parsing, warnings, ordered operations, prompts and completion. All five assignments begin independently from the same real release. |
| What does a passing submission prove? | It satisfies the specified feature cases and selected upstream regressions. We additionally ran Click’s entire default Linux suite on each reference. Each run recorded 2,434 passes, 24 skips and one expected failure. |
| What are the 50 trials? | Five families × five controls × two fresh-container repetitions. Each family had an untouched baseline, reference, alternate implementation and two intentionally faulty patches. The ten official Harbor trials were run separately. |
| How much is generated? | We authored five behavior families. The generator reads the pinned repository, selects policy and fixture values, then emits requirements, patches, tests and metadata. A seed chooses from 32 portfolio policy combinations. |
| Did an independent agent solve the tasks? | Three families had unmodified full-credit Gemini patches and detected model faults. For the other two families, the team documented local repairs to model output. We kept the original attempts and regraded the saved patches. The pilot used its 15-request allowance. [Measured outcomes](evidence/MODEL-PILOT.md) |
| What surprised the team? | One early check ignored an incorrect warning on the preferred alias. A later audit found case-sensitive choices accepting uppercase input in a normalizing app. The repair history preserves both the failing behavior and the changes. [Audit and repairs](evidence/triage/README.md) |

## What the team still needs to do

The prototype has passed its technical audit. The remaining actions belong to the submission team. The dashboard deadline provided to the team is **6 December 2026 at 11:55 PM IST**.

| Action | Done when |
| --- | --- |
| Paste the demo URL | Use the direct MP4 link in the submission form. The file was downloaded signed out and matched the local master byte for byte. [Demo Video Link](https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory/releases/download/demo-v1/PatchWitness-demo.mp4) |
| Review the submission artifacts | Open the deck PDF, confirm team names and check its size against the portal’s 5 MB limit. Check that a signed-out reviewer can open the public project and read its evidence. [Deck PDF](submission/PatchWitness.pdf) · [Public repository](https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory) |
| Confirm the roster | Verify the registered names and eligibility in the dashboard. The technical guide and public FAQ give different minimum team sizes. A registered team of three or four fits both published ranges. [Technical guide](https://docs.google.com/document/d/1dk_C057AJFQsL5UzmNZ1YoQB7AWSml7go0NUrX-UrCM/edit) · [FAQ](https://hack2skill.com/event/innodata) |
| Submit and save proof | Select **Coding Task Factory**, use the prototype brief and stack text from the audit, paste the public **PatchWitness** URL and the video URL, upload the PDF, then retain the submission confirmation. [Form copy](evidence/SUBMISSION-CHECK.md#portal-checklist) · [Dashboard](https://hack2skill.com/event/innodata/dashboard/challenges) |
