import collections
import concurrent.futures
import importlib.metadata
import os
from pathlib import Path
import platform
import subprocess
import sys
import sys
import tempfile
import time

from . import BASE
from .storage import git, put, read_json, restore, sha_file, tree_digest, utc, write_json

MODES = ("nop", "reference", "alternate", "fault-a", "fault-b")
COMPATIBILITY = r"""
import json, click
from click.testing import CliRunner

@click.command()
@click.option("--label", multiple=True)
@click.option("--loud", is_flag=True)
def ordinary(label, loud):
    click.echo(json.dumps([list(label), loud]))

runner = CliRunner()
for args in ([], ["--label=--loud", "--label=b", "--loud"]):
    r = runner.invoke(ordinary, args, color=False, terminal_width=80)
    print(json.dumps([r.exit_code, r.stdout, r.stderr]))
"""


def checked_run(args, cwd=None, env=None, timeout=600):
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, timeout=timeout,
                            encoding="utf-8", errors="replace")
    if result.returncode:
        raise RuntimeError(f"{args[0]} exited {result.returncode}\n{(result.stdout + result.stderr)[-5000:]}")
    return result.stdout


def control_path(task, audit, mode):
    if mode == "nop":
        return None
    if mode == "reference":
        return task / "solution/reference.patch"
    return audit / (mode + ".patch")


def native_trial(task, patch, out, compatibility):
    with tempfile.TemporaryDirectory(prefix="maggi-click-", ignore_cleanup_errors=True) as directory:
        root = Path(directory) / "click"
        restore(root, task / "environment/click.pack", BASE)
        if patch:
            git(root, "apply", "--whitespace=nowarn", "-", data=patch.read_bytes())
        if compatibility:
            env = {**os.environ, "PYTHONPATH": str(root / "src"), "PYTHONIOENCODING": "utf-8"}
            put(out / "compatibility.jsonl", checked_run([sys.executable, "-c", COMPATIBILITY], root, env))
        checked_run([sys.executable, str(task / "tests/grade.py"), "--repo", str(root),
                     "--tests", str(task / "tests"), "--log-dir", str(out)])


def docker_image(task, log):
    name = "maggi-click:" + tree_digest(task / "environment")[:16]
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("w", encoding="utf-8") as output:
        result = subprocess.run(["docker", "build", "--progress=plain", "-t", name, str(task / "environment")],
                                stdout=output, stderr=subprocess.STDOUT, timeout=900)
    if result.returncode:
        raise RuntimeError(f"Image build exited {result.returncode}. See {log}\n"
                           + log.read_text(encoding="utf-8", errors="replace")[-1500:])
    return checked_run(["docker", "image", "inspect", "--format", "{{.Id}}", name]).strip()


def docker_trial(task, patch, out, compatibility, image):
    args = ["docker", "run", "--rm", "--network", "none", "-v", f"{task / 'tests'}:/tests:ro",
            "-v", f"{out}:/logs/verifier"]
    script = ""
    if patch:
        args.extend(["-v", f"{patch}:/tmp/control.patch:ro"])
        script = "git apply --whitespace=nowarn /tmp/control.patch\n"
    if compatibility:
        put(out / "compatibility_probe.py", COMPATIBILITY)
        script += "python /logs/verifier/compatibility_probe.py > /logs/verifier/compatibility.jsonl\n"
    checked_run(args + [image, "bash", "-ec", script + "bash /tests/test.sh"])


def trial(task, audit, mode, out, engine, image):
    out.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    result = {"mode": mode, "engine": engine, "valid": False, "reward": None}
    try:
        patch = control_path(task, audit, mode)
        compatibility = mode in {"nop", "reference", "alternate"}
        if engine == "native":
            native_trial(task, patch, out, compatibility)
        else:
            docker_trial(task, patch, out, compatibility, image)
        result.update(read_json(out / "verdict.json"))
        counts = (result["feature_pass"], result["feature_total"], result["regression_pass"], result["regression_total"])
        f, total, r, regressions = counts
        behavior = {key: rec for key, rec in result["tests"].items() if key.startswith("test_feature.py::")}
        mistakes = [k for k, rec in behavior.items() if rec.get("exception") == "AssertionError"]
        result["failed_behavior_assertions"] = mistakes
        if mode == "nop":
            ok = f == 0 and r == regressions
        elif mode in {"reference", "alternate"}:
            ok = f == total and r == regressions
        else:
            ok = 0 < f < total and r == regressions and len(mistakes) == total - f
        result["expected_outcome"] = bool(ok and result["valid"])
    except (OSError, RuntimeError, subprocess.TimeoutExpired, ValueError) as exc:
        result.update(error=str(exc), expected_outcome=False)
        if (out / "verdict.json").exists():
            result["diagnostic"] = read_json(out / "verdict.json")
    result["seconds"] = round(time.monotonic() - start, 3)
    write_json(out / "trial.json", result)
    return result


