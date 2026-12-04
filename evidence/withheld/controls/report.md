# Grading results

Engine: Direct Linux Docker trials. Commit: cf19179e8e2fd54c601378cec9e0d21bb12b6fb1.

| Task | Baseline | Reference | Alternate | Fault A | Fault B | Compatibility | Runs |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| ordered-events | 0.0 | 1.0 | 1.0 | 0.75 | 0.625 | True | 10 |

## Reproducing a fault

Open FAMILY/1/fault-a/verdict.json for the failing node, input and observed output. The matching audit contract and cases.json contain the numbered rule and expected value.

The alternate and two deliberately faulty controls are compiled by this factory. This table makes no claim of an independent human review or a blind model trial.
