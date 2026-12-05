# Blinded model controls

The factory froze its initial test packages before the external benchmark. Gemini received public instructions and excerpts from the original Click revision. It produced proposed source edits in one-shot requests. The local harness applied those edits, checked Python syntax, and graded the resulting patches in offline containers. The model received no private tests, reference patch or trial feedback. The prompts, response IDs, available token usage, model versions and raw responses are retained alongside the candidates. The submission audit later corrected grading and case sensitivity. The saved patches were run again against the revised tasks with identical solver-visible inputs and zero new model requests. [First assessments](https://github.com/Immortal-CyberGuy/patchwitness-coding-task-factory/blob/92b7b71e652eff4639519c85ce6af4cf65d5db59/history/first-model-assessments/model-reviews-results.json) · [Revised assessments](external/model-reviews-results.json)

## A plausible implementation that lost one test

Gemini placed the set of previously warned spellings on the reusable Click option object. The first invocation of `--old-output=x` warned correctly. A later invocation of `--old-output=y` on the same command returned the expected value and produced empty stderr. The rule requires one warning in each invocation. The implementation passed **5 of 6 feature checks and all 8 upstream regressions**. Only the `fresh-invocation` case failed. [Original patch](model-final/alias-warning/correct/candidate.patch) · [Measured verdict](external/alias-warning/6e600ff57bf4ff5c567313473b6116c07860f73f808182b2f335aa0d7ee51b50/5c89e1e0cd588aa858d22be51cd0b531a5dbd296412291af1604de2b00a2bf2a/verdict.json)

## What the runs established

| Family | Unmodified external result | Reviewed integration |
| --- | --- | --- |
| Source-aware flags | A later model solution earned 1. Its tie-handling mutation earned 6/9. Earlier proposals also damaged ordinary commands. | The raw pair supplies both controls. |
| Alias warnings | The proposed solution earned 5/6. A separately returned repeated-warning fault also earned 5/6. | Combining the model-authored context-local hook with its new-module export produced a full-credit alternative. |
| Ordered operations | The model's intended solution accessed an unavailable attribute on a parsed parameter. Its proposed mutation also had an indentation error. | Replacing the attribute with the public parameter name and aligning the model's mutation yielded a full-credit alternative and a 4/8 near miss. |
| Batch prompts | The model solution earned 1 and the child-inheritance mutation earned 7/8. | The raw pair supplies both controls. |
| Contextual choices | The model solution earned 1 and its case-insensitive completion mutation earned 5/6. | The raw pair supplies both controls. |

The request ledger counts the catalog lookup, six first-batch requests or reservations including the interrupted request, five pair requests and three final requests. A later request covered two public tasks in one response. The requested model identifier was `gemini-3.5-flash`. Individual capture records retain the version returned by the provider. The initial budget configuration produced incomplete replies. Their raw outputs and dispositions remain in the first batch. The outcome measures this specific harness, set of instructions and attempts. [Request ledger](model-final/request-ledger.json) · [All 15 raw patch assessments](external/model-reviews-results.json) · [Four integration assessments](integration-runs/integration-reviews-results.json)

## Replay the saved model patches

From a full clone in the documented Linux environment, restore the two frozen task snapshots and grade the saved patches in Docker. The script checks that the public instructions and Click checkout match the ones the model received. It retains each verdict, including invalid trials and disagreements with the reviewer's expectation. This replay makes zero model requests. [Runtime setup](../README.md#run-the-demo)

```bash
mkdir -p work
snapshots=$(mktemp -d work/model-snapshots.XXXXXX)
git archive 92b7b71e652eff4639519c85ce6af4cf65d5db59 \
  history/pre-pager history/before-submission-audit | tar -x -C "$snapshots"
python scripts/assess_captures.py --run release --captures evidence \
  --reviews evidence/model-reviews.json --regrade \
  --previous-run "$snapshots/history/pre-pager" \
  --previous-run "$snapshots/history/before-submission-audit" \
  --evidence "$snapshots/assessments"
```
