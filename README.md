# Terminan REVIEW

UI only; Grid owns market data and Math owns strategy registry, reports and calculations.
Run Python 3.11+: python -m terminan. Build: python scripts/build_package.py.
The standard-library zipapp is dist/terminan.pyz. Browser tests use the historical pinned Playwright lock.
Grid v1 legacy display consumes the existing loopback gateway at 127.0.0.1:18766; not attested.
No donor SQLite or direct Grid database access. Math reports fail closed until an approved producer binding. Owner levels are computed only by the Math SDK versioned API (`market_compute_api.compute_batch`, `math.market.compute.v1` / `untouched_decimal_levels`) over CLOSED Grid v1 legacy 1m candles; without the Math SDK they fail closed.
Grid v2 exact semantics and Graph/Three.js remain unbound. No trading authority.
Historical code and tests remain in parent Git history; no donor retirement.
