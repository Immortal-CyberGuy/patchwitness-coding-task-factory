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
