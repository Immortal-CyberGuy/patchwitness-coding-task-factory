# Grading results

Engine: Direct Linux Docker trials. Commit: cf19179e8e2fd54c601378cec9e0d21bb12b6fb1.

| Task | Baseline | Reference | Alternate | Fault A | Fault B | Compatibility | Runs |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| source-flags | 0.0 | 1.0 | 1.0 | 0.6666666666666666 | 0.4444444444444444 | True | 10 |
| alias-warning | 0.0 | 1.0 | 1.0 | 0.6666666666666666 | 0.8333333333333334 | True | 10 |
| ordered-events | 0.0 | 1.0 | 1.0 | 0.75 | 0.625 | True | 10 |
| batch-prompts | 0.0 | 1.0 | 1.0 | 0.875 | 0.875 | True | 10 |
| context-choices | 0.0 | 1.0 | 1.0 | 0.5 | 0.5 | True | 10 |

## Reproducing a fault

Open FAMILY/1/fault-a/verdict.json for the failing node, input and observed output. The matching audit contract and cases.json contain the numbered rule and expected value.

The alternate and two deliberately faulty controls are compiled by this factory. This table makes no claim of an independent human review or a blind model trial.
