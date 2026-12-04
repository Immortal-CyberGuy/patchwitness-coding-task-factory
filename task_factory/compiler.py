"""Translate a frozen contract into a unified patch against its exact Click sources."""
import difflib
from textwrap import dedent, indent


class SourceEdits:
    def __init__(self, original):
        self.original = original
        self.files = original.copy()

    def replace(self, name, anchor, replacement):
        source = self.files[name]
        if source.count(anchor) != 1:
            raise ValueError(f"Expected one source anchor in {name}: {anchor[:70]!r}")
        self.files[name] = source.replace(anchor, replacement, 1)

    def export(self, symbol, module, body):
        self.files[module + ".py"] = dedent(body).strip() + "\n"
        self.files["__init__.py"] += f"\nfrom .{module} import {symbol} as {symbol}\n"

    def diff(self):
        result = []
        for name, value in sorted(self.files.items()):
            old = self.original.get(name, "")
            if value == old:
                continue
            path = "src/click/" + name
            result.append(f"diff --git a/{path} b/{path}\n")
            if name not in self.original:
                result.append("new file mode 100644\n")
            result.extend(difflib.unified_diff(old.splitlines(True), value.splitlines(True),
                          fromfile="a/" + path if name in self.original else "/dev/null",
                          tofile="b/" + path, n=3))
        return "".join(result)


def source_flags(edit, variant, mode):
    if mode == "alternate":
        select = """
        for source in sorted({ctx.get_parameter_source(name) for name in active}):
            winners = [name for name in active if ctx.get_parameter_source(name) == source]
            if winners:
                break
        """
    else:
        select = """
        priority = min(ctx.get_parameter_source(name) for name in active)
        winners = [name for name in active if ctx.get_parameter_source(name) == priority]
        """
    if mode == "fault-a":
        select = "winners = active"
    if mode == "fault-b":
        select = "winners = active[-1:]"
    tie = "" if variant else 'if len(winners) > 1:\n    ctx.fail("Conflicting options: " + ", ".join(winners))\n'
    body = (
        'from .core import Command\n\n\nclass SourceAwareCommand(Command):\n'
        '    def __init__(self, *args, exclusive_groups=(), **kwargs):\n'
        '        super().__init__(*args, **kwargs)\n'
        '        self.exclusive_groups = tuple(tuple(group) for group in exclusive_groups)\n\n'
        '    def parse_args(self, ctx, args):\n'
        '        remaining = super().parse_args(ctx, args)\n'
        '        if ctx.resilient_parsing:\n            return remaining\n'
        '        for group in self.exclusive_groups:\n'
        '            active = [name for name in group if ctx.params.get(name) is True]\n'
        '            if not active:\n                continue\n'
        + indent(dedent(select).strip() + "\n" + tie, "            ")
        + '\n            for name in active:\n                ctx.params[name] = name == winners[0]\n'
        '        return remaining\n'
    )
    edit.export("SourceAwareCommand", "source_aware", body)


def alias_warning(edit, variant, mode):
    anchor = "        option.process(value, state)\n\n    def _match_short_opt"
    hook = """        if self.ctx is not None and not self.ctx.resilient_parsing:
            notify = getattr(option.obj, "_notify_alias_use", None)
            if notify is not None:
                notify(self.ctx, opt)
"""
    edit.replace("parser.py", anchor, hook + anchor)
    prefix = '''
from .core import Option
from .utils import echo


class AliasOption(Option):
    def __init__(self, *args, deprecated_aliases=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.deprecated_aliases = dict(deprecated_aliases or {})

    def _notify_alias_use(self, ctx, spelling):
        replacement = self.deprecated_aliases.get(spelling)
        if replacement is None:
            return
'''
    if mode == "fault-a":
        prefix = prefix.replace("self.deprecated_aliases.get(spelling)", "next(iter(self.deprecated_aliases.values()), None)")
    once = not variant
    if mode == "fault-b":
        once = not once
    if once:
        if mode == "alternate":
            prefix += '''        marker = (self, spelling)
        emitted = vars(ctx).setdefault("_alias_messages", {})
        if emitted.get(marker):
            return
        emitted[marker] = True
'''
        else:
            prefix += '''        seen = vars(ctx).setdefault("_retired_spellings", set())
        if spelling in seen:
            return
        seen.add(spelling)
'''
    prefix += '        echo(f"{spelling} is deprecated. Use {replacement}.", err=True)\n'
    edit.export("AliasOption", "alias_option", prefix)