def verify(run, evidence, engine, repetitions, jobs, selected=None):
    run, evidence = run.resolve(), evidence.resolve()
    if repetitions < 1 or jobs < 1:
        raise ValueError("Repetitions and jobs must be positive")
    if evidence.is_relative_to(run / "tasks") or evidence.is_relative_to(run / "audit"):
        raise ValueError("Evidence must be outside the immutable task packages and controls")
    manifest = read_json(run / "manifest.json")
    if manifest.get("status") != "generated" or manifest.get("base_commit") != BASE:
        raise ValueError("Verification requires a completed generation at the pinned commit")
    entries = [x for x in manifest["tasks"] if not selected or x["family"] in selected]
    if not entries or (selected and {e["family"] for e in entries} != set(selected)):
        raise ValueError("Requested families are absent from this run")
    for entry in entries:
        key = entry["family"]
        if tree_digest(run / "tasks" / key) != entry["package_digest"]:
            raise ValueError("Changed task package: " + key)
        for mode, digest in entry["control_digests"].items():
            if sha_file(run / "audit" / key / (mode + ".patch")) != digest:
                raise ValueError("Changed audit control: " + key + "/" + mode)
    evidence.mkdir(parents=True, exist_ok=False)
    summary = {"engine": engine, "recorded_at": utc(), "base_commit": BASE, "platform": platform.platform(),
               "python": platform.python_version(), "repetitions": repetitions, "status": "running",
               "generator_digest": manifest["generator_digest"], "tasks": {}, "image": None,
               "origin": "Native Python trials" if engine == "native" else "Direct Linux Docker trials",
               "harbor_trials": 0, "blind_external_trials": 0}
    write_json(evidence / "summary.json", summary)
    image = None
    if engine == "docker":
        try:
            image = docker_image(run / "tasks" / entries[0]["family"], evidence / "image-build.log")
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            summary.update(status="unavailable", error=str(exc))
            write_json(evidence / "summary.json", summary)
            print(str(exc), file=sys.stderr)
            return summary
        summary["image"] = image
    elif engine != "native":
        raise ValueError("Unsupported verification engine")
    else:
        summary["pytest"] = importlib.metadata.version("pytest")
    pending = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        for entry in entries:
            key = entry["family"]
            for rep in range(1, repetitions + 1):
                for mode in MODES:
                    dest = evidence / key / str(rep) / mode
                    f = pool.submit(trial, run / "tasks" / key, run / "audit" / key, mode, dest, engine, image)
                    pending.append((f, key, rep, mode, dest))
        outcomes = collections.defaultdict(dict)
        for future, key, rep, mode, dest in pending:
            raw = future.result()
            outcomes[key][(rep, mode)] = raw
            print(f"{key:18} {rep} {mode:10} reward={raw['reward']} {'OK' if raw['expected_outcome'] else 'CHECK'}", flush=True)
    for entry in entries:
        key = entry["family"]
        rows = outcomes[key]
        compatible = True
        for rep in range(1, repetitions + 1):
            files = [evidence / key / str(rep) / m / "compatibility.jsonl" for m in ("nop", "reference", "alternate")]
            compatible &= all(p.is_file() for p in files) and len({p.read_bytes() for p in files}) == 1
        def signature(row):
            return (row["reward"], [(k, v["status"]) for k, v in sorted(row.get("tests", {}).items())])
        consistent = all(signature(rows[(r, m)]) == signature(rows[(1, m)])
                         for m in MODES for r in range(2, repetitions + 1))
        summary["tasks"][key] = {
            "package_digest": entry["package_digest"], "policy": entry["policy"], "compatibility": compatible,
            "consistent": consistent, "runs": len(rows), "control_pass": compatible and consistent and all(
                x["expected_outcome"] for x in rows.values()),
            "controls": {m: {k: rows[(1, m)].get(k) for k in ("reward", "feature_pass", "feature_total",
                "regression_pass", "regression_total", "failed_behavior_assertions")} for m in MODES}}
    summary["status"] = "passed" if all(x["control_pass"] for x in summary["tasks"].values()) else "failed"
    write_json(evidence / "summary.json", summary)
    write_report(evidence, summary)
    return summary


def write_report(evidence, summary):
    rows = ["# Grading results", "", f"Engine: {summary['origin']}. Commit: {summary['base_commit']}.",
            "", "| Task | Baseline | Reference | Alternate | Fault A | Fault B | Compatibility | Runs |",
            "| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |"]
    for key, entry in summary["tasks"].items():
        cells = [str(entry["controls"][m]["reward"]) for m in MODES]
        rows.append("| " + " | ".join([key, *cells, str(entry["compatibility"]), str(entry["runs"])]) + " |")
    rows += ["", "## Reproducing a fault", "",
             "Open FAMILY/1/fault-a/verdict.json for the failing node, input and observed output. "
             "The matching audit contract and cases.json contain the numbered rule and expected value.",
             "", "The alternate and two deliberately faulty controls are compiled by this factory. "
             "This table makes no claim of an independent human review or a blind model trial."]
    put(evidence / "report.md", "\n".join(rows) + "\n")
