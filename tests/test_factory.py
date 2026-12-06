from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from task_factory import BASE
from task_factory.cases import build_cases
from task_factory.contracts import FAMILIES, instruction, make_contract
from task_factory.generator import generate
from task_factory.replay import assess, frozen, harvest, prepare
from task_factory.storage import git, read_json, restore, tree_digest, write_json
from task_factory.verify import verify


ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "release"
GRADER = ROOT / "task_factory/templates/grade.py"


def test_normal_cli_lists_all_entry_points():
    result = subprocess.run([sys.executable, "-m", "task_factory", "--help"],
                            cwd=ROOT, text=True, capture_output=True)
    assert result.returncode == 0, result.stderr
    for action in ("pipeline", "verify", "harbor", "assess", "contrast", "calibrate", "model-control",
                   "challenge", "witness", "release-report"):
        assert action in result.stdout


def test_pipeline_stops_on_failed_full_baseline(tmp_path, monkeypatch):
    from task_factory import __main__ as cli
    calls = []
    monkeypatch.setattr(sys, "argv", ["factory", "pipeline", "--repo", str(tmp_path),
                                      "--out", str(tmp_path / "packages"), "--evidence", str(tmp_path / "proof")])
    monkeypatch.setattr(cli, "generate", lambda *args: calls.append("generate"))
    def reject(*args):
        calls.append("baseline")
        return {"status": "failed"}
    monkeypatch.setattr(cli, "baseline", reject)
    monkeypatch.setattr(cli, "verify", lambda *args: pytest.fail("Controls started after failed baseline"))
    assert cli.main() == 1
    assert calls == ["generate", "baseline"]


def test_official_nop_requires_passing_regressions(tmp_path):
    path = tmp_path / "trial" / "result.json"
    write_json(path.parent / "verifier/verdict.json", {"valid": True, "feature_pass": 0, "feature_total": 2,
               "regression_pass": 0, "regression_total": 1, "reward": 0.0})
    data = {"task_name": "alias-warning", "exception_info": None, "verifier_result": {"rewards": {"reward": 0}}}
    assert not harvest([(path, data)], "alias-warning", 0, tmp_path)["valid"]


def test_docker_build_failure_has_receipt_and_diagnostic(tmp_path, monkeypatch, capsys):
    import importlib
    verification = importlib.import_module("task_factory.verify")
    def failed_image(*args):
        raise RuntimeError("image unavailable")
    monkeypatch.setattr(verification, "docker_image", failed_image)
    path = tmp_path / "build-failed"
    result = verify(RUN, path, "docker", 1, 1, ["source-flags"])
    assert result["status"] == "unavailable"
    assert read_json(path / "summary.json") == result
    assert "image unavailable" in capsys.readouterr().err


def test_model_edits_cannot_write_outside_library(tmp_path):
    from task_factory.model_control import render_edits
    with pytest.raises(ValueError, match="Only Python source"):
        render_edits(tmp_path, [{"path": "../candidate.py", "before": "", "after": "pass"}])


def test_seed_selects_independent_policies_and_distinguishable_behavior():
    policies = {tuple(make_contract(f, seed)["variant"] for f in FAMILIES.values()) for seed in range(32)}
    assert len(policies) == 32
    family = FAMILIES["ordered-events"]
    snapshots = []
    for seed in (0, 1):
        c = make_contract(family, seed)
        example = next(case for case in build_cases(c) if case["id"] == "shared-input")
        snapshots.append(example["steps"][0])
        assert c["rules"][0] in instruction(c)
    assert snapshots[0]["argv"] == snapshots[1]["argv"]
    assert snapshots[0]["expect"] != snapshots[1]["expect"]


def test_repeated_build_from_shallow_pack_has_identical_task(tmp_path):
    task, _ = frozen(RUN, "source-flags")
    repo = tmp_path / "upstream"
    restore(repo, task / "environment/click.pack", BASE)
    out = tmp_path / "regenerated"
    command = [sys.executable, "-m", "task_factory", "generate", "--repo", str(repo), "--out", str(out),
               "--upstream-ref", BASE, "--baseline", BASE, "--count", "1", "--budget", "0"]
    refused = subprocess.run(command + ["--budget", "-1"], cwd=ROOT, capture_output=True, text=True)
    assert refused.returncode != 0 and not out.exists()
    subprocess.run(command, cwd=ROOT, check=True)
    build = read_json(out / "manifest.json")
    assert len(build["tasks"]) == 1 and build["generation_cost_usd"] == 0
    repeated_out = tmp_path / "repeated"
    repeated = generate(repo, repeated_out, 0, ["source-flags"], upstream_ref=BASE)
    assert build["tasks"] == repeated["tasks"]
    assert (out / "tasks/source-flags/tests/grade.py").read_bytes() == GRADER.read_bytes()
    assert git(repo, "status", "--porcelain") == b""
    with pytest.raises(ValueError, match="already exists"):
        generate(repo, out, 0, ["source-flags"], upstream_ref=BASE)


