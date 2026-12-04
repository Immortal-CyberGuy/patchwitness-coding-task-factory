# Prevent automatic input reads in batch operations

Extend the existing Click library. Callers opt in using this public interface:

context_settings={'allow_option_prompts': False} disables automatic Click option prompts in that context. True opts back in.

## Required behavior

1. An omitted policy inherits the parent's setting; an explicit child setting wins.
2. In a disabled context explicit and environment values succeed. Use an available optional default immediately.
3. A required prompted option with no usable value exits with status 2 before any read from stdin or command callback.
4. A separate invocation with ordinary settings still prompts. Do not alter manual click.prompt() behavior.

Preserve Click's existing API and default behavior for callers who do not opt in.
Implement the observable behavior through Click's normal public command entry points.

## Example

A batch child missing its required prompted --name exits 2 before any read. With --name Ada the callback receives Ada. A disabled optional prompt with default guest immediately supplies guest.
