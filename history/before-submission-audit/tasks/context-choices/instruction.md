# Use the same context for validation and completion

Extend the existing Click library. Callers opt in using this public interface:

click.ContextChoice(provider), a ParamType accepting a pure callable from current Click context to a finite sequence of case-sensitive strings. Read workspace from ctx.parent.params.

## Required behavior

1. Complete only values starting with the case-sensitive incomplete text.
2. Accept only an exact member of the active provider result. An invalid value gives a Click usage error, exit status 2.
3. An empty completion prefix returns exactly the choices for this context. Each suggested value parses in that context. Completion order is unspecified.
4. Successive calls on one command object must reflect the current parent settings. The provider needs no filesystem, network or model access.

Preserve Click's existing API and default behavior for callers who do not opt in.
Implement the observable behavior through Click's normal public command entry points.

## Example

For a provider returning ['html', 'md'] in docs and ['csv', 'json'] in data, data with prefix j suggests json. In data, --format html exits 2 before the callback.
