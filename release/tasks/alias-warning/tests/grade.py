"""Harbor's verifier and local replay share this exact entry point."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def worker(request_path, response_path):
    import pytest
    import click
    req = json.loads(request_path.read_text(encoding="utf-8"))
    repo = Path(req["repo"])
    if not Path(click.__file__).resolve().is_relative_to((repo / "src").resolve()):
        raise RuntimeError("Tests imported Click from a different checkout")
    targets = req["targets"]
    path_map = {str(Path(t["path"]).resolve()): t["file"] for t in targets}
    aliases, observations, errors = {}, {}, []

    class Results:
        def pytest_collection_finish(self, session):
            for item in session.items:
                label = path_map.get(str(item.path.resolve()))
                if label is None:
                    continue
                suffix = item.nodeid.partition("::")[2]
                aliases[item.nodeid] = label + "::" + suffix

        def pytest_collectreport(self, report):
            if report.failed:
                errors.append(str(report.longrepr))

        @pytest.hookimpl(hookwrapper=True)
        def pytest_runtest_makereport(self, item, call):
            outcome = yield
            report = outcome.get_result()
            key = aliases.get(item.nodeid, item.nodeid)
            if call.when == "call" or report.failed or report.skipped:
                entry = {"status": report.outcome, "phase": call.when}
                if call.excinfo:
                    entry["exception"] = call.excinfo.typename
                    frames = call.excinfo.traceback
                    entry["raised_in_click"] = bool(frames) and Path(frames[-1].path).resolve().is_relative_to(repo / "src" / "click")
                    entry["message"] = str(call.excinfo.value)[:1600]
                    entry["detail"] = str(report.longrepr)[-4500:]
                observations[key] = entry

    args = [str(t["path"]) + "::" + t["node"].partition("::")[2] for t in targets]
    code = pytest.main(["-q", "--tb=short", "--color=no", "-p", "no:cacheprovider", *args], plugins=[Results()])
    write(response_path, {"pytest_exit": int(code), "tests": observations, "collection_errors": errors})
    return 0


def grade(repo, tests, output):
    import tempfile
    repo, tests, output = repo.resolve(), tests.resolve(), output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    reward_file = output / "reward.txt"
    reward_file.unlink(missing_ok=True)
    feature = json.loads((tests / "fail_to_pass.json").read_text(encoding="utf-8"))
    regression = json.loads((tests / "pass_to_pass.json").read_text(encoding="utf-8"))
    expected = feature + regression
    if not feature or not regression or len(set(expected)) != len(expected):
        raise ValueError("Test manifests must be nonempty and disjoint")
    targets = []
    for node in expected:
        filename, sep, test_id = node.partition("::")
        base = tests if node in feature else repo
        target = (base / filename).resolve()
        if not sep or not test_id or not target.is_relative_to(base):
            raise ValueError("Invalid test node " + node)
        targets.append({"file": filename, "path": str(target), "node": node})
    with tempfile.TemporaryDirectory() as td:
        request = Path(td) / "request.json"
        response = Path(td) / "response.json"
        write(request, {"repo": str(repo), "targets": targets})
        env = {**os.environ, "PYTHONPATH": str(repo / "src"), "PYTHONIOENCODING": "utf-8",
               "PYTHONDONTWRITEBYTECODE": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"}
        env.pop("PYTEST_ADDOPTS", None)
        try:
            run = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(request), str(response)],
                                 cwd=repo, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 encoding="utf-8", errors="replace", timeout=180)
            (output / "pytest.log").write_text(run.stdout, encoding="utf-8")
            result = json.loads(response.read_text(encoding="utf-8")) if response.exists() else {}
        except subprocess.TimeoutExpired:
            result = {"infrastructure_error": "pytest exceeded 180 seconds"}
    records = result.get("tests", {})
    public_missing = {"AliasOption", "ContextChoice", "SourceAwareCommand"}
    setting_missing = {f"Context.__init__() got an unexpected keyword argument '{key}'"
                       for key in ("record_option_order", "allow_option_prompts")}
    def scorable_result(node, rec):
        # A completed regression test can fail outside Click and still earns zero.
        if node in regression or rec["status"] == "passed" or rec.get("exception") in {"AssertionError", "Failed"}:
            return True
        if rec.get("raised_in_click"):
            return True
        return ((rec.get("exception") == "AttributeError" and rec.get("message") in public_missing)
                or (rec.get("exception") == "TypeError" and rec.get("message") in setting_missing))

    valid = (result.get("pytest_exit") in (0, 1) and not result.get("collection_errors")
             and set(records) == set(expected) and all(
                 rec["phase"] == "call" and rec["status"] in {"passed", "failed"} and scorable_result(node, rec)
                 for node, rec in records.items()))
    f = sum(records.get(k, {}).get("status") == "passed" for k in feature)
    r = sum(records.get(k, {}).get("status") == "passed" for k in regression)
    reward = (f / len(feature) if r == len(regression) else 0.0) if valid else None
    summary = {"valid": valid, "reward": reward, "feature_pass": f, "feature_total": len(feature),
               "regression_pass": r, "regression_total": len(regression), **result}
    write(output / "verdict.json", summary)
    if valid:
        reward_file.write_text(str(reward) + "\n", encoding="ascii")
    return 0 if valid else 2


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--worker":
        sys.exit(worker(Path(sys.argv[2]), Path(sys.argv[3])))
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--tests", type=Path, required=True)
    parser.add_argument("--log-dir", type=Path, required=True)
    options = parser.parse_args()
    sys.exit(grade(options.repo, options.tests, options.log_dir))
