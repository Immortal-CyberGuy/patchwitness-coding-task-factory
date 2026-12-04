# PatchWitness solution deck handoff

Use [the editable PowerPoint](PatchWitness.pptx) for changes and [the PDF](PatchWitness.pdf) for the portal. The deck follows the organizer’s eleven slides in order, including its branded cover and closing artwork. Team Maggi is competing in **Coding Task Factory**, led by **Shubham**. The team and repository walkthrough is in [the team handoff](../HANDOFF.md).

## The story to tell

A coding agent can return the expected value and still violate a public requirement. Open with the factory, show the alias patch that failed only on its second invocation, and then let a judge repeat that result. Use the remaining slides to show how the same approach yields five different tasks with reproducible grading.

The organizer gives implementation and validity 25% each, meaningful variation 20%, and originality and impact 15% each. Slides 5 to 7 address repeatability, slide 3 demonstrates a discriminating test, and slide 10 links the measurements. The layout uses one principal claim per slide, large evidence figures, short captions and diagrams. This adapts Y Combinator’s Demo Day guidance on legibility and simplicity to the technical judging criteria. [Organizer template](https://docs.google.com/presentation/d/1fXZJ86GvJ-UnR4C7CkeWoTnzNqC7-gznV7efty8Su50/edit) · [Official track and rubric](https://hack2skill.com/event/innodata) · [YC’s pitch-deck guidance](https://www.ycombinator.com/library/4T-how-to-design-a-better-pitch-deck)

## Slide-by-slide copy and speaker notes

The copy below is in reading order. The linked source for each slide lets a presenter check the exact denominator, public rule or command. The same speaker notes are embedded in the PowerPoint.

## Slide 1. Cover

Keep the original cover artwork. Place the project and registered team details in the original lower white panel.

**On-slide copy**

- PatchWitness
- A reproducible coding task factory for Pallets Click
- Team Maggi  /  Team leader Shubham
- Track 1  /  Coding Task Factory

**What to say**

PatchWitness builds small, reproducible exams for coding agents. We chose the Coding Task Factory track and one real Python library, Pallets Click. Our demo follows a patch that looked correct until the same command was invoked a second time.

[Organizer template](https://docs.google.com/presentation/d/1fXZJ86GvJ-UnR4C7CkeWoTnzNqC7-gznV7efty8Su50/edit) · [Release manifest](../release/manifest.json)

## Slide 2. Idea brief

Use the template’s title area. Give the left side to the two-line premise and the right side to a compact evidence card.

**On-slide copy**

- IDEA BRIEF
- What makes a coding task trustworthy?
- A feature request needs a known-good patch and a way to catch a near miss.
- PatchWitness compiles a behavioral rule into solver instructions, a reference patch and a grader that runs offline.
- 5
- independent tasks
- One clean repository One pinned starting commit
- Each package starts from Pallets Click 8.5.1.

**What to say**

An evaluation engineer needs three things to judge a coding agent fairly: a precise feature request, a known-good implementation and tests that discriminate between good and bad patches. PatchWitness generates all three together from the same pristine Click checkout. We deliver five standalone Harbor packages, so a judge can replay any one independently.

[Task specifications](../release/tasks) · [Generated manifest](../release/manifest.json)

## Slide 3. Opportunity and differentiation

Show the actual model case as two successive invocations on a shared command object. Use a clear visual distinction between required and observed stderr.

**On-slide copy**

- OPPORTUNITY
- The second invocation exposed the defect
- A retired flag must warn once per invocation, even when the command object is reused.
- PUBLIC INPUT
- REQUIRED STDERR
- MODEL STDERR
- --old-output=x
- One warning
- One warning
- --old-output=y
- One warning
- Empty
- 5 of 6 feature checks passed. All 8 regressions passed.
- Open the original patch and the measured verdict

**What to say**

The first Gemini submission in this example stored the warning state on a reusable option. It behaved correctly when exercised once. On the second fresh invocation, stderr was empty. The patch passed every selected upstream regression. A feature test tied to the public once-per-invocation rule isolated the defect, and the verdict names the failing node so a reviewer can reproduce it.

[Blind model case study](../evidence/MODEL-PILOT.md) · [Original patch](../evidence/model-final/alias-warning/correct/candidate.patch)

## Slide 4. Features

Use five table rows. Each row names a feature family and the concrete rule a judge can test.

**On-slide copy**

- FEATURES
- Five tasks change five different behaviors
- Flag precedence
- An explicit flag overrides a conflicting environment setting.
- Alias migration
- A retired alias warns once in each fresh invocation.
- Ordered operations
- Preserve the order of interleaved additions and removals.
- Batch prompts
- A missing required value fails without reading standard input.
- Context-aware choices
- Parsing and completion use the current workspace’s choices.
- 37 feature cases and 35 selected regression entries across the five packages.

**What to say**

These families probe different decisions: priority, invocation lifetime, order, input policy and context. Their names describe behavior, and each statement maps to executable checks. Each package gets its own feature and upstream regression manifests. The 35 regression entries are counted across manifests and can include overlapping upstream tests.

[All five public task instructions](../release/tasks) · [Counts and per-node outcomes](../evidence/organizer-replay/summary.json)

## Slide 5. Process and variation

The three boxes show the direction of the process. The same-input trace below them shows the behavioral change caused by a fresh seed.

**On-slide copy**

- PROCESS FLOW
- A fresh seed changes the expected answer
- 1
- Pin Click
- Verify the Git commit and passing baseline.
- 2
- Compile the rule
- Choose a family and seed. Emit a standalone task.
- 3
- Run the controls
- Grade fresh checkouts. Save observed verdicts.
- Shared input   --add=x  --add=x  --remove=x
- Release rule
- add x, add x, remove x
- Fresh seed rule
- add x, remove x
- Seed 1309383147   /   Both observed histories matched

**What to say**

The seed chooses among authored policies, so the generated family has bounded, inspectable variation. In the held-out exercise, we fixed the generator digest before drawing an odd seed. The exact same flags yielded three events for the release rule and two for the candidate that collapses an adjacent duplicate. Both actual results matched independently recorded expected histories.

[Fresh seed receipt](../evidence/withheld/decision.json) · [Exact shared input and both outputs](../evidence/withheld/comparison/comparison.json)

## Slide 6. Working interface

Use a terminal-style panel containing the exact two organizer commands. Add the two measured grades beneath it.

**On-slide copy**

- WORKING INTERFACE
- Replay one task from the terminal
- From the repository root

```bash
TASK=release/tasks/alias-warning
harbor run -p "$TASK" -a nop -k 1 -o runs/nop --no-delete -y
harbor run -p "$TASK" -a oracle -k 1 -o runs/oracle --no-delete -y
```

- 0.0  /  untouched Click
- 1.0  /  reference applied
- 0/6 feature checks pass
- 6/6 feature checks pass
- 8/8 existing regression checks pass in both trials.

**What to say**

A reviewer can run these commands from the repository root in the documented Harbor environment. The NOP agent leaves Click unchanged. The oracle applies the supplied reference implementation. The rewards shown belong to the alias-warning task. The retained evidence links to the task-local commands, node outcomes and verifier logs.

[Setup and commands](../README.md) · [Per-task Harbor receipts](../evidence/organizer-replay/harbor/alias-warning/summary.json)

## Slide 7. Architecture

Stack three horizontal stages. Give each a distinct label and keep the grading equation under the diagram.

**On-slide copy**

- ARCHITECTURE
- What the solver sees and how Harbor grades
- 01
- Factory
- Clean checkout + rule + seed  →  instructions, patch, tests and task metadata
- 02
- Solver
- Public instructions + clean Click checkout  →  candidate implementation
- 03
- Verifier
- Candidate + private tests in Docker  →  per-test outcomes, reward and logs
- Any failed regression scores 0. Otherwise, score = feature pass fraction.
- A verifier or infrastructure failure is recorded as invalid.

**What to say**

The factory builds an image containing the baseline and its own upstream tests. The coding agent sees the public instructions and original library. Harbor introduces the private verifier and oracle through their separate interfaces. A valid run earns the fraction of feature cases that pass if all selected regressions hold. A broken regression earns zero. An infrastructure failure records an invalid trial.

[Task layout](../evidence/layout.json) · [Image isolation probe](../evidence/organizer-replay/isolation.log) · [Grading implementation](../task_factory/templates/grade.py)

## Slide 8. Technology stack

Use three responsibility rows and state exactly where the optional model enters the workflow.

**On-slide copy**

- TECHNOLOGY STACK
- The toolchain follows Click’s own test stack
- GENERATE
- Python + Git
- Compile the rule and record source, package and control hashes.
- EXECUTE
- Harbor 0.25.0 + Docker Compose
- Run the task in isolation with Click 8.5.1, Python 3.12 and pytest.
- INSPECT
- JSON + JUnit XML + Markdown
- Trace a score back to its named case, inputs and observed outcome.
- Development assistance: OpenAI Codex. Independent candidate patches: Google Gemini.

**What to say**

Python compiles the task contracts and Git identifies the starting snapshot. pytest executes both new feature checks and selected Click tests. Harbor 0.25.0 uses Docker and Compose for isolated replay. We used OpenAI Codex to assist development and Google Gemini for independent candidate patches. A deterministic build or saved-task replay needs no model credentials.

[Verified runtime versions](../evidence/runtime.json) · [Model use and limits](../evidence/MODEL-PILOT.md)

## Slide 9. Cost and limits

Contrast resource types in two measured columns, then state the scope and the limits of the external pilot.

**On-slide copy**

- COST AND LIMITS
- The factory runs without paid inference
- 0
- model calls to generate or grade a saved task
- 15
- requests or reservations counted in the Gemini pilot
- Unmodified model solutions earned full credit in 3/5 families. Two more passed after documented local integration.
- Local compute time varies by machine. Monetary API spend was not measured.

**What to say**

The generation and replay path spends zero model credits. Our optional pilot accounted for 15 requests or reservations in total, including discovery and an interrupted request. Fifteen executable raw patches were graded. Three families had an unmodified full-credit Gemini solution and a detected fault. Two needed documented integration repairs. We do not have a measured currency total. The current generator supports five Click families.

[Model request ledger](../evidence/model-final/request-ledger.json) · [External results and repairs](../evidence/MODEL-PILOT.md) · [Challenge duration](../evidence/withheld/decision.json)

## Slide 10. Results and deliverables

Make the two validation counts the anchor. Link the judge directly to the repository and complete submission audit.

**On-slide copy**

- RESULTS AND DELIVERABLES
- All five tasks passed the organizer’s checks
- 10/10
- official Harbor trials
- 50/50
- Docker control trials
- 2,434 upstream tests passed on each reference patch.
- Each default suite also reported 24 skips and one expected failure.
- github.com/Immortal-CyberGuy/patchwitness-coding-task-factory
- Open the requirement-by-requirement submission audit

**What to say**

After a fresh installation and a cold Docker build, we ran the organizer’s two commands separately on every task. All ten returned their expected rewards. We also tested the clean baseline, reference, alternate and two faulty controls twice per family. The full default Click suite passed on each reference with 2,434 passes, 24 skips and one expected failure. Click excludes its optional stress repetitions by default. The repository contains the five generated packages, source code, reproducibility commands, failures and corrections.

[Official submission audit](../evidence/SUBMISSION-CHECK.md) · [50-trial control matrix](../evidence/release-controls/report.md) · [Project repository](https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory)

## Slide 11. Closing

Retain the organizer’s complete image-only thank-you slide, including both logos.

**On-slide copy**

Keep the organizer’s original “Thank you” artwork.

**What to say**

To review one task, start with the alias-warning model case or run the two Harbor commands on slide six. Every claimed score has a corresponding receipt in the repository.

[Reproduction guide](../README.md)

## Presenter checks

1. Open the repository and its release evidence in a signed-out browser. The clickable repository and audit links on slide 10 should work for a judge.
2. For a live terminal walkthrough, follow the setup in the README first. Use fresh output directories and have the saved per-task receipts ready to show.
3. If asked about originality, show the repeated-alias failure and the held-out ordered-events input. If asked about model performance, report the small pilot and its two integration repairs.
4. If a field or claim changes, edit the PowerPoint, export a fresh PDF, verify that all 11 pages are legible, and check the portal’s 5 MB PDF limit. Submit the public video link separately.

[Submission and technical checklist](../evidence/SUBMISSION-CHECK.md) · [Reproduction guide](../README.md)
