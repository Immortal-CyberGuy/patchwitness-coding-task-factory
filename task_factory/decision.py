"""Assemble a release decision from measured, digest-matched evidence."""
import os
from pathlib import Path
from xml.etree import ElementTree

from .replay import frozen, harvest
from .contracts import FAMILIES
from .storage import put, read_json, utc, write_json
from .verify import MODES


def release_report(run, evidence, out):
    entries = read_json(run / "manifest.json")["tasks"]
    for entry in entries:
        frozen(run, entry["family"])
    baseline = read_json(evidence / "release-baseline/summary.json")
    controls = read_json(evidence / "release-controls/summary.json")
    harbor = read_json(evidence / "release-harbor/summary.json")
    holdout = read_json(evidence / "release-heldout/summary.json")
    contrast = read_json(evidence / "release-variation/comparison.json")
    calibration = read_json(evidence / "release-calibration/calibration.json")
    withheld = read_json(evidence / "withheld/decision.json")
    commitment = read_json(evidence / "withheld/commitment.json")
    rerun = read_json(evidence / "regeneration.json")
    pipeline_run = read_json(evidence / "pipeline/manifest.json")
    pipeline_baseline = read_json(evidence / "pipeline/baseline/summary.json")
    pipeline_controls = read_json(evidence / "pipeline/controls/summary.json")
    suite = ElementTree.parse(evidence / "final-tests.xml").getroot().find("testsuite")
    raw = read_json(evidence / "external/model-reviews-results.json")
    repaired = read_json(evidence / "integration-runs/integration-reviews-results.json")
    witness_dir = evidence / "witnesses"
    witnesses = [read_json(witness_dir / row["file"]) for row in read_json(witness_dir / "index.json")]
    cal = {r["control"]: r for r in calibration["controls"]}
    global_checks = {
        "five_distinct_families": len(entries) == len(FAMILIES) and {e["family"] for e in entries} == set(FAMILIES),
        "factory_tests": suite is not None and int(suite.get("tests")) > 0 and int(suite.get("failures")) == int(suite.get("errors")) == 0,
        "one_command_pipeline": (evidence / "pipeline/exit-code.txt").read_text().strip() == "0"
                                and pipeline_baseline["status"] == pipeline_controls["status"] == "passed"
                                and pipeline_baseline.get("image") == pipeline_controls.get("image")
                                and [e["package_digest"] for e in entries] == [e["package_digest"] for e in pipeline_run["tasks"]],
        "byte_identical_regeneration": rerun["status"] == "passed" and len(rerun["tasks"]) == len(entries)
                                      and all(row["identical"] for row in rerun["tasks"]),
        "full_upstream_suite": baseline["status"] == "passed" and bool(baseline.get("image"))
                               and baseline["image"] == controls["image"],
        "official_harbor": harbor["status"] == "passed" and harbor.get("installed_version") == "0.25.0",
        "repeated_docker_controls": controls["status"] == "passed" and controls["engine"] == "docker"
                                    and controls["repetitions"] >= 2,
        "fresh_variant": holdout["status"] == "passed" and holdout["engine"] == "docker"
                         and contrast["status"] == "passed" and holdout["repetitions"] >= 2,
        "post_freeze_seed": withheld["status"] == "passed" and withheld["engine"] == "docker"
                            and withheld["generator_digest"] == commitment["generator_digest"] == controls["generator_digest"],
        "grader_calibration": cal["fault-a"]["injected_weak_grader_accepts"] and cal["fault-a"]["real_reward"] < 1
                              and not cal["alternate"]["injected_strict_grader_accepts"] and cal["alternate"]["real_reward"] == 1,
    }
    records = []
    for entry in entries:
        key, digest = entry["family"], entry["package_digest"]
        confirmed_faults = set()
        for witness in witnesses:
            mode = witness["mode"]
            if witness["family"] != key or witness["package_digest"] != digest or mode not in {"fault-a", "fault-b"}:
                continue
            expected = len(witness["steps"])
            reference = witness["runs"]["reference"]["matches"]
            fault = witness["runs"][mode]["matches"]
            if expected > 0 and len(reference) == len(fault) == expected and all(reference) and False in fault:
                confirmed_faults.add(mode)
        official = [r for r in harbor["trials"] if r["family"] == key and r["package_digest"] == digest]
        measurements = controls["tasks"][key]
        valid = {}
        for row in official:
            if not row["valid"]:
                continue
            folder = evidence / "release-harbor"
            path = folder / row["result"]
            observed = harvest([(path, read_json(path))], key, int(row["agent"] == "oracle"), folder)
            if observed["valid"] and observed["reward"] == row["reward"]:
                valid[row["agent"]] = observed["reward"]
        raw_checks = []
        for rep in range(1, controls["repetitions"] + 1):
            for mode in MODES:
                trial_dir = evidence / "release-controls" / key / str(rep) / mode
                v = read_json(trial_dir / "verdict.json")
                t = read_json(trial_dir / "trial.json")
                feature_ok = (v["feature_pass"] == 0 if mode == "nop" else
                              v["feature_pass"] == v["feature_total"] if mode in {"reference", "alternate"}
                              else 0 < v["feature_pass"] < v["feature_total"])
                raw_checks.append(v["valid"] and t["expected_outcome"] and v["regression_pass"] == v["regression_total"]
                                  and feature_ok and v["reward"] == float((trial_dir / "reward.txt").read_text()))
        check = (measurements["package_digest"] == digest and measurements["control_pass"] and all(raw_checks)
                 and confirmed_faults == {"fault-a", "fault-b"}
                 and valid == {"nop": 0, "oracle": 1})
        candidates = {"raw": [], "integration": []}
        for source, rows in (("raw", raw), ("integration", repaired)):
            for r in rows:
                if r["family"] == key and r["release_package_digest"] == digest and r["status"] == "matched":
                    base = "external" if source == "raw" else "integration-runs"
                    receipt_path = evidence / base / r["receipt"]
                    receipt = read_json(receipt_path)
                    verdict = read_json(receipt_path.parent / "verdict.json")
                    if (receipt["status"] == "matched" and receipt["package_digest"] == digest and verdict["valid"]
                        and receipt["reward"] == r["reward"] == verdict["reward"]
                        and verdict["regression_pass"] == verdict["regression_total"]
                        and (verdict["reward"] == 1 if r["expected"] == "correct" else bool(receipt["witnesses"]))):
                        candidates[source].append({"kind": r["expected"], "reward": r["reward"],
                                                  "receipt": base + "/" + r["receipt"]})
        raw_roles = {r["kind"] for r in candidates["raw"]}
        all_roles = raw_roles | {r["kind"] for r in candidates["integration"]}
        records.append({"family": key, "package_digest": digest, "feature_checks": entry["feature_count"],
                        "official": valid, "built_in_control_matrix": measurements["control_pass"],
                        "container_runs": measurements["runs"], "external_controls": candidates,
                        "replayed_fault_witnesses": sorted(confirmed_faults),
                        "unmodified_model_pair_verified": raw_roles == {"correct", "fault"},
                        "reviewed_control_pair_verified": all_roles == {"correct", "fault"},
                        "execution_gate": check})
    achieved = all(global_checks.values()) and all(r["execution_gate"] and r["reviewed_control_pair_verified"] for r in records)
    result = {"created_at": utc(), "status": "passed" if achieved else "needs_review",
              "global_checks": global_checks, "tasks": records,
              "definition": "Execution, repeated controls, reviewed external positives and negatives, and variation. Raw model pairs are also reported separately."}
    out.mkdir(parents=True, exist_ok=False)
    write_json(out / "decision.json", result)
    lines = ["# Release evidence", "", f"Release decision **{result['status']}**.", "",
             "Harbor's NOP agent leaves the checkout untouched. The oracle applies the supplied reference. "
             "A correct implementation earns 1 when it passes every feature and regression check.", "",
             "| Task | Feature checks | Harbor NOP | Harbor oracle | Docker control trials | Unmodified model pair | Pair including reviewed repairs |",
             "| --- | ---: | ---: | ---: | ---: | --- | --- |"]
    for row in records:
        values = [row["family"], row["feature_checks"], row["official"].get("nop"), row["official"].get("oracle"),
                  row["container_runs"], "Yes" if row["unmodified_model_pair_verified"] else "Incomplete",
                  "Yes" if row["reviewed_control_pair_verified"] else "Incomplete"]
        lines.append("| " + " | ".join(str(v) for v in values) + " |")
    lines += ["", "A model pair consists of a full-credit solution and a faulty patch caught on a stated behavior. "
              "The first model column counts unmodified patches. The last includes documented team repairs.", ""]
    for label, filename in (("Official Harbor trial results", "release-harbor/summary.json"),
                            ("Docker control scores", "release-controls/report.md"),
                            ("Upstream suite", "release-baseline/summary.json"),
                            ("Wrong-patch reproduction commands", "witnesses/index.json"),
                            ("Blind model results and repairs", "MODEL-PILOT.md"),
                            ("One-command pipeline run", "pipeline/controls/summary.json"),
                            ("Fresh-seed challenge", "withheld/decision.json"),
                            ("Independent regeneration hashes", "regeneration.json")):
        target = (evidence / filename).resolve()
        try:
            destination = Path(os.path.relpath(target, out)).as_posix()
        except ValueError:  # Windows paths on separate drives have no relative link.
            destination = target.as_uri()
        lines.append(f"- [{label}]({destination})")
    lines += ["", "The [machine-readable decision](decision.json) records each gate and links accepted external "
              "controls to their first assessment. The external audit retains rejected patches and invalid trials."]
    put(out / "report.md", "\n".join(lines) + "\n")
    return result
