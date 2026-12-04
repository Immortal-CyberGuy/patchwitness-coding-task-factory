import argparse
import math
from pathlib import Path
import subprocess
import sys

from .contracts import FAMILIES
from . import BASE
from .generator import generate
from .storage import read_json
from .verify import verify, write_report
from .replay import assess, baseline, harbor, prepare
from .demonstrate import calibrate, contrast, witness


def main():
    parser = argparse.ArgumentParser(prog="python -m task_factory", description="Generate and audit Click feature tasks for Harbor.")
    subs = parser.add_subparsers(dest="action", required=True)
    build = subs.add_parser("generate", help="Compile contracts against a clean Click 8.5.1 clone")
    build.add_argument("--repo", type=Path, required=True)
    build.add_argument("--out", type=Path, required=True)
    build.add_argument("--seed", type=int, default=0)
    build.add_argument("--family", choices=FAMILIES, action="append")
    build.add_argument("--baseline", choices=[BASE], default=BASE, help="Expected full Click baseline commit")
    build.add_argument("--count", type=int, help="Number of selected families, in the order listed")
    build.add_argument("--budget", type=float, default=0.0, metavar="USD",
                       help="Maximum generation spend in USD. The deterministic generator costs zero.")
    build.add_argument("--upstream-ref", default="origin/main")
    check = subs.add_parser("verify", help="Grade stored packages and synthetic controls from clean checkouts")
    check.add_argument("--run", type=Path, required=True)
    check.add_argument("--evidence", type=Path, required=True)
    check.add_argument("--engine", choices=["docker", "native"], default="docker")
    check.add_argument("--repeat", type=int, default=2)
    check.add_argument("--jobs", type=int, default=2)
    check.add_argument("--family", choices=FAMILIES, action="append")
    report = subs.add_parser("report", help="Rebuild the evidence table from stored results")
    report.add_argument("--evidence", type=Path, required=True)
    base = subs.add_parser("baseline", help="Run Click's full upstream suite in the pinned Docker environment")
    official = subs.add_parser("harbor", help="Run official Harbor NOP and Oracle trials and inspect their raw verifier results")
    official.add_argument("--repeat", type=int, default=1)
    official.add_argument("--family", choices=FAMILIES, action="append")
    official.add_argument("--suite-jobs", type=int, default=0, help="Grade all tasks in one Harbor job per agent")
    handout = subs.add_parser("prepare", help="Export a solver's clean checkout and public requirements")
    handout.add_argument("--out", type=Path, required=True)
    external = subs.add_parser("assess", help="Preserve the first verdict on an externally supplied patch")
    external.add_argument("--patch", type=Path, required=True)
    external.add_argument("--author", required=True)
    external.add_argument("--basis", required=True, help="Pre-grading rationale or expected defect")
    external.add_argument("--expected", choices=["correct", "fault"], required=True)
    external.add_argument("--engine", choices=["native", "docker"], default="docker")
    for command in (official, base, handout, external):
        command.add_argument("--run", type=Path, required=True)
    for command in (handout, external):
        command.add_argument("--family", choices=FAMILIES, required=True)
    for command in (base, official, external):
        command.add_argument("--evidence", type=Path, required=True)
    calibration = subs.add_parser("calibrate", help="Replay injected weak and overstrict graders against measured controls")
    calibration.add_argument("--evidence", type=Path, required=True)
    compare = subs.add_parser("contrast", help="Execute one shared input against two generated versions of ordered-events")
    compare.add_argument("--variant", type=Path, required=True)
    for command in (calibration, compare):
        command.add_argument("--run", type=Path, required=True)
        command.add_argument("--out", type=Path, required=True)
    pipeline = subs.add_parser("pipeline", help="Generate, verify and report in one invocation")
    pipeline.add_argument("--repo", type=Path, required=True)
    pipeline.add_argument("--out", type=Path, required=True)
    pipeline.add_argument("--evidence", type=Path, required=True)
    pipeline.add_argument("--seed", type=int, default=0)
    pipeline.add_argument("--upstream-ref", default="origin/main")
    pipeline.add_argument("--engine", choices=["native", "docker"], default="docker")
    pipeline.add_argument("--repeat", type=int, default=2)
    pipeline.add_argument("--jobs", type=int, default=2)
    model = subs.add_parser("model-control", help="Request one blinded model-written patch from a public handoff")
    model.add_argument("--handoff", type=Path, required=True)
    model.add_argument("--also", type=Path, help="Second independent public handoff for a shared pair request")
    model.add_argument("--out", type=Path, required=True)
    model.add_argument("--model", required=True)
    model.add_argument("--kind", choices=["correct", "fault", "pair"], required=True)
    explain = subs.add_parser("witness", help="Replay one public rule and compare actual outputs with the contract")
    explain.add_argument("--run", type=Path, required=True)
    explain.add_argument("--family", choices=FAMILIES, required=True)
    explain.add_argument("--case", required=True)
    explain.add_argument("--control", choices=["nop", "reference", "alternate", "fault-a", "fault-b"], default="fault-a")
    explain.add_argument("--out", type=Path, required=True)
    decision = subs.add_parser("release-report", help="Combine verified Harbor, control, variant and external evidence")
    decision.add_argument("--run", type=Path, required=True)
    decision.add_argument("--evidence", type=Path, required=True)
    decision.add_argument("--out", type=Path, required=True)
    inspect = subs.add_parser("inspect-upstream", help="Measure neighboring Click behavior at both recorded revisions")
    for name in ("repo", "run", "out"):
        inspect.add_argument("--" + name, type=Path, required=True)
    fresh = subs.add_parser("challenge", help="Commit the generator, choose a fresh seed and validate its task")
    for name in ("repo", "run", "out"):
        fresh.add_argument("--" + name, type=Path, required=True)
    fresh.add_argument("--seed", type=int, help="Reviewer-selected odd seed; otherwise draw one after commitment")
    fresh.add_argument("--engine", choices=["docker", "native"], default="docker")
    args = parser.parse_args()
    try:
        if args.action == "generate":
            families = args.family or list(FAMILIES)
            if len(set(families)) != len(families):
                raise ValueError("Choose each task family once")
            if args.count is not None and not 1 <= args.count <= len(families):
                raise ValueError(f"Count must be between 1 and {len(families)} for the selected families")
            if not math.isfinite(args.budget) or args.budget < 0:
                raise ValueError("Generation budget must be a finite, nonnegative amount in USD")
            result = generate(args.repo, args.out, args.seed, families[:args.count], args.upstream_ref)
            for t in result["tasks"]:
                print(f"{t['family']:18} {t['feature_count']} feature probes  {t['package_digest'][:14]}")
        elif args.action == "pipeline":
            if args.evidence.exists() or args.evidence.resolve().is_relative_to(args.out.resolve()):
                raise ValueError("Choose a fresh evidence directory outside the package run")
            generate(args.repo, args.out, args.seed, list(FAMILIES), args.upstream_ref)
            if args.engine == "docker":
                admission = baseline(args.out, args.evidence / "baseline")
                if admission["status"] != "passed":
                    print("Baseline admission failed. Inspect " + str(args.evidence / "baseline/summary.json"),
                          file=sys.stderr)
                    return 1
            result = verify(args.out, args.evidence / "controls", args.engine, args.repeat, args.jobs)
            return 0 if result["status"] == "passed" else 1
        elif args.action == "verify":
            result = verify(args.run, args.evidence, args.engine, args.repeat, args.jobs, args.family)
            return 0 if result["status"] == "passed" else 1
        elif args.action == "report":
            write_report(args.evidence, read_json(args.evidence / "summary.json"))
            print((args.evidence / "report.md").read_text(encoding="utf-8"))
        elif args.action == "prepare":
            prepare(args.run, args.family, args.out)
            print(args.out.resolve())
        elif args.action == "contrast":
            return 0 if contrast(args.run, args.variant, args.out)["status"] == "passed" else 1
        elif args.action == "calibrate":
            calibrate(args.run, args.evidence, args.out)
            print(args.out / "calibration.json")
        elif args.action == "model-control":
            from .model_control import collect
            result = collect(args.handoff, args.out, args.model, args.kind, args.also)
            print(result.get("error", result["status"]))
            return 0 if result["status"] == "captured" else 1
        elif args.action == "witness":
            import json
            result = witness(args.run, args.family, args.case, args.control, args.out)
            print(json.dumps(result, indent=2))
            return 0 if all(result["runs"]["reference"].get("matches", [False])) else 1
        elif args.action == "release-report":
            from .decision import release_report
            result = release_report(args.run, args.evidence, args.out)
            print(result["status"])
            return 0 if result["status"] == "passed" else 1
        elif args.action == "inspect-upstream":
            from .inspect_upstream import inspect_upstream
            inspect_upstream(args.repo, args.run, args.out)
            print(args.out / "observations.json")
        elif args.action == "challenge":
            from .challenge import challenge
            result = challenge(args.repo, args.run, args.out, args.seed, args.engine)
            print("Seed", result["seed"], result["status"])
            return 0 if result["status"] == "passed" else 1
        else:
            if args.action == "baseline":
                result = baseline(args.run, args.evidence)
            elif args.action == "harbor":
                result = harbor(args.run, args.evidence, args.repeat, args.family, args.suite_jobs)
            else:
                result = assess(args.run, args.family, args.patch, args.evidence, args.expected,
                                args.author, args.basis, args.engine)
            print(result.get("error", result["status"]))
            return 0 if result["status"] in {"passed", "matched"} else 1
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        print(f"Factory: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
