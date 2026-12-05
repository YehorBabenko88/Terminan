# Source ownership — REVIEW S19

Grid owns market data and market-derived authoritative observations. Math owns the strategy registry, hypothesis lifecycle, trading calculations, backtesting, PaperEngine, scientific memory and Graph. Terminan is read-only UI and a consumer of approved operations; it has no strategy engine or registry. UNI owns composition and custody.

The current Terminan legacy display reads only the existing Grid loopback HTTP gateway at 127.0.0.1:18766. Source reference: Grid REVIEW 82e3b31aaec1e80e9116a48f3b544c3c878556bf, grid/terminan_gateway.py. GET /v1/instruments, /v1/candles, /v1/footprint and /v1/nodes are legacy unqualified display. Candles are 1m only. No donor SQLite, direct Grid database, float-to-exact upgrade, or claim of authenticated source identity. The endpoint contract and actual producer parity remain subject to UNI B/D ACK.

Grid v2 exact semantics and internal qualified admission are not bound. Missing data, unsupported timeframes and unbound Math reports/levels return unavailable; never infer empty source coverage or zero financial values. The previous Strattester gateway proposal and independent registry implementation are preserved in parent Git history, not active runtime.

G18 read_observed_states schema3 (UI_CONTRACT.md SHA256 cf28866c3df9ac1b90221b21c0cb4d59d6352fa379c6d7d5cba7ddb654ca6281) is a read-only metadata handoff; no approved HTTP route or geometry is established. Graph and Three.js stay unbound until actual Math owner result transport, coordinates/edges and dependency lock are supplied. Do not construct coordinates locally or create a second journal/engine.

The package and browser smoke test qualify only the isolated REVIEW startup/unavailable path. No execution authority, live orders, deployment or full producer parity.
