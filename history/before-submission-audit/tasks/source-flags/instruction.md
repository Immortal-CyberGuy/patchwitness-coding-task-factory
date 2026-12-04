# Resolve exclusive flags by input source

Extend the existing Click library. Callers opt in using this public interface:

click.SourceAwareCommand, a click.Command subclass accepting exclusive_groups (a sequence of groups of registered boolean option names). Pass it as cls= in click.command.

## Required behavior

1. Two distinct active flags at the strongest source cause a Click usage error (exit 2) before the command callback.
2. Use Click's parameter source priority: command line, environment, default map, then declared defaults.
3. Keep only the winning flag true. With no active group member, preserve the ordinary defaults. Unrelated flags retain their values.
4. Repetition of one flag counts as one active choice. Resolve each group independently. Help must still exit successfully.

Preserve Click's existing API and default behavior for callers who do not opt in.
Implement the observable behavior through Click's normal public command entry points.

## Example

For exclusive_groups=[('json', 'table')], an active JSON environment setting and --table yield json=False and table=True. Two explicit flags exercise rule 1.
