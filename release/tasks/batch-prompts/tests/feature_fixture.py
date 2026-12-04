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
    @click.group(context_settings={"allow_option_prompts": root_policy})
    def batch():
        pass
    settings = {} if child_policy is None else {"allow_option_prompts": child_policy}
    @batch.command(context_settings=settings)
    @click.option("--name", required=True, prompt=True, envvar="BATCH_NAME")
    def child(name):
        emit(name)
    @batch.command(context_settings=settings)
    @click.option("--name", prompt=True, default="guest")
    def optional(name):
        emit(name)
    @batch.command()
    def manual():
        emit(click.prompt("Name"))
    return batch
