# Superseded audit run

This run checked an earlier ZIP. Its clean public clone, package regeneration, cold Docker build, baseline and native control run succeeded. The audit was interrupted after two new grader and reference defects were reproduced. The original shell trap reported zero on termination despite missing stages. The current audit driver records SIGTERM and SIGINT explicitly. The final per-task evidence is in [the organizer replay](../organizer-replay/summary.json).
