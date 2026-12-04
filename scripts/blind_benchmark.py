"""Collect a capped series of one-shot responses before any external patches are graded."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from task_factory.model_control import collect
from task_factory.replay import prepare
from task_factory.storage import read_json, utc, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--handoffs", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--max-requests", type=int, required=True)
    parser.add_argument("--family", action="append")
    parser.add_argument("--kind", choices=["correct", "fault", "pair"], action="append")
    opts = parser.parse_args()
    if opts.max_requests < 1:
        parser.error("A positive request cap is required")
    families = [e["family"] for e in read_json(opts.run / "manifest.json")["tasks"]]
    selected = opts.family or families
    if set(selected) - set(families):
        parser.error("Unknown task family")
    opts.out.mkdir(parents=True, exist_ok=False)
    counter = {"requested_model": opts.model, "cap": opts.max_requests, "started": utc(), "calls": [], "status": "running"}
    journal = opts.out / "batch.json"
    write_json(journal, counter)
    for family in selected:
        handoff = opts.handoffs / family
        if not handoff.exists():
            prepare(opts.run, family, handoff)
        for kind in opts.kind or ("correct", "fault"):
            if len(counter["calls"]) == opts.max_requests:
                counter["status"] = "cap_reached"
                write_json(journal, counter)
                return 0
            row = {"family": family, "kind": kind, "status": "reserved"}
            counter["calls"].append(row)
            write_json(journal, counter)
            target = opts.out / family if kind == "pair" else opts.out / family / kind
            record = collect(handoff, target, opts.model, kind)
            row.update(status=record["status"], error=record.get("error"))
            write_json(journal, counter)
            print(f"{family} {kind}: {row['status']} {row['error'] or ''}", flush=True)
            if row["status"] == "unavailable":
                counter["status"] = "provider_unavailable"
                write_json(journal, counter)
                return 1
    counter["status"] = "finished"
    write_json(journal, counter)
    return 0


if __name__ == "__main__":
    sys.exit(main())
