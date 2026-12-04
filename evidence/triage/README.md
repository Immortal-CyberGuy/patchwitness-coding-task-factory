# First audit and repair

The first portfolio audit exercised 25 native trials. All five reference and alternate implementations passed. The alias-warning fault A also received full credit. Its warning for a canonical spelling contained only the canonical name. The fixture counted only stderr lines containing both names, so it discarded this incorrect output and mistook it for silence.

The stored first portfolio summary, original fixture and alias verdict preserve the observation. The revised fixture counts all nonempty stderr lines on this silent command and verifies that each warning names both spellings. It also checks that warnings stay off stdout. The unchanged wrong implementation is graded again in the submitted portfolio. The full first audit used an earlier package digest. Its results document development history.

| Observation | Change and retained evidence |
| --- | --- |
| Two Git object stores produced different pack bytes for the same commit. | Emit the pack in sorted object-ID order using stable stored DEFLATE blocks. A Linux clone later reproduced all five Windows package hashes and control hashes. [Independent rebuild](../regeneration.json) |
| Concurrent native workers timed out while the Linux runtime was being installed. | The verifier withheld the reward and recorded an invalid trial. The production controls run in fresh Linux containers. [Timeout verdict](native-timeout.json) |
| The first Linux image failed 24 pager cases. | Pin the missing Debian `less` package. The full upstream run went from 24 failures to zero. [Original baseline](../baseline-docker/summary.json) · [Corrected baseline](../release-baseline/summary.json) |
| Some independent model responses failed before an executable patch could be produced. | Preserve the original text and parsing dispositions, use structured responses for later requests, and count the interrupted request against the limit. [Request ledger](../model-final/request-ledger.json) |
| Native grading and Docker build-error diagnostics referenced a missing Python import. | Restore the import, run a full native control family and exercise the unavailable-image branch in the factory test suite. [Native replay](../revised-native/report.md) · [Tests](../final-tests.xml) |
| A Click exception in an existing regression produced a null reward on the first verifier. | Record where the exception was raised and score a failure inside Click during a collected test call. A passing feature and a broken existing API now earn zero. [Before](submission-audit/before.log) · [After](submission-audit/after.log) |
| Normalizing option names also normalized a context-dependent choice in the original reference. | Match provider values exactly, then exercise the grader on an app with case-insensitive option-name lookup. Uppercase `HTML` now exits 2 when the only allowed value is `html`. [Reproduction script](submission-audit/probe.py) |
