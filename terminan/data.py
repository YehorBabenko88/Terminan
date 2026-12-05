"""Grid-owned legacy display consumer. Math producer is not yet bound."""
import json
import re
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

def levels(symbol):
    validate(symbol)
    raise SourceUnavailable("Owner levels producer not bound")

def nodes():
    return _legacy("nodes", "nodes")
