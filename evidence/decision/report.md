# Release evidence

Release decision **passed**.

Harbor's NOP agent leaves the checkout untouched. The oracle applies the supplied reference. A correct implementation earns 1 when it passes every feature and regression check.

| Task | Feature checks | Harbor NOP | Harbor oracle | Docker control trials | Unmodified model pair | Pair including reviewed repairs |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| source-flags | 9 | 0.0 | 1.0 | 10 | Yes | Yes |
| alias-warning | 6 | 0.0 | 1.0 | 10 | Incomplete | Yes |
| ordered-events | 8 | 0.0 | 1.0 | 10 | Incomplete | Yes |
| batch-prompts | 8 | 0.0 | 1.0 | 10 | Yes | Yes |
| context-choices | 6 | 0.0 | 1.0 | 10 | Yes | Yes |

A model pair consists of a full-credit solution and a faulty patch caught on a stated behavior. The first model column counts unmodified patches. The last includes documented team repairs.

- [Official Harbor trial results](../release-harbor/summary.json)
- [Docker control scores](../release-controls/report.md)
- [Upstream suite](../release-baseline/summary.json)
- [Wrong-patch reproduction commands](../witnesses/index.json)
- [Blind model results and repairs](../MODEL-PILOT.md)
- [One-command pipeline run](../pipeline/controls/summary.json)
- [Fresh-seed challenge](../withheld/decision.json)
- [Independent regeneration hashes](../regeneration.json)

The [machine-readable decision](decision.json) records each gate and links accepted external controls to their first assessment. The external audit retains rejected patches and invalid trials.
