# Terminan

Read-only research terminal for Bybit Cluster Grid. No order submission.

Run with Python 3.12 or later: `python -m terminan`. Open http://127.0.0.1:8765.

Terminan opens no other module's database. All data comes from Grid's
read-only HTTP API (`/market/v1`, see Grid's README):

- `TERMINAN_GRID_URL`: Grid coordinator base URL, e.g. `http://127.0.0.1:8000`.
- `TERMINAN_GRID_TOKEN`: Grid's shared token (`GRID_SHARED_TOKEN`), sent as `x-grid-token`.

| Terminan route | Grid source |
|---|---|
| `/api/instruments` | `/market/v1/instruments` |
| `/api/candles?symbol&timeframe` | `/market/v1/candles` (OHLC, volume, delta, POC per candle) |
| `/api/grid/footprint?symbol` | `/market/v1/footprint`, summed per price over the last hour |
| `/api/levels?symbol` | 1h/4h/1d candles; untouched levels computed by Math (`untouched_timeframe_levels`) on closed candles only |
| `/api/research?symbol` | `/market/v1/research` (Strattester results) |
| `/api/monitor` | `/market/v1/nodes` |
| `/api/grid/source`, `/api/status` | connection state: `NOT_CONFIGURED`, `UNAVAILABLE` or `CONNECTED` |

Without `TERMINAN_GRID_URL` every view is empty. When Grid fails or answers
outside the contract, routes return 503 `{"error": "Grid unavailable"}`
without details. Responses are capped at 4 MiB; redirects are not followed.

Test with `python -m pytest -q tests`.

DOM, tape and live trading are deliberately disabled pending a streaming L2
adapter. The service only binds to loopback.

## Offline paper replay (Stage 8, NO_GO)

The original Terminan screen now has a dedicated **OFFLINE / UNATTESTED**
paper-replay panel. Its POST route is part of the existing loopback server:

- `POST /api/paper/replay` accepts `terminan.paper.replay.v1`, at most
  256 KiB and 1024 ordered market events, never real orders.
- Closed-minute POC is delegated to the installed Math-owned SDK
  `market_compute_api.compute_batch`, not recalculated in Terminan.
- Events are caller supplied, not authenticated Grid market data; outputs
  have `trading_authorized=false`, `execution_authority=false`,
  `status=OFFLINE_UNATTESTED`, deterministic request and result SHA-256.
- Accepted event types: `closed_minute` (published at the next minute
  boundary, with Math profile/close), `trade` (paper prices only),
  and `gap` (invalidate entry reference). JSON Decimal prices are strings.
- By default the replay is stateless. If `TERMINAN_PAPER_LEDGER` points
  to a dedicated local SQLite file, `run_id` is bound to an immutable receipt.
  An identical request returns that receipt after restart (without rerunning
  Math); a changed request with the same `run_id` is rejected. Dedicated
  storage is not a Grid market database, distributed checkpoint, or a
  production PostgreSQL results schema. No real exchange subscription exists.

Minimal *synthetic offline* example for pasting into Terminan (not Bybit data):

```json
{
  "schema": "terminan.paper.replay.v1",
  "run_id": "offline-sample",
  "source": {
    "snapshot_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "as_of_ms": 0,
    "units": {"price": "quote/base", "volume": "base"}
  },
  "parameters": {},
  "events": [
    {"kind": "closed_minute", "event_ms": 60000, "symbol": "BTCUSDT",
     "profile": [{"price": "100", "volume": "1"}], "close": "100"},
    {"kind": "trade", "event_ms": 61000, "symbol": "BTCUSDT", "price": "102"},
    {"kind": "trade", "event_ms": 62000, "symbol": "BTCUSDT", "price": "100"}
  ]
}
```

The Math package must be installed by the eventual Unified installer; if
missing, Terminan returns `MATH_SDK_UNAVAILABLE` rather than substituting a
second POC algorithm. This is offline development functionality, **not
release acceptance**. Qualified Grid history/live ingestion, durable fenced
results migration to the final Unified-managed installation, physical
Windows/browser tests, and Terminan-owned trading PnL remain release gates.
Math owns POC/research only; it does NOT implement execution, fees, simulated
orders, equity, or strategy promotion. No live trading route exists.

## Independent package (Stage 9 candidate)

Terminan is packaged as `unified-terminan==0.1.0` and remains a separate
module, with no required exchange client, database installer or Math runtime:

```sh
python -m pip wheel --no-deps -w dist .
python -m pip install --no-deps dist/unified_terminan-0.1.0-py3-none-any.whl
terminan
```

The console command binds only to loopback by default. The installed wheel
includes the existing HTML terminal and monitor resources. History and status
UI can run without Math; the offline paper replay returns
`MATH_SDK_UNAVAILABLE` until a separately version-pinned
`unified-math-kernels==0.1.0` is installed by the authorized deployment
process. Do not resolve an unreviewed Math wheel or grant raw database writes.

CI now tests Terminan under Python 3.11 and 3.12 on Windows and Ubuntu,
including independent wheel build + installed-origin import checks. The
separately pinned Math SDK parity job remains Python 3.12 until the Math
distributor qualifies Python 3.11. This proves only package import/resources;
actual installer, authenticated cross-host Grid and Unified integration,
source-origin acceptance and physical Windows E2E require further gates.

## Optional historical comparison metadata (Stage 12, unqualified)

`terminan.paper.replay.v1` may include a `comparison` object with
`schema: "terminan.grid.comparison.v1"`, `dataset_id`, `dataset_hash`
(64 lowercase hex), `strategy_name: "meta.poc.next_minute"`,
`setup: "POC"`, `variant: "BASE"`, a nonnegative integer `fold`,
`symbol`, and `comparison_group: "<run_id>:<symbol>:POC"`.

This context **does not** download or attest a Grid dataset. It is a
caller-supplied historical grouping label for the *only strategy actually
implemented* by Terminan's current offline PaperEngine. REGIME, MARKOV, ML
and other Grid variants fail closed; the API does not claim to run them.
The result explicitly records `dataset_qualified=false` and marks every
required dataset's coverage `false`. Do not use it for source-qualified
performance claims or live strategy execution.

When `comparison` is provided, the result also includes
`receipt_checkpoint.state=COMPLETE_RESULT_ONLY` with
`resumable=false` and the committed request digest. It documents a
finished, recoverable receipt, **not** an in-progress event cursor or a
distributed resume/checkpoint protocol. Supplying an unknown checkpoint
field on replay is rejected, rather than replaying a partial state.

The existing Grid-only v1 instrument/history API and Unified Gateway still
require authenticated, version-pinned real-source acceptance before paper
history/live consumers are enabled. No real orders are supported.

## MetaScalp companion (`terminan/companion`)

The desktop companion for the MetaScalp terminal, formerly the separate
`YehorBabenko88/meta_analyse` repository, is part of Terminan:

```
pip install -e ".[companion]"
TERMINAN_GRID_URL=http://grid:8000 TERMINAN_GRID_TOKEN=... terminan-companion
```

- **Market data only from Grid.** Watchlist (top 24h movers), instruments and
  tick sizes, open interest: `/market/v1/overview` and `/instruments`.
  Order-flow history: Grid's stored footprint (`/market/v1/footprint` with
  `start_ms`/`end_ms`, volume per minute, price and aggressor side).
  Live trades and the sequence-checked order book: Grid's
  `/market/v1/live` WebSocket relay, with explicit `gap` events. The companion
  opens no Bybit connection and no database of another module.
