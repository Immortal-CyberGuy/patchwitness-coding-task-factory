def application(emit, root_policy, child_policy):
    domains = {"docs": ["html", "md"], "data": ["csv", "json"]}
    @click.group(context_settings={"token_normalize_func": str.lower})
    @click.option("--workspace", required=True)
    def tool(workspace):
        pass
    @tool.command()
    @click.option("--format", "fmt", required=True, type=click.ContextChoice(lambda ctx: domains[ctx.parent.params["workspace"]]))
    def export(fmt):
        emit(fmt)
    return tool