def context_setting(edit, signature, assignment):
    anchor = "        show_default: bool | None = None,\n    ) -> None:\n        #: the parent context"
    edit.replace("core.py", anchor, anchor.replace("    ) -> None:", signature + "\n    ) -> None:"))
    anchor = "        self.parent = parent\n"
    edit.replace("core.py", anchor, anchor + indent(assignment.strip() + "\n", "        "))


def ordered_events(edit, variant, mode):
    context_setting(edit, "        record_option_order: cabc.Sequence[str] = (),",
                    "self.record_option_order = frozenset(record_option_order)\nself.option_history = []")
    anchor = "        opts, args, param_order = parser.parse_args(args=args)\n"
    if mode == "alternate":
        body = '''
positions = {}
for param in param_order:
    if param.name in ctx.record_option_order:
        index = positions.get(param.name, 0)
        entry = (param.name, opts[param.name][index])
        positions[param.name] = index + 1
        ctx.option_history.append(entry)
'''
    else:
        body = '''
streams = {name: iter(opts.get(name, ())) for name in ctx.record_option_order}
for param in param_order:
    if param.name in streams:
        entry = (param.name, next(streams[param.name]))
        ctx.option_history.append(entry)
'''
    if mode == "fault-a":
        body = body.replace("in param_order:", "in sorted(param_order, key=lambda p: p.name or ''):")
    collapse = bool(variant)
    if mode == "fault-b":
        collapse = not collapse
    if collapse:
        body = body.replace("        ctx.option_history.append(entry)",
                            "        if not ctx.option_history or ctx.option_history[-1] != entry:\n            ctx.option_history.append(entry)")
    edit.replace("core.py", anchor, anchor + indent("if ctx.record_option_order:\n" + indent(body.strip() + "\n", "    "), "        "))


def batch_prompts(edit, variant, mode):
    inherited = "parent.allow_option_prompts if parent else True" if not variant else "True"
    if mode == "fault-a":
        inherited = "True" if not variant else "parent.allow_option_prompts if parent else True"
    context_setting(edit, "        allow_option_prompts: bool | None = None,",
                    f"self.allow_option_prompts = ({inherited}) if allow_option_prompts is None else allow_option_prompts")
    if mode == "alternate":
        anchor = "        assert self.prompt is not None\n\n        # Calculate the default"
        insert = '''        if not ctx.allow_option_prompts:
            default = self.get_default(ctx)
            if self.required and (default is UNSET or default is None):
                raise MissingParameter(ctx=ctx, param=self)
            return default

'''
        edit.replace("core.py", anchor, insert + anchor)
        return
    anchor = "        if value is FLAG_NEEDS_VALUE:\n            # If the option allows"
    edit.replace("core.py", anchor, "        if value is FLAG_NEEDS_VALUE and not ctx.allow_option_prompts and self.prompt:\n"
                 "            raise MissingParameter(ctx=ctx, param=self)\n\n" + anchor)
    anchor = "            and (self.required or self.prompt_required)\n            and not ctx.resilient_parsing"
    guard = "ctx.allow_option_prompts" if mode != "fault-b" else "(ctx.allow_option_prompts or not self.required)"
    edit.replace("core.py", anchor, anchor + f"\n            and {guard}")


def context_choices(edit, variant, mode):
    matches = "incomplete in item" if variant else "item.startswith(incomplete)"
    if mode == "fault-b":
        matches = "True"
    body = '''
from .types import ParamType
from .shell_completion import CompletionItem


class ContextChoice(ParamType):
    name = "choice"

    def __init__(self, provider):
        self.provider = provider

    def convert(self, value, param, ctx):
        CONVERT

    def shell_complete(self, ctx, param, incomplete):
        return [CompletionItem(item) for item in self.provider(ctx) if MATCH]
'''.replace("MATCH", matches)
    conversion = ('for item in self.provider(ctx):\n            if value == item:\n                return item\n'
                  '        self.fail(f"Unsupported value: {value}", param, ctx)')
    if mode == "alternate":
        conversion = ('if value in tuple(self.provider(ctx)):\n            return value\n'
                      '        self.fail(f"Unsupported value: {value}", param, ctx)')
    elif mode == "fault-a":
        conversion = "return value"
    body = body.replace("CONVERT", conversion)
    edit.export("ContextChoice", "context_choice", body)


COMPILERS = {"source-flags": source_flags, "alias-warning": alias_warning,
             "ordered-events": ordered_events, "batch-prompts": batch_prompts,
             "context-choices": context_choices}


def compile_patch(sources, contract, mode):
    if mode not in {"reference", "alternate", "fault-a", "fault-b"}:
        raise ValueError(f"Unknown implementation mode: {mode}")
    edit = SourceEdits(sources)
    COMPILERS[contract["family"]](edit, contract["variant"], mode)
    return edit.diff()
