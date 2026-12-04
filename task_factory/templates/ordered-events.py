def application(emit, root_policy, child_policy):
    @click.command(context_settings={"record_option_order": ("add", "remove")})
    @click.option("--add", "--append", multiple=True, envvar="PLAN_ADD")
    @click.option("--remove", multiple=True)
    @click.option("--label")
    @click.pass_context
    def plan(ctx, add, remove, label):
        emit({"events": [list(event) for event in ctx.option_history], "add": list(add), "remove": list(remove)})
    return plan
