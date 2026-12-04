"""Replay reviewed model patches in fresh offline containers and retain each original verdict."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from task_factory.replay import assess, frozen
from task_factory.storage import read_json, sha_file, tree_digest, write_json
from task_factory.verify import docker_image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("run", "reviews", "captures", "evidence"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--previous-run", type=Path, action="append", default=[],
                        help="Earlier frozen portfolio supplied to the solver; repeat for multiple revisions")
    parser.add_argument("--regrade", action="store_true",
                        help="Explicitly re-assess existing patches after a verifier correction, retaining original provenance")
    args = parser.parse_args()
    rows = []
    images = {}
    for review in read_json(args.reviews):
        path = (args.captures / review.get("path", review["family"] + "/" + review["role"])).resolve()
        if not path.is_relative_to(args.captures.resolve()):
            raise ValueError("Capture is outside the requested store")
        capture = read_json(path / "capture.json")
        patch = path / "candidate.patch"
        if capture["status"] != "captured" or sha_file(patch) != review["sha256"] or capture["patch_digest"] != review["sha256"]:
            raise ValueError(f"Review does not identify this captured patch: {path}")
        current, entry = frozen(args.run, review["family"])
        if capture["package_digest"] != entry["package_digest"]:
            originals = [frozen(path, review["family"]) for path in args.previous_run]
            original = next((p for p, e in originals if e["package_digest"] == capture["package_digest"]), None)
            if original is None or any(sha_file(original / f) != sha_file(current / f)
                                       for f in ("instruction.md", "environment/click.pack")):
                raise ValueError("The recorded original solver inputs do not match this task")
            if not args.regrade and (tree_digest(original / "tests") != tree_digest(current / "tests")
                    or sha_file(original / "solution/reference.patch") != sha_file(current / "solution/reference.patch")):
                raise ValueError("Grader or reference changed. Explicitly opt in to historical regrading.")
        receipt = args.evidence / review["family"] / entry["package_digest"] / review["sha256"] / "assessment.json"
        if receipt.is_file():
            verdict = read_json(receipt)
        else:
            image_key = tree_digest(current / "environment")
            if image_key not in images:
                images[image_key] = docker_image(current, args.evidence / "images" / (image_key + ".log"))
            verdict = assess(args.run, review["family"], patch, args.evidence, review["expected"],
                             capture["model_version"], review["basis"], "docker", image_id=images[image_key])
        rows.append({"family": review["family"], "role": review["role"], "expected": review["expected"],
                     "capture": path.relative_to(args.captures.resolve()).as_posix(),
                     "capture_package_digest": capture["package_digest"], "release_package_digest": entry["package_digest"],
                     "regraded_after_revision": args.regrade and capture["package_digest"] != entry["package_digest"],
                     "status": verdict["status"], "reward": verdict.get("reward"),
                     "receipt": receipt.relative_to(args.evidence).as_posix()})
        print(rows[-1], flush=True)
    write_json(args.evidence / (args.reviews.stem + "-results.json"), rows)
    return 0 if all(r["status"] == "matched" for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
