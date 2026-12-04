import io
import json
import os

import click
from click.testing import CliRunner


class WatchedInput(io.BytesIO):
    def __init__(self, content):
        super().__init__(content.encode())
        self.was_read = False

    def read(self, size=-1):
        if size != 0:
            self.was_read = True
        return super().read(size)

    def read1(self, size=-1):
        if size != 0:
            self.was_read = True
        return super().read1(size)

    def readline(self, size=-1):
        if size != 0:
            self.was_read = True
        return super().readline(size)


def observe(steps):
    received = []
    commands = {}
    runner = CliRunner()
    for step in steps:
        policies = (step.get("root_policy", False), step.get("child_policy"))
        if policies not in commands:
            commands[policies] = application(received.append, *policies)
        command = commands[policies]
        received.clear()
        if "complete" in step:
            from click.shell_completion import ShellComplete
            workspace, prefix = step["complete"]
            args = ["--workspace", workspace, "export", "--format"]
            items = ShellComplete(command, {}, "tool", "_TOOL_COMPLETE").get_completions(args, prefix)
            yield {"exit": 0, "value": sorted(item.value for item in items)}
            continue
        stdin = WatchedInput(step.get("stdin", ""))
        env = {key: None for key in os.environ if key.startswith(("REPORT_", "PLAN_", "BATCH_"))}
        env.update(step.get("env", {}))
        result = runner.invoke(command, step["argv"], env=env, default_map=step.get("defaults"),
                               input=stdin, color=False, terminal_width=80)
        if result.exception and not isinstance(result.exception, SystemExit):
            raise result.exception
        warning_lines = [line for line in result.stderr.splitlines() if line.strip()]
        warning_names_correct = all("--old-output" in line and "--output" in line for line in warning_lines)
        yield {"exit": result.exit_code, "called": bool(received),
               "value": received[-1] if received else None, "read": stdin.was_read,
               "warnings": len(warning_lines), "warning_names_correct": warning_names_correct,
               "warning_on_stdout": "--old-output" in result.stdout or "--output" in result.stdout,
               "stderr": result.stderr}


def application(emit, root_policy, child_policy):
    @click.command(cls=click.SourceAwareCommand, exclusive_groups=[("json", "table"), ("loud", "quiet")])
    @click.option("--json", is_flag=True, envvar="REPORT_JSON")
    @click.option("--table", is_flag=True, envvar="REPORT_TABLE")
    @click.option("--loud", is_flag=True)
    @click.option("--quiet", is_flag=True, envvar="REPORT_QUIET")
    def report(json, table, loud, quiet):
        fmt = "+".join(name for name, active in [("json", json), ("table", table)] if active) or "text"
        emit(fmt + ("+loud" if loud else "") + ("+quiet" if quiet else ""))
    return report
