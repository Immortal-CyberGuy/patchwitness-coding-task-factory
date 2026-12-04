"""Rebuild all five packages and compare every package/control hash with the release."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from task_factory.generator import generate
from task_factory.storage import read_json, write_json


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "run", "out", "evidence"):
        p.add_argument("--" + name, type=Path, required=True)
    a = p.parse_args()
    source = read_json(a.run / "manifest.json")
    observed = generate(a.repo, a.out, source["seed"], [e["family"] for e in source["tasks"]], source["upstream_screened"])
    rows = []
    for old, new in zip(source["tasks"], observed["tasks"], strict=True):
        rows.append({"family": old["family"], "original": old["package_digest"], "regenerated": new["package_digest"],
                     "identical": old["package_digest"] == new["package_digest"] and old["control_digests"] == new["control_digests"]})
    passed = source["generator_digest"] == observed["generator_digest"] and all(row["identical"] for row in rows)
    if a.evidence.exists():
        raise ValueError("Evidence path already exists")
    write_json(a.evidence, {"status": "passed" if passed else "failed", "seed": source["seed"],
               "generator_digest": observed["generator_digest"], "tasks": rows})
    print("Identical packages and controls:", sum(row["identical"] for row in rows), "/", len(rows))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
