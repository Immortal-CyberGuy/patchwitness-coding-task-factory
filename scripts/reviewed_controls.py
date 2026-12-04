"""Reproduce local integration repairs from retained model responses, without inference."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from task_factory.model_control import render_edits
from task_factory.replay import frozen
from task_factory.storage import git, put, read_json, sha_file, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("run", "captures", "repo", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    from task_factory import BASE
    if git(args.repo, "rev-parse", "HEAD").decode().strip() != BASE or git(args.repo, "status", "--porcelain").strip():
        raise ValueError("Use the clean baseline checkout")
    args.out.mkdir(parents=True, exist_ok=False)
    reviews = []
    for family in ("alias-warning", "ordered-events"):
        _, entry = frozen(args.run, family)
        final = args.captures / "model-final" / family / "response.json"
        answer = read_json(final)
        sources = {final.relative_to(args.captures).as_posix(): sha_file(final)}
        if family == "alias-warning":
            earlier = args.captures / "model-pairs" / family / "response.json"
            other = read_json(earlier)
            sources[earlier.relative_to(args.captures).as_posix()] = sha_file(earlier)
            edits = [e for e in answer["edits"] if e["path"] != "src/click/parser.py"]
            edits.extend(e for e in other["edits"] if e["path"] == "src/click/parser.py")
            mutation = other["mutation"]
            repair = ("Integrated the separately returned new-module export and the earlier context-local "
                      "warning hook. Both code fragments and the repeated-warning mutation are verbatim model edits.")
            reasons = ("The matched spelling is recorded on the current context and resets with the next invocation.",
                       "The held-back model mutation bypasses deduplication and warns twice on repeated old spellings.")
        else:
            edits = [{**e, "after": e["after"].replace("opt_obj.dest", "opt_obj.name")} for e in answer["edits"]]
            change, = answer["mutation"]
            before = change["before"].strip()
            source = next(e["after"] for e in edits if before in e["after"])
            line, = [line for line in source.splitlines() if line.strip() == before]
            indent = line[:len(line) - len(line.lstrip())]
            block = change["after"].splitlines()
            mutation = [{**change, "before": line, "after": indent + block[0].strip() + "\n" + indent + "    " + block[1].strip()}]
            repair = ("Replaced the model's parser-wrapper attribute dest with Parameter.name on param_order "
                      "items. Reindented its supplied mutation to match the actual occurrence-recording block. "
                      "Its index-based reconstruction and proposed defect were preserved.")
            reasons = ("The model's occurrence indices recover separate parsed values for each named option in parse order.",
                       "The model's membership check drops repeated operations, including non-adjacent ones.")
        for role, change_set, reason in zip(("correct", "fault"), (edits, edits + mutation), reasons, strict=True):
            folder = args.out / family / role
            patch = folder / "candidate.patch"
            put(patch, render_edits(args.repo, change_set))
            write_json(folder / "capture.json", {"family": family, "expected": role, "status": "captured",
                       "model_version": "Gemini response with Team Maggi integration repair",
                       "package_digest": entry["package_digest"], "patch_digest": sha_file(patch),
                       "unmodified_model_output": False, "new_model_requests": 0,
                       "sources": sources, "repair": repair, "rationale": reason})
            reviews.append({"family": family, "role": role, "expected": role, "sha256": sha_file(patch),
                            "basis": reason})
    write_json(args.out / "integration-reviews.json", reviews)


if __name__ == "__main__":
    main()