def test_handout_excludes_private_artifacts_and_known_patches(tmp_path):
    output = tmp_path / "solver"
    prepare(RUN, "source-flags", output)
    assert {f.name for f in output.iterdir()} == {"click", "receipt.json", "instruction.md"}
    assert git(output / "click", "rev-parse", "HEAD").decode().strip() == BASE
    assert not (output / "click/tests/fail_to_pass.json").exists()
    with pytest.raises(ValueError, match="built-in"):
        assess(RUN, "source-flags", RUN / "audit/source-flags/alternate.patch", tmp_path / "e",
               "correct", "test", "known control", "native")


def test_tampered_and_incomplete_runs_rejected(tmp_path):
    out = tmp_path / "run"
    key = "alias-warning"
    shutil.copytree(RUN / "tasks" / key, out / "tasks" / key)
    manifest = read_json(RUN / "manifest.json")
    write_json(out / "manifest.json", {**manifest, "status": "generating"})
    with pytest.raises(ValueError, match="completed generation"):
        verify(out, tmp_path / "e1", "native", 1, 1, [key])
    write_json(out / "manifest.json", manifest)
    (out / "tasks" / key / "instruction.md").write_text("Changed", encoding="utf-8")
    with pytest.raises(ValueError, match="Changed task package"):
        verify(out, tmp_path / "e2", "native", 1, 1, [key])


@pytest.mark.parametrize(("case", "expected_exit", "reward"), [
    ("assert False", 0, "0.0"), ("raise RuntimeError('infrastructure')", 2, None),
    ("pytest.skip('missing dependency')", 2, None), ("assert True", 0, "1.0"),
])
def test_grader_distinguishes_behavior_failure_from_invalid_trial(tmp_path, case, expected_exit, reward):
    task, _ = frozen(RUN, "source-flags")
    repo = tmp_path / "repo"
    restore(repo, task / "environment/click.pack", BASE)
    tests = tmp_path / "heldout"
    tests.mkdir()
    (tests / "test_one.py").write_text(f"import pytest\ndef test_probe():\n    {case}\n", encoding="utf-8")
    write_json(tests / "fail_to_pass.json", ["test_one.py::test_probe"])
    write_json(tests / "pass_to_pass.json", ["tests/test_parser.py::test_parser_default_prefixes"])
    out = tmp_path / "log"
    proc = subprocess.run([sys.executable, str(GRADER), "--repo", str(repo),
                           "--tests", str(tests), "--log-dir", str(out)], capture_output=True)
    assert proc.returncode == expected_exit, proc.stderr
    if reward is None:
        assert not (out / "reward.txt").exists()
    else:
        assert (out / "reward.txt").read_text().strip() == reward


@pytest.mark.parametrize("failure", ["assert old_api() == 2", "raise ValueError('regression')"])
def test_regression_failure_overrides_passing_feature(tmp_path, failure):
    task, _ = frozen(RUN, "source-flags")
    repo = tmp_path / "repo"
    restore(repo, task / "environment/click.pack", BASE)
    (repo / "src/click/broken_probe.py").write_text("def old_api():\n    return 1 + '1'\n", encoding="utf-8")
    (repo / "tests/test_control.py").write_text(
        f"from click.broken_probe import old_api\ndef test_old():\n    {failure}\n", encoding="utf-8")
    held = tmp_path / "held"
    held.mkdir()
    (held / "test_new.py").write_text("def test_new():\n    assert True\n", encoding="utf-8")
    write_json(held / "fail_to_pass.json", ["test_new.py::test_new"])
    write_json(held / "pass_to_pass.json", ["tests/test_control.py::test_old"])
    out = tmp_path / "logs"
    proc = subprocess.run([sys.executable, str(GRADER), "--repo", str(repo),
                           "--tests", str(held), "--log-dir", str(out)], capture_output=True)
    result = read_json(out / "verdict.json")
    assert proc.returncode == 0, result
    assert result["valid"] and result["feature_pass"] == 1 and result["regression_pass"] == 0
    assert result["reward"] == 0
    assert (out / "reward.txt").read_text(encoding="ascii").strip() == "0.0"
