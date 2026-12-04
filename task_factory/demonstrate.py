"""Replay two falsifiable claims on saved packages and grade records."""
import json
import os
from pathlib import Path
import sys
import tempfile

from . import BASE
from .replay import frozen, reserve
from .storage import git, read_json, restore, sha_file, write_json
from .verify import checked_run, control_path


def witness(run, family, case_id, mode, out):
    task, entry = frozen(run, family)
    cases = read_json(task / "tests/cases.json")
    case = next((c for c in cases if c["id"] == case_id), None)
    if case is None:
        raise ValueError("Available cases: " + ", ".join(c["id"] for c in cases))
    audit = run / "audit" / family
    patch = control_path(task, audit, mode)
    if mode in entry["control_digests"] and sha_file(patch) != entry["control_digests"][mode]:
        raise ValueError("Stored control changed")
    out = reserve(out, run)
    contract = read_json(audit / "contract.json")
    record = {"family": family, "case": case_id, "mode": mode, "engine": "native",
              "package_digest": entry["package_digest"], "rule": case["rule"],
              "requirement": contract["rules"][case["rule"] - 1], "steps": case["steps"], "runs": {},
              "replay_argv": ["python", "-m", "task_factory", "witness", "--run", run.as_posix(),
                              "--family", family, "--case", case_id, "--control", mode,
                              "--out", "runs/witness-" + family + "-" + mode]}
    script = ("import json,sys; from feature_fixture import observe; "
              "steps=json.loads(sys.argv[1]); print(json.dumps(list(observe(steps))))")
    for label in dict.fromkeys(("reference", mode)):
        with tempfile.TemporaryDirectory(prefix="click-witness-", ignore_cleanup_errors=True) as tmp:
            repo = Path(tmp) / "repo"
            restore(repo, task / "environment/click.pack", BASE)
            change = control_path(task, audit, label)
            if change:
                git(repo, "apply", "-", data=change.read_bytes())
            env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(repo / "src"), str(task / "tests")]),
                   "PYTHONDONTWRITEBYTECODE": "1"}
            try:
                observed = json.loads(checked_run([sys.executable, "-c", script, json.dumps(case["steps"])], repo, env))
                matches = [all(actual.get(k) == v for k, v in step["expect"].items())
                           for step, actual in zip(case["steps"], observed, strict=True)]
                record["runs"][label] = {"observed": observed, "matches": matches}
            except RuntimeError as exc:
                record["runs"][label] = {"execution_error": str(exc)}
    write_json(out / "witness.json", record)
    return record


def calibrate(run, evidence, out):
    task, entry = frozen(run, "source-flags")
    summary = read_json(evidence / "summary.json")
    if summary["tasks"]["source-flags"]["package_digest"] != entry["package_digest"]:
        raise ValueError("Evidence belongs to a different task")
    out = reserve(out, run)
    rows = []
    reference = task / "solution/reference.patch"
    for mode in ("reference", "alternate", "fault-a"):
        verdict = read_json(evidence / "source-flags/1" / mode / "verdict.json")
        if not verdict["valid"]:
            raise ValueError("Valid measured trials are required")
        patch = reference if mode == "reference" else run / "audit/source-flags" / (mode + ".patch")
        ordinary = "test_feature.py::test_behavior[ordinary]"
        witness = "test_feature.py::test_behavior[env-vs-cli]"
        rows.append({"control": mode, "real_reward": verdict["reward"],
                     "injected_weak_grader_accepts": verdict["tests"][ordinary]["status"] == "passed",
                     "injected_strict_grader_accepts": sha_file(patch) == sha_file(reference),
                     "source_precedence_probe": verdict["tests"][witness]})
    summary = {"family": "source-flags", "engine": summary["engine"], "package_digest": entry["package_digest"],
               "weak_rule": "Accept on the ordinary invocation probe alone.",
               "strict_rule": "Accept only a byte-identical reference patch.", "controls": rows}
    write_json(out / "calibration.json", summary)
    return summary


def contrast(first, second, out):
    one, _ = frozen(first, "ordered-events")
    two, _ = frozen(second, "ordered-events")
    if out.resolve().is_relative_to(second.resolve()):
        raise ValueError("Choose an evidence directory outside the frozen variant")
    out = reserve(out, first)
    command = ["--add=x", "--add=x", "--remove=x"]
    records = []
    for task in (one, two):
        case = next(c for c in read_json(task / "tests/cases.json") if c["id"] == "shared-input")
        step = case["steps"][0]
        if step["argv"] != command:
            raise ValueError("Shared witness inputs differ")
        records.append({"package": task.parent.parent.name, "argv": command,
                        "expected": step["expect"]["value"]["events"]})
    write_json(out / "expected-before-run.json", records)
    for row, task in zip(records, (one, two), strict=True):
        with tempfile.TemporaryDirectory(prefix="click-contrast-", ignore_cleanup_errors=True) as tmp:
            repo = Path(tmp) / "repo"
            restore(repo, task / "environment/click.pack", BASE)
            git(repo, "apply", "-", data=(task / "solution/reference.patch").read_bytes())
            env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(repo / "src"), str(task / "tests")]),
                   "PYTHONDONTWRITEBYTECODE": "1"}
            script = ("import json,sys; from feature_fixture import observe; "
                      "print(json.dumps(next(observe([{'argv': sys.argv[1:]}]))))")
            result = json.loads(checked_run([sys.executable, "-c", script, *command], repo, env))
            row.update(observed=result["value"]["events"], exit=result["exit"])
    passed = (records[0]["expected"] != records[1]["expected"]
              and all(r["expected"] == r["observed"] and r["exit"] == 0 for r in records))
    evidence = {"status": "passed" if passed else "failed", "engine": "native", "records": records}
    write_json(out / "comparison.json", evidence)
    return evidence
