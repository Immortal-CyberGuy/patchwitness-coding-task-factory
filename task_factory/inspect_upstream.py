"""Exercise the nearest existing public behavior on the screened upstream revisions."""
import json
import os
from pathlib import Path
import sys
import tempfile

from .storage import pack_revision, read_json, restore, utc, write_json
from .verify import checked_run


PROBE = '''
import json
import click
from click.testing import CliRunner
from click.shell_completion import ShellComplete
runner = CliRunner()
results = {}

@click.command()
@click.option("--json", "as_json", envvar="REPORT_JSON", is_flag=True)
@click.option("--table", is_flag=True)
def report(as_json, table):
    click.echo(str((as_json, table)))

mixed = runner.invoke(report, ["--table"], env={"REPORT_JSON": "1"})
tied = runner.invoke(report, ["--table", "--json"])
results["source-flags"] = {"env_plus_cli": [mixed.exit_code, mixed.stdout.strip()],
                           "two_explicit": [tied.exit_code, tied.stdout.strip()]}

@click.command()
@click.option("--output", "--old-output", deprecated=True)
def export(output):
    click.echo(output)

results["alias-warning"] = {name: runner.invoke(export, [name, "x"]).stderr
                            for name in ("--output", "--old-output")}

@click.command()
@click.option("--add", multiple=True)
@click.option("--remove", multiple=True)
def plan(add, remove):
    click.echo(json.dumps([add, remove]))

results["ordered-events"] = [json.loads(runner.invoke(plan, argv).stdout) for argv in (
    ["--add=x", "--remove=x", "--add=x"], ["--add=x", "--add=x", "--remove=x"])]

@click.group()
def batch():
    pass

@batch.command()
@click.option("--name", required=True, prompt=True)
def child(name):
    click.echo(name)

prompted = runner.invoke(batch, ["child"], input="Ada\\n")
results["batch-prompts"] = {"exit": prompted.exit_code, "interactive_output": prompted.stdout}

@click.group()
@click.option("--workspace")
def tool(workspace):
    pass

@tool.command()
@click.option("--format", "fmt", type=click.Choice(["csv","html","json","md"]))
def build(fmt):
    click.echo(fmt)

args = ["--workspace", "data", "build", "--format"]
completions = ShellComplete(tool, {}, "tool", "_TOOL_COMPLETE").get_completions(args, "")
result = runner.invoke(tool, args + ["html"])
results["context-choices"] = {"static_union": sorted(c.value for c in completions),
                             "html_in_data": [result.exit_code, result.stdout.strip()]}
print(json.dumps(results))
'''


def inspect_upstream(repo, run, out):
    manifest = read_json(run / "manifest.json")
    out.mkdir(parents=True, exist_ok=False)
    report = {"created_at": utc(), "scope": "Nearest built-in public fixtures; custom Click extensions may implement similar behavior.",
              "revisions": {}}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        for origin, sha in (("baseline", manifest["base_commit"]), ("screened_upstream", manifest["upstream_screened"])):
            root = Path(temp) / origin
            pack = root.with_suffix(".pack")
            pack.write_bytes(pack_revision(repo, sha))
            restore(root, pack, sha)
            env = {**os.environ, "PYTHONPATH": str(root / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
            observed = json.loads(checked_run([sys.executable, "-c", PROBE], root, env))
            report["revisions"][origin] = {"commit": sha, "observations": observed}
    write_json(out / "observations.json", report)
    return report
