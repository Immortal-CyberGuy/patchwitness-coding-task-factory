"""Behavior tables compiled independently of the Python patch emitters."""
from itertools import permutations


def build_cases(contract):
    family, variant = contract["family"], contract["variant"]
    item = contract["example_value"]
    cases = []

    def case(name, rule, *steps):
        cases.append({"id": name, "rule": rule, "steps": list(steps)})

    def cli(args=(), expect=None, **config):
        return {"argv": list(args), **config, "expect": expect or {"exit": 0}}

    def output(value):
        return {"exit": 0, "value": value}

    if family == "source-flags":
        case("ordinary", 3, cli(expect=output("text")), cli(["--json"], output("json")))
        case("env-vs-cli", 2, cli(["--table"], output("table"), env={"REPORT_JSON": "1"}))
        case("default-vs-env", 2, cli(expect=output("json"), env={"REPORT_JSON": "1"}, defaults={"table": True}))
        for n, args in enumerate(permutations(["--json", "--table"])):
            wanted = output("json") if variant else {"exit": 2, "called": False}
            case(f"tie-order-{n}", 1, cli(args, wanted))
        case("same-flag", 4, cli(["--table", "--table"], output("table")))
        case("env-tie", 1, cli(expect=output("json") if variant else {"exit": 2, "called": False},
                              env={"REPORT_JSON": "1", "REPORT_TABLE": "1"}))
        case("multiple-groups", 4, cli(["--table", "--loud"], output("table+loud"), env={"REPORT_JSON": "1", "REPORT_QUIET": "1"}))
        case("help", 4, cli(["--help"], {"exit": 0, "called": False}))

    elif family == "alias-warning":
        def alias(args, val, count, **kw):
            return cli(args, {**output(val), "warnings": count, "warning_names_correct": True,
                              "warning_on_stdout": False}, **kw)
        case("old-and-new", 2, alias(["--old-output", item], item, 1), alias(["--output", item], item, 0))
        case("once-or-every-use", 1, alias(["--old-output=a", "--old-output=b"], "b", 2 if variant else 1))
        case("value-is-not-option", 3, alias(["--label=--old-output"], "default", 0))
        case("fresh-invocation", 4, alias(["--old-output=x"], "x", 1), alias(["--old-output=y"], "y", 1))
        case("env-and-default", 3, alias([], "default", 0), alias([], "env", 0, env={"REPORT_OUTPUT": "env"}))
        case("mixed-spellings", 2, alias(["--old-output=a", "--output=b"], "b", 1))

    elif family == "ordered-events":
        def ordered(operations, *, env=None):
            args, history, groups = [], [], {"add": [], "remove": []}
            for name, value, spelling in operations:
                args.append(spelling + "=" + value)
                groups[name].append(value)
                if not variant or not history or history[-1] != [name, value]:
                    history.append([name, value])
            if env and not groups["add"]:
                groups["add"] = env["PLAN_ADD"].split()
            return cli(args, output({"events": history, **groups}), env=env or {})
        a = ("add", item, "--add")
        r = ("remove", item, "--remove")
        case("interleaved", 2, ordered([a, r, a]), ordered([a, a, r]))
        case("adjacent-identical", 1, ordered([a, a, ("add", "b", "--append")]))
        case("nonadjacent-identical", 1, ordered([r, a, r]))
        case("shared-input", 1, ordered([("add", "x", "--add"), ("add", "x", "--add"),
                                        ("remove", "x", "--remove")]))
        case("alias-and-literal", 2, ordered([("add", "--remove", "--append"), r]))
        case("environment-is-not-event", 3, ordered([r], env={"PLAN_ADD": "one two"}))
        case("fresh-history", 4, ordered([a]), ordered([r]), ordered([]))
        case("ignore-untracked", 3, cli(["--label=--remove", "--add=a"], output({"events": [["add", "a"]], "add": ["a"], "remove": []})))

    elif family == "batch-prompts":
        def batch(args, wanted, reads, **kwargs):
            return cli(args, {**wanted, "read": reads}, **kwargs)
        success = output("abc")
        missing = {"exit": 2, "called": False}
        case("explicit", 2, batch(["child", "--name", "abc"], success, False))
        case("env", 2, batch(["child"], success, False, env={"BATCH_NAME":"abc"}))
        case("required-no-input", 3, batch(["child"], missing, False, child_policy=False))
        case("inherited", 1, batch(["child"], success if variant else missing, bool(variant), stdin="abc\n"))
        case("default-no-input", 2, batch(["optional"], output("guest"), False, child_policy=False))
        case("independent-context", 4, batch(["child"], missing, False, child_policy=False),
             batch(["child"], success, True, stdin="abc\n", root_policy=True))
        case("explicit-child-override", 1, batch(["child"], success, True, stdin="abc\n", child_policy=True))
        case("manual-prompt", 4, batch(["manual"], output("abc"), True, stdin="abc\n"))

    elif family == "context-choices":
        domains = {"docs": ["html", "md"], "data": ["csv", "json"]}
        def complete(workspace, prefix):
            choices = domains[workspace]
            result = [x for x in choices if (prefix in x if variant else x.startswith(prefix))]
            return {"complete": [workspace, prefix], "expect": output(sorted(result))}
        def run(workspace, val, valid):
            return cli(["--workspace", workspace, "export", "--format", val],
                       output(val) if valid else {"exit": 2, "called": False})
        case("current-workspace", 2, run("docs", "html", True), run("data", "html", False))
        case("suggested-values-parse", 3, *[step for key, vals in domains.items() for step in
             [complete(key, ""), *[run(key, val, True) for val in vals]]])
        case("prefix-rule", 1, complete("docs", "m"), complete("data", "j"), complete("data", "s"))
        case("case-sensitive", 1, complete("docs", "H"), run("docs", "HTML", False))
        case("context-switch", 4, complete("docs", ""), complete("data", ""), complete("docs", ""))
        case("unknown", 2, run("data", item, False), complete("docs", item))
    return cases
