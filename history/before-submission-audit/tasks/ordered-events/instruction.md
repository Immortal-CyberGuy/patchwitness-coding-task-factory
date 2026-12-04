# Retain interleaved edits in command-line order

Extend the existing Click library. Callers opt in using this public interface:

context_settings={'record_option_order': ('add', 'remove')} on a command enables ctx.option_history, a sequence of (canonical option name, string value) pairs.

## Required behavior

1. Retain every occurrence, including adjacent identical name/value pairs.
2. Record explicitly supplied tracked repeatable string options in their original cross-option order, including --name=value and aliases.
3. Ignore untracked options and values from defaults or environment variables. Preserve ordinary per-option callback tuples, including duplicates.
4. Each invocation owns its history. Membership and command behavior do not depend on any previous invocation.

Preserve Click's existing API and default behavior for callers who do not opt in.
Implement the observable behavior through Click's normal public command entry points.

## Example

For --add=x --add=x --remove=x, the history contains both adds followed by the removal. For --add=x --remove=x --add=x all three operations remain.
