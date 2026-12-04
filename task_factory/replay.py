"""Official runner, baseline and external patch intake. All evidence is write-once."""
import importlib.metadata
from pathlib import Path
import shutil
import subprocess
import sys
import time
from xml.etree import ElementTree

from . import BASE, HARBOR
from .storage import put, read_json, restore, sha_file, tree_digest, utc, write_json
from .verify import checked_run, docker_image, docker_trial, native_trial


def frozen(run, family):
    manifest = read_json(run / "manifest.json")
    if manifest["status"] != "generated" or manifest["base_commit"] != BASE:
        raise ValueError("Generation must complete at the pinned baseline")
    task = run / "tasks" / family
    entry = next((t for t in manifest["tasks"] if t["family"] == family), None)
    if entry is None or tree_digest(task) != entry["package_digest"]:
        raise ValueError("Missing or changed task " + family)
    return task.resolve(), entry


def reserve(out, run):
    out = out.resolve()
    if out.is_relative_to(run.resolve()):
        raise ValueError("Choose an evidence or export directory outside the frozen run")
    out.mkdir(parents=True, exist_ok=False)
    return out


def prepare(run, family, out):
    task, entry = frozen(run, family)
    out = reserve(out, run)
    restore(out / "click", task / "environment/click.pack", BASE)
    shutil.copyfile(task / "instruction.md", out / "instruction.md")
    write_json(out / "receipt.json", {"family": family, "package_digest": entry["package_digest"],
               "instruction_digest": sha_file(out / "instruction.md"), "baseline": BASE, "created_at": utc()})


def assess(run, family, patch, evidence, expected, author, basis, engine, image_id=None):
    task, entry = frozen(run, family)
    if not author.strip() or not basis.strip():
        raise ValueError("Supply the patch author and the pre-grading correctness or defect rationale")
    digest = sha_file(patch)
    known = set(entry["control_digests"].values()) | {sha_file(task / "solution/reference.patch")}
    if digest in known:
        raise ValueError("This patch matches a built-in control. Use verify for that control.")
    out = reserve(evidence / family / entry["package_digest"] / digest, run)
    shutil.copyfile(patch, out / "candidate.patch")
    receipt = {"created_at": utc(), "package_digest": entry["package_digest"], "patch_digest": digest,
               "author_supplied": author, "pre_grade_rationale": basis, "expected": expected,
               "engine": engine, "status": "running", "origin": "Imported patch; authorship is self-reported"}
    write_json(out / "assessment.json", receipt)
    try:
        if engine == "native":
            native_trial(task, out / "candidate.patch", out, False)
        else:
            receipt["image"] = image_id or docker_image(task, out / "build.log")
            docker_trial(task, out / "candidate.patch", out, False, receipt["image"])
        verdict = read_json(out / "verdict.json")
        feature_nodes = read_json(task / "tests/fail_to_pass.json")
        witnesses = [k for k in feature_nodes if verdict["tests"][k].get("exception") == "AssertionError"]
        correct = verdict["reward"] == 1
        rejected_by_behavior = verdict["feature_pass"] < verdict["feature_total"] and bool(witnesses)
        matched = (verdict["valid"] and verdict["regression_pass"] == verdict["regression_total"]
                   and (correct if expected == "correct" else rejected_by_behavior))
        receipt.update(status="matched" if matched else "review", reward=verdict["reward"], witnesses=witnesses)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        receipt.update(status="invalid", error=str(exc))
    write_json(out / "assessment.json", receipt)
    return receipt


def harvest(trials, key, expected, out):
    matching = [(p, d) for p, d in trials if d.get("task_name") == key]
    if len(matching) != 1:
        raise ValueError(f"Expected one trial for {key}, found {len(matching)}")
    path, data = matching[0]
    if data.get("exception_info"):
        raise RuntimeError(str(data["exception_info"])[:1400])
    reward = data["verifier_result"]["rewards"]["reward"]
    v = read_json(path.parent / "verifier/verdict.json")
    return {"reward": reward, "result": path.relative_to(out).as_posix(),
            "valid": v["valid"] and v["regression_pass"] == v["regression_total"]
                     and v["feature_pass"] == expected * v["feature_total"] and reward == v["reward"] == expected}


