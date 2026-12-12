# Privacy

## Principles

- **Local by default.** The graph is one `.rl` file on the machine running the
  app.
- **Synthetic in public.** The committed store and every demo value are
  generated; no real person is in the repository.
- **Minimum data.** The demo stores daily aggregates and self-reported
  check-ins, not raw sensor streams.
- **Traceable.** Every derived claim points back to the days and observations
  it used.
- **Deletable.** Delete `examples/demo.rl` and the graph is gone. Rebuild it
  with `make sample`.

## What WellLoop does not claim

- No application-level encryption.
- No authentication or role-based access control.
- No multi-user hosting.
- No secure enclave, key management or cross-device sync.
- Not a medical device; no diagnosis, treatment or clinical risk score.

Relate itself is an embedded database, not an identity or key-management
system. Encryption, consent management and access control would have to be
built at the application layer before real personal data is used.

## Cloud and model calls

The core loop makes no cloud calls. The analytics are deterministic Python.
**Ask the Graph** also runs entirely locally: the question is routed, Cypher is
executed, and the answer is computed without a model.

A model is optional. If one is configured (a local OpenCode server, or the Go
Console API via `OPENCODE_BASE_URL` and `opencodeapi`), it receives only the
question and the deterministic result JSON — the plain-language answer, the
aggregate facts and the small result table — not the `.rl` file and not the
person id. The rewrite is shown in a separate block and never replaces the
computed answer. A local server keeps every request on the machine; the Console
API sends that JSON to OpenCode.

If an assistant is connected over MCP, it reads the graph; it does not modify
observations. A user who connects a cloud model should understand what context
is sent; a local model removes that exposure.

## Missing data

A missing day is represented as a `CoverageWindow` with a state such as
`missing`, `not_logged` or `permission_denied`. It is never treated as a zero
or as a negative outcome.
