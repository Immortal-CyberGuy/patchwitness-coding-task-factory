
import json, click
from click.testing import CliRunner

@click.command()
@click.option("--label", multiple=True)
@click.option("--loud", is_flag=True)
def ordinary(label, loud):
    click.echo(json.dumps([list(label), loud]))

runner = CliRunner()
for args in ([], ["--label=--loud", "--label=b", "--loud"]):
    r = runner.invoke(ordinary, args, color=False, terminal_width=80)
    print(json.dumps([r.exit_code, r.stdout, r.stderr]))
