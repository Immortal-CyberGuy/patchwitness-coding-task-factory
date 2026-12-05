# PatchWitness submission

**Innodata AI Hackathon · Team Maggi · Team leader Shubham**

Use the six entries below in the Hack2Skill prototype form. The team dashboard lists **6 December 2026 at 11:55 PM IST** as the deadline. The track accepts a command-line tool and asks for a demonstration of generation and validation. The portal has no separate deployed-app URL field. [Official event and FAQ](https://hack2skill.com/event/innodata) · [Participant guide](https://docs.google.com/document/d/1dk_C057AJFQsL5UzmNZ1YoQB7AWSml7go0NUrX-UrCM/edit)

### 1. Challenges

Coding Task Factory

### 2. Prototype Brief

PatchWitness turns a clean, pinned release of Pallets Click into five feature-development assignments for evaluating AI coding agents. Each assignment includes public instructions, a reference patch, feature tests and upstream regression checks. Harbor scored the unchanged code 0 and the reference patch 1 on all five tasks. Reviewers can replay the exact input that exposes a faulty patch or change the seed to generate a different behavioral rule.

### 3. Technology Stack being used

Python 3.12, Pallets Click 8.5.1, pytest 9.0.2, Harbor 0.25.0, Docker Engine and Compose v2, Git and Linux. A deterministic Python generator produces the tasks. JSON and JUnit XML record grading results. OpenAI Codex assisted development, and Google Gemini supplied candidate patches for a separate evaluation.

### 4. GitHub Public Repository Link

<https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory>

### 5. Demo Video Link

<https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory/releases/download/demo-v1/PatchWitness-demo.mp4>

This public GitHub link downloads the 2 min 26 sec MP4. The recording includes English narration and on-screen captions.

### 6. Upload your solution deck

Upload **PatchWitness.pdf** (11 slides, 447,348 bytes). The portal accepts PDFs up to 5 MB. [Open the PDF](PatchWitness.pdf) · [Download the PDF directly](https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory/raw/refs/heads/main/submission/PatchWitness.pdf)

## What the judges can verify

| Time in the demo | Demonstration | Evidence in the repository |
| --- | --- | --- |
| 0:14 | Generate a task from a clean Click checkout and inspect the resulting Harbor package. | [Public assignment](../release/tasks/source-flags/instruction.md) · [Release manifest](../release/manifest.json) |
| 0:52 | Grade the unchanged checkout and the reference patch. They score 0 and 1. Both pass the eight regression checks. | [Harbor trials](../evidence/organizer-replay/harbor/source-flags/summary.json) |
| 1:13 | Replay the faulty patch on a command that explicitly requests a table while its environment selects JSON. | [Input and observed outputs](../evidence/witnesses/source-flags/fault-a/witness.json) |
| 1:41 | Compare two task variants on the same input, then inspect the results across all five families. | [Variant comparison](../evidence/withheld/comparison/comparison.json) · [Five-task audit](../evidence/organizer-replay/summary.json) |

The recorded generation, Harbor checks and fault replay were run for the video. The final comparison and five-task table use saved evidence, labeled in the recording. The technical audit also includes test logs, corrections, tool use, and instructions for reproducing the results. [Technical audit](../evidence/SUBMISSION-CHECK.md) · [Reproduction commands](../HANDOFF.md#show-a-judge-the-factory-working)

## Team files

The PowerPoint is the editable source for the PDF. The complete ZIP contains the source, task packages, evidence, this form sheet, both deck formats and the video. [Editable PowerPoint](PatchWitness.pptx) · [Slide-by-slide notes](HANDOFF.md) · [Complete submission ZIP](https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory/releases/download/submission-v1/PatchWitness-submission.zip)

Before pressing Submit, confirm the registered team in the dashboard. The FAQ lists three to four members aged 18 or older, and the technical guide allows one to four. Save the confirmation after submission. [Dashboard](https://hack2skill.com/event/innodata/dashboard/challenges)
