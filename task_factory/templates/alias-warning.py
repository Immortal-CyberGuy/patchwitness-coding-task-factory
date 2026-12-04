def application(emit, root_policy, child_policy):
    @click.command()
    @click.option("--output", "--old-output", cls=click.AliasOption,
                  deprecated_aliases={"--old-output": "--output"}, default="default", envvar="REPORT_OUTPUT")
    @click.option("--label")
    def report(output, label):
        emit(output)
    return report
