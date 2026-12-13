"""Grid-owned legacy display consumer; owner levels via the Math versioned compute API.

Math research reports remain unbound. Levels are computed only by the Math SDK
(market_compute_api.compute_batch, schema math.market.compute.v1, operation
untouched_decimal_levels) over CLOSED Grid v1 legacy 1m candles. Terminan does no
level computation itself (meta_analyse core.untouched_levels moved to Math).
"""
import hashlib
import json
import re
import time
from urllib.parse import urlencode
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler

SYMBOL = re.compile(r"^[A-Z0-9]{2,30}$")
TIMEFRAMES = {"1m", "3m", "5m", "15m", "30m", "1h", "4h", "1d"}
MAX_BYTES = 8 * 1024 * 1024

class SourceUnavailable(RuntimeError):
    pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def validate(symbol, timeframe="1m"):
    if not isinstance(symbol, str) or not SYMBOL.fullmatch(symbol) or timeframe not in TIMEFRAMES:
        raise ValueError("invalid symbol or timeframe")

def _legacy(route, key, symbol=None, limit=None):
    if route not in ("instruments", "candles", "footprint", "nodes"):
        raise ValueError("unknown Grid route")
    params = {}
    if symbol is not None:
        validate(symbol)
        params["symbol"] = symbol
    if limit is not None:
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("invalid limit")
        params["limit"] = limit
    url = "http://127.0.0.1:18766/v1/" + route + ("?" + urlencode(params) if params else "")
    try:
        with build_opener(ProxyHandler({}), NoRedirect()).open(url, timeout=3) as response:
            raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise SourceUnavailable("Grid response too large")
        envelope = json.loads(raw)
        if type(envelope.get("version")) is not int or envelope["version"] != 1:
            raise SourceUnavailable("Grid legacy version mismatch")
        if symbol is not None and envelope.get("symbol") != symbol:
            raise SourceUnavailable("Grid symbol mismatch")
        if route == "candles" and envelope.get("timeframe") != "1m":
            raise SourceUnavailable("Grid timeframe mismatch")
        rows = envelope[key]
        if not isinstance(rows, list) or len(rows) > (limit or 2000):
            raise SourceUnavailable("Grid invalid rows")
        return rows
    except Exception as exc:
        raise SourceUnavailable("Grid legacy source unavailable") from exc

def instruments():
    return _legacy("instruments", "symbols")

def candles(symbol, timeframe="1m", limit=300):
    validate(symbol, timeframe)
    if timeframe != "1m":
        raise SourceUnavailable("Grid legacy only supports 1m")
    return _legacy("candles", "rows", symbol, limit)

def grid_candles(symbol, limit=300):
    return candles(symbol, "1m", limit)

def footprint(symbol, limit=500):
    return _legacy("footprint", "rows", symbol, limit)

def research(symbol, limit=50):
    validate(symbol)
    raise SourceUnavailable("Math report producer not bound")

MATH_COMPUTE_SCHEMA = "math.market.compute.v1"
MATH_RESULT_SCHEMA = "math.market.result.v1"
LEVEL_SIDES = {"high", "low"}

def _math_compute_batch():
    try:
        from market_compute_api import SCHEMA, RESULT, compute_batch
    except ImportError as exc:
        raise SourceUnavailable("Math SDK not installed") from exc
    if SCHEMA != MATH_COMPUTE_SCHEMA or RESULT != MATH_RESULT_SCHEMA:
        raise SourceUnavailable("Math SDK version mismatch")
    return compute_batch

def _closed_candles(rows, now_ms):
    closed, seen = [], set()
    for row in rows:
        if not isinstance(row, dict):
            raise SourceUnavailable("Grid invalid rows")
        t, h, l = row.get("t"), row.get("h"), row.get("l")
        if (type(t) not in (int, float) or type(h) not in (int, float) or type(l) not in (int, float)
                or t != t or h != h or l != l or t in (float("inf"), float("-inf"))):
            raise SourceUnavailable("Grid invalid rows")
        if float(t) != int(t) or int(t) < 0 or int(t) % 60000:
            raise SourceUnavailable("Grid invalid rows")
        start = int(t)
        if start in seen:
            raise SourceUnavailable("Grid duplicate candle")
        seen.add(start)
        if start + 60000 > now_ms:
            continue  # the forming minute is not CLOSED; never offered to Math
        # repr() is the shortest round-trip text of the legacy binary64 value: no precision is invented.
        closed.append({"start_ms": start, "high": repr(float(h)), "low": repr(float(l)), "complete": True})
    return closed

def levels(symbol, *, now_ms=None, compute=None):
    validate(symbol)
    rows = _legacy("candles", "rows", symbol, 1000)
    now_ms = int(time.time() * 1000) if now_ms is None else now_ms
    closed = _closed_candles(rows, now_ms)
    if not closed:
        return []
    compute = compute or _math_compute_batch()
    source = {"snapshot_sha256": hashlib.sha256(json.dumps(closed, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
              "as_of_ms": closed[-1]["start_ms"] + 60000,
              "units": {"price": "quote/base", "volume": "base"}}
    request = {"schema": MATH_COMPUTE_SCHEMA, "execution_authority": False, "source": source,
               "operations": [{"operation": "untouched_decimal_levels", "input": {"candles": closed}}]}
    expected_source = json.loads(json.dumps(source))  # private copy: callee cannot rewrite what we compare against
    try:
        response = compute(request)
    except ValueError as exc:
        raise SourceUnavailable("Math rejected levels request") from exc
    if (not isinstance(response, dict) or response.get("schema") != MATH_RESULT_SCHEMA
            or response.get("execution_authority") is not False or response.get("trading_authorized") is not False
            or response.get("source") != expected_source or not isinstance(response.get("results"), list)
            or len(response["results"]) != 1 or response["results"][0].get("operation") != "untouched_decimal_levels"):
        raise SourceUnavailable("Math levels response invalid")
    out = []
    for level in response["results"][0].get("value") or []:
        if (not isinstance(level, dict) or level.get("side") not in LEVEL_SIDES
                or not isinstance(level.get("price"), str) or type(level.get("origin_ms")) is not int):
            raise SourceUnavailable("Math levels response invalid")
        out.append({"side": level["side"], "price": float(level["price"]), "price_text": level["price"],
                    "origin_ms": level["origin_ms"], "producer": "math", "provenance": "GRID_V1_LEGACY_NOT_ATTESTED"})
    return out

def nodes():
    return _legacy("nodes", "nodes")
