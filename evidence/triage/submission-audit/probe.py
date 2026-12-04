from pathlib import Path
import json
import os
import sys
import tempfile
import subprocess
sys.path.insert(0,str(Path.cwd()))
from task_factory import BASE
from task_factory.storage import git, restore
from task_factory.replay import frozen

folder, _ = frozen(Path("release"), "context-choices")
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
    root = Path(temp) / "repo"
    restore(root, folder / "environment/click.pack", BASE)
    git(root, "apply", "-", data=(folder / "solution/reference.patch").read_bytes())
    result = subprocess.check_output([sys.executable, "-c",
        "import click; from click.testing import CliRunner; "
        "cmd=click.Command('demo',callback=click.echo,context_settings={'token_normalize_func': str.lower},"
        "params=[click.Option(['--message'],type=click.ContextChoice(lambda ctx:['html']))]);"
        "r=CliRunner().invoke(cmd,['--message','HTML']); print(r.exit_code,repr(r.stdout))"], cwd=root,
        env={**os.environ, "PYTHONPATH": str(root/"src")}, text=True)
    # This ordinary command must reject uppercase before evaluating the callback.
    print("Case-sensitive uppercase input under token normalization:",result.strip())
    (root/"src/click/broken_probe.py").write_text("def value():\n    return 1 + '1'\n",encoding="utf-8")
    (root/"tests/test_archive_reg.py").write_text("from click.broken_probe import value\ndef test_preserved():\n    assert value() == 2\n")
    cases = Path(temp)/"tests"
    cases.mkdir()
    (cases/"test_new.py").write_text("def test_ok():\n    assert True\n")
    (cases/"fail_to_pass.json").write_text('["test_new.py::test_ok"]')
    (cases/"pass_to_pass.json").write_text('["tests/test_archive_reg.py::test_preserved"]')
    out = Path(temp)/"out"
    subprocess.run([sys.executable,str(folder/"tests/grade.py"),"--repo",str(root),"--tests",str(cases),"--log-dir",str(out)])
    verdict=json.loads((out/"verdict.json").read_text())
    print("Candidate-side regression:", {k:verdict[k] for k in ("valid","reward","feature_pass","regression_pass")})