def harbor(run, evidence, repeats, selected, suite_jobs=0):
    if repeats < 1:
        raise ValueError("Repetitions must be positive")
    families = selected or [t["family"] for t in read_json(run / "manifest.json")["tasks"]]
    tasks = {key: frozen(run, key)[0] for key in families}
    if suite_jobs < 0 or (suite_jobs and selected):
        raise ValueError("Use --suite-jobs with the whole portfolio and a positive concurrency")
    out = reserve(evidence, run)
    report = {"started_at": utc(), "engine": "Harbor", "required_version": HARBOR, "trials": [], "status": "running"}
    write_json(out / "summary.json", report)
    try:
        version = importlib.metadata.version("harbor")
        report["installed_version"] = version
        if version != HARBOR:
            raise ValueError(f"Install harbor=={HARBOR} in the active Python environment (found {version})")
        cli = shutil.which("harbor", path=str(Path(sys.executable).parent)) or shutil.which("harbor")
        if not cli:
            raise ValueError("Harbor CLI is unavailable")
        report["docker_server"] = checked_run(["docker", "version", "--format", "{{.Server.Version}}"]).strip()
        groups = [(list(tasks), (run / "tasks").resolve(), "portfolio")] if suite_jobs else [
            ([key], path, key) for key, path in tasks.items()]
        for keys, task, group in groups:
            for rep in range(1, repeats + 1):
                for agent, expected in (("nop", 0), ("oracle", 1)):
                    dest = out / group / str(rep) / agent
                    dest.mkdir(parents=True)
                    args = [cli, "run", "-p", str(task), "-a", agent, "-k", "1", "-o", str(dest), "--no-delete", "-y"]
                    if suite_jobs:
                        args.extend(["-n", str(suite_jobs)])
                    started = time.monotonic()
                    error = None
                    trials = []
                    try:
                        with (dest / "harbor.log").open("w", encoding="utf-8") as log:
                            proc = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT, timeout=1800)
                        if proc.returncode:
                            raise RuntimeError(f"Harbor exited {proc.returncode}; see harbor.log")
                        payloads = [(p, read_json(p)) for p in dest.rglob("result.json")]
                        trials = [(p, d) for p, d in payloads if "verifier_result" in d]
                        if len(trials) != len(keys):
                            error = f"Expected {len(keys)} trial results, found {len(trials)}"
                    except (OSError, ValueError, TypeError, KeyError, RuntimeError, subprocess.SubprocessError) as exc:
                        error = str(exc)
                    for key in keys:
                        row = {"family": key, "rep": rep, "agent": agent, "package_digest": tree_digest(tasks[key]),
                               "command": args, "valid": False, "job_seconds": round(time.monotonic() - started, 3)}
                        try:
                            if error:
                                raise RuntimeError(error)
                            row.update(harvest(trials, key, expected, out))
                        except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
                            row["error"] = str(exc)
                        report["trials"].append(row)
                        print(key, agent, rep, row.get("reward"), row.get("error", ""), flush=True)
                    write_json(out / "summary.json", report)
        report["status"] = "passed" if report["trials"] and all(t["valid"] for t in report["trials"]) else "failed"
    except (OSError, ValueError, RuntimeError, importlib.metadata.PackageNotFoundError, subprocess.SubprocessError) as exc:
        report.update(status="unavailable", error=str(exc))
    write_json(out / "summary.json", report)
    return report


def baseline(run, evidence):
    family = read_json(run / "manifest.json")["tasks"][0]["family"]
    task, entry = frozen(run, family)
    out = reserve(evidence, run)
    record = {"base_commit": BASE, "engine": "docker", "started_at": utc(), "status": "running",
              "package_digest": entry["package_digest"], "environment_digest": tree_digest(task / "environment")}
    write_json(out / "summary.json", record)
    try:
        image = docker_image(task, out / "image-build.log")
        record["image"] = image
        args = ["docker", "run", "--rm", "--network", "none", "-v", f"{out}:/evidence", image,
                "bash", "-ec", f'test "$(git rev-parse HEAD)" = {BASE} && test -z "$(git status --porcelain)" && '
                "python -m pytest -q --junitxml=/evidence/upstream.xml"]
        with (out / "pytest.log").open("w", encoding="utf-8") as log:
            proc = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT, timeout=1800)
        record["exit_code"] = proc.returncode
        suites = ElementTree.parse(out / "upstream.xml").getroot().findall("testsuite")
        record["suites"] = [s.attrib for s in suites]
        success = suites and all(int(s.get("tests")) > 0 and int(s.get("errors")) == int(s.get("failures")) == 0 for s in suites)
        record["status"] = "passed" if proc.returncode == 0 and success else "failed"
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError, ElementTree.ParseError) as exc:
        record.update(status="unavailable", error=str(exc))
    write_json(out / "summary.json", record)
    return record
