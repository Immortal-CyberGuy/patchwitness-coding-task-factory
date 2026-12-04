# Retire an option spelling without retiring its replacement

Extend the existing Click library. Callers opt in using this public interface:

click.AliasOption, an Option subclass accepting deprecated_aliases, a mapping from a registered long option spelling to its preferred spelling. Use it as cls= in click.option.

## Required behavior

1. Warn once per retired spelling per invocation, even if the spelling occurs twice.
2. Both spellings parse normally, including --name=value. Write the retired and preferred spellings to stderr in a single warning line per reported use.
3. Canonical spellings, environment values, ordinary defaults and spellings inside another option's value do not warn.
4. Warning counts start fresh on every invocation. Only registered long option spellings are in scope.

Preserve Click's existing API and default behavior for callers who do not opt in.
Implement the observable behavior through Click's normal public command entry points.

## Example

With deprecated_aliases={'--old-output': '--output'}, --old-output=a still supplies a. --output=a and --label=--old-output each produce zero warning lines.
