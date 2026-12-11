# Vendored: Relate WebAssembly

This folder contains the upstream `@relate/relate-wasm` package (version 1.5.0)
so the page in `docs/try/` runs Relate in the browser with no network access.

- Package: `@relate/relate-wasm` 1.5.0
- Source: <https://github.com/relatedb/relate>
- Licence: Apache-2.0 (see `LICENSE`)
- Files: `relate.js`, `relate_bg.wasm`, `trap.js` and
  `snippets/relate-wasm-a53e75858bb6d8c3/js/opfs.js` are unchanged from the
  package.

The WellLoop page, graph loader and presets are our own code in
`docs/try/index.html` and `docs/try/graph.js`. The sample graph is generated
from the committed store by `scripts/build_try_demo.py`.
