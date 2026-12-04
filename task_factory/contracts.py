"""Compile five kinds of public API obligations into versioned task contracts."""
import hashlib
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Family:
    key: str
    title: str
    api: str
    policies: tuple[str, str]
    requirements: tuple[str, ...]
    demand: str
    source: str
    anchor: str
    regressions: tuple[str, ...]


FAMILIES = {
    item.key: item for item in (
        Family("source-flags", "Resolve exclusive flags by input source",
               "click.SourceAwareCommand, a click.Command subclass accepting exclusive_groups (a sequence of groups of registered boolean option names). Pass it as cls= in click.command.",
               ("Two distinct active flags at the strongest source cause a Click usage error (exit 2) before the command callback.",
                "On a tie at the strongest source, retain the first active name in the declared group and suppress the others."),
               ("Use Click's parameter source priority: command line, environment, default map, then declared defaults.",
                "Keep only the winning flag true. With no active group member, preserve the ordinary defaults. Unrelated flags retain their values.",
                "Repetition of one flag counts as one active choice. Resolve each group independently. Help must still exit successfully."),
               "https://github.com/pallets/click/issues/2342", "core.py", "iter_params_for_processing",
               ("test_options.py", "test_defaults.py")),
        Family("alias-warning", "Retire an option spelling without retiring its replacement",
               "click.AliasOption, an Option subclass accepting deprecated_aliases, a mapping from a registered long option spelling to its preferred spelling. Use it as cls= in click.option.",
               ("Warn once per retired spelling per invocation, even if the spelling occurs twice.",
                "Warn for every actual use of a retired spelling, including repeats in one invocation."),
               ("Both spellings parse normally, including --name=value. Write the retired and preferred spellings to stderr in a single warning line per reported use.",
                "Canonical spellings, environment values, ordinary defaults and spellings inside another option's value do not warn.",
                "Warning counts start fresh on every invocation. Only registered long option spellings are in scope."),
               "https://stackoverflow.com/questions/50366719", "parser.py", "_match_long_opt",
               ("test_options.py", "test_basic.py")),
        Family("ordered-events", "Retain interleaved edits in command-line order",
               "context_settings={'record_option_order': ('add', 'remove')} on a command enables ctx.option_history, a sequence of (canonical option name, string value) pairs.",
               ("Retain every occurrence, including adjacent identical name/value pairs.",
                "Collapse adjacent identical name/value pairs in the tracked history. Preserve non-adjacent duplicates."),
               ("Record explicitly supplied tracked repeatable string options in their original cross-option order, including --name=value and aliases.",
                "Ignore untracked options and values from defaults or environment variables. Preserve ordinary per-option callback tuples, including duplicates.",
                "Each invocation owns its history. Membership and command behavior do not depend on any previous invocation."),
               "https://stackoverflow.com/questions/65742330", "core.py", "param_order",
               ("test_options.py", "test_parser.py")),
        Family("batch-prompts", "Prevent automatic input reads in batch operations",
               "context_settings={'allow_option_prompts': False} disables automatic Click option prompts in that context. True opts back in.",
               ("An omitted policy inherits the parent's setting; an explicit child setting wins.",
                "An omitted policy defaults to True in each new context; a child must explicitly opt out to suppress its prompts."),
               ("In a disabled context explicit and environment values succeed. Use an available optional default immediately.",
                "A required prompted option with no usable value exits with status 2 before any read from stdin or command callback.",
                "A separate invocation with ordinary settings still prompts. Do not alter manual click.prompt() behavior."),
               "https://stackoverflow.com/questions/70994424", "core.py", "prompt_for_value",
               ("test_termui.py", "test_options.py")),
        Family("context-choices", "Use the same context for validation and completion",
               "click.ContextChoice(provider), a ParamType accepting a pure callable from current Click context to a finite sequence of case-sensitive strings. Read workspace from ctx.parent.params.",
               ("Complete only values starting with the case-sensitive incomplete text.",
                "Complete values containing the case-sensitive incomplete text anywhere in the string."),
               ("Accept only an exact member of the active provider result. An invalid value gives a Click usage error, exit status 2.",
                "An empty completion prefix returns exactly the choices for this context. Each suggested value parses in that context. Completion order is unspecified.",
                "Successive calls on one command object must reflect the current parent settings. The provider needs no filesystem, network or model access."),
               "https://github.com/pallets/click/issues/928", "types.py", "_normalized_mapping",
               ("test_types/test_Choice.py", "test_shell_completion.py")),
    )
}


def make_contract(family, seed):
    # Each bit chooses a semantic rule independently. Seed 1 changes the ordered
    # history rule while keeping the other four primary contracts fixed.
    axes = ("ordered-events", "source-flags", "alias-warning", "batch-prompts", "context-choices")
    policy = (seed >> axes.index(family.key)) & 1
    token = hashlib.sha256(f"{family.key}/{seed}".encode()).hexdigest()[:6]
    return {**asdict(family), "family": family.key, "seed": seed,
            "variant": policy, "example_value": "item-" + token, "contract_version": 1,
            "rules": [family.policies[policy], *family.requirements]}


def instruction(contract):
    event_rule = "one add" if contract["variant"] else "both adds"
    examples = {
        "source-flags": "For exclusive_groups=[('json', 'table')], an active JSON environment setting and --table yield json=False and table=True. Two explicit flags exercise rule 1.",
        "alias-warning": "With deprecated_aliases={'--old-output': '--output'}, --old-output=a still supplies a. --output=a and --label=--old-output each produce zero warning lines.",
        "ordered-events": f"For --add=x --add=x --remove=x, the history contains {event_rule} followed by the removal. For --add=x --remove=x --add=x all three operations remain.",
        "batch-prompts": "A batch child missing its required prompted --name exits 2 before any read. With --name Ada the callback receives Ada. A disabled optional prompt with default guest immediately supplies guest.",
        "context-choices": "For a provider returning ['html', 'md'] in docs and ['csv', 'json'] in data, data with prefix j suggests json. In data, --format html exits 2 before the callback.",
    }
    lines = [
        "# " + contract["title"], "",
        "Extend the existing Click library. Callers opt in using this public interface:", "",
        contract["api"], "", "## Required behavior", "",
        *[f"{n}. {rule}" for n, rule in enumerate(contract["rules"], 1)], "",
        "Preserve Click's existing API and default behavior for callers who do not opt in.",
        "Implement the observable behavior through Click's normal public command entry points.",
        "", "## Example", "", examples[contract["family"]],
    ]
    return "\n".join(lines) + "\n"
