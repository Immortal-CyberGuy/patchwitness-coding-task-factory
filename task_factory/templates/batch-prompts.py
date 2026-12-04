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