- **Analysis**: footprint, tape velocity, walls/liquidity, order-flow metrics,
  feed freshness and health, using Math's kernels (`market_profile_math`).
- **MetaScalp**: local API discovery, opening combos, publishing verified
  levels (`terminan/metascalp_levels.py` ownership rules) and level-crossing
  notices. The reconciliation journal is a local SQLite file
  (`TERMINAN_COMPANION_STATE`, default `~/.terminan/companion/`).
- **Paper only**: the monitor uses `terminan.paper.PaperEngine`; no exchange
  orders are ever sent.

### Retired Meta data (`uni.donor-retirement.meta-export.v1`)

UNI exports the retired `meta_analyse` schema once, read-only, as a verified
bundle. Terminan receives four of its tables:

| Table | Disposition | Terminan receiver |
|---|---|---|
| `paper_fills` | INGEST | `terminan.paper_ledger.PaperReplayLedger.import_meta_fills` (UNI `terminan-import-fills`) |
| `level_map`, `level_sync_journal` | INGEST | `terminan.meta_levels_import.MetaLevelArchive` |
| `checkpoints` | ARCHIVE_ONLY | `MetaLevelArchive`, verified rows kept for audit; nothing resumes them |

```
python -m terminan.meta_levels_import verify <bundle>
python -m terminan.meta_levels_import import <bundle> --store <levels.sqlite3> [--source-id ID]
python -m terminan.meta_levels_import receipt --store <levels.sqlite3> --source-id ID
```

`import` verifies the whole bundle itself (manifest digest, file SHA256,
`meta.persisted-state.digest.v1` row digests, row counts, canonical rows,
manifest rebuilt from the pinned table map, no extra files or symlinks),
then writes the three tables to a dedicated local SQLite file in one
transaction, and prints a `terminan.meta-levels-import-receipt.v1` receipt
with `(table, row_count, sha256, file_sha256)` per table for comparison with
the manifest. The source ID defaults to the bundle label. Retrying the same
bundle returns the stored receipt; a different bundle under the same source
ID is refused (`ReplayConflict`); any failure rolls back the whole import.
Errors are printed as `ERROR <code>` with exit status 2. Grid, Math and
`paper_fills` tables are refused (`TABLE_NOT_OWNED:<table>`).

Imported level ownership is a read-only previous-state seed:
`MetaLevelArchive.level_ownership(source_id, connection_id, symbol)` gives
`{signature: metascalp_id}` for `metascalp_levels.confirmed_owned_ids`, and
`sync_record(...)` gives a companion `SyncRecord` for
`companion.recovery.decide_recovery`. The MetaScalp terminal stays the
authority; levels are still recomputed from verified history before any
terminal change.

Meta's own PostgreSQL storage, Bybit archive downloader, history backfill and
Windows service commissioning were dropped: Grid collects and stores market
history. Tests: `pytest tests/companion` (CI: `.github/workflows/companion.yml`).
