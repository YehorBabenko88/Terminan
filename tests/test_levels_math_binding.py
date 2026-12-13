"""Owner levels are computed by the Math versioned compute API, never locally."""
import copy
import os
import sys
import unittest
from unittest.mock import patch
from terminan import data, levels as local_levels

NOW = 10 * 60000 + 30000  # minute 10 is still forming
ROWS = [{"t": float(i * 60000), "o": 1.0, "h": h, "l": l, "c": 1.0} for i, (h, l) in enumerate(
    [(105.0, 100.0), (104.0, 101.0), (103.0, 102.0), (106.5, 99.5), (103.5, 102.5),
     (103.2, 102.8), (103.1, 102.9), (103.0, 102.95), (103.05, 102.97), (103.01, 102.99), (200.0, 1.0)])]


def math_sdk():
    root = os.environ.get("MATH_SDK_PYTHON")
    if root and root not in sys.path:
        sys.path.insert(0, root)
    try:
        import market_compute_api
        return market_compute_api
    except ImportError:
        return None


class FakeMath:
    def __init__(self, value=None, mutate=None):
        self.requests, self.value, self.mutate = [], value or [], mutate
    def __call__(self, request):
        self.requests.append(request)
        out = {"schema": "math.market.result.v1", "execution_authority": False, "trading_authorized": False,
               "source": copy.deepcopy(request["source"]), "results": [{"operation": "untouched_decimal_levels", "unit": "quote/base", "value": self.value}]}
        if self.mutate: self.mutate(out)
        return out


class MathLevelBindingTests(unittest.TestCase):
    def test_local_level_functions_stay_unbound(self):
        with self.assertRaises(data.SourceUnavailable): local_levels.untouched_levels([], "1h", 0)
        with self.assertRaises(data.SourceUnavailable): local_levels.merge_levels({}, 0)

    def test_request_contract_and_forming_minute_excluded(self):
        fake = FakeMath([{"side": "high", "price": "106.5", "origin_ms": 180000}])
        with patch.object(data, "_legacy", return_value=ROWS) as call:
            out = data.levels("BTCUSDT", now_ms=NOW, compute=fake)
        call.assert_called_once_with("candles", "rows", "BTCUSDT", 1000)
        req = fake.requests[0]
        self.assertEqual(req["schema"], "math.market.compute.v1")
        self.assertIs(req["execution_authority"], False)
        candles = req["operations"][0]["input"]["candles"]
        self.assertEqual([c["start_ms"] for c in candles], [i * 60000 for i in range(10)])
        self.assertTrue(all(c["complete"] is True for c in candles))
        self.assertEqual(req["source"]["as_of_ms"], 10 * 60000)
        self.assertEqual(out, [{"side": "high", "price": 106.5, "price_text": "106.5", "origin_ms": 180000,
                                "producer": "math", "provenance": "GRID_V1_LEGACY_NOT_ATTESTED"}])

    def test_no_closed_candles_is_empty_without_math_call(self):
        fake = FakeMath()
        with patch.object(data, "_legacy", return_value=ROWS[-1:]):
            self.assertEqual(data.levels("BTCUSDT", now_ms=NOW, compute=fake), [])
        self.assertEqual(fake.requests, [])

    def test_missing_math_sdk_fails_closed(self):
        with patch.object(data, "_legacy", return_value=ROWS), patch.dict(sys.modules, {"market_compute_api": None}):
            with self.assertRaises(data.SourceUnavailable): data.levels("BTCUSDT", now_ms=NOW)

    def test_invalid_rows_refused(self):
        for bad in ([{"t": 1.0, "h": 2.0, "l": 1.0}], [{"t": 0.0, "h": float("nan"), "l": 1.0}],
                    [{"t": 0.0, "h": 2.0, "l": 1.0}, {"t": 0.0, "h": 2.0, "l": 1.0}], [{"t": 0.0, "h": "2", "l": 1.0}], ["x"]):
            with patch.object(data, "_legacy", return_value=bad):
                with self.assertRaises(data.SourceUnavailable): data.levels("BTCUSDT", now_ms=NOW, compute=FakeMath())

    def test_untrusted_math_responses_refused(self):
        mutations = [lambda o: o.update(execution_authority=True), lambda o: o.update(trading_authorized=True),
                     lambda o: o.update(schema="math.market.result.v2"), lambda o: o["source"].update(as_of_ms=1),
                     lambda o: o["results"].append(o["results"][0]),
                     lambda o: o["results"][0].update(value=[{"side": "mid", "price": "1", "origin_ms": 0}]),
                     lambda o: o["results"][0].update(value=[{"side": "low", "price": 1.0, "origin_ms": 0}])]
        for mutate in mutations:
            with patch.object(data, "_legacy", return_value=ROWS):
                with self.assertRaises(data.SourceUnavailable):
                    data.levels("BTCUSDT", now_ms=NOW, compute=FakeMath([{"side": "low", "price": "1", "origin_ms": 0}], mutate))

    def test_callee_cannot_rewrite_compared_source(self):
        def sneaky(request):
            request["source"]["as_of_ms"] = 1
            return FakeMath()(request)
        with patch.object(data, "_legacy", return_value=ROWS):
            with self.assertRaises(data.SourceUnavailable): data.levels("BTCUSDT", now_ms=NOW, compute=sneaky)

    def test_math_rejection_is_unavailable(self):
        def reject(request): raise ValueError("UNCLOSED_CANDLE")
        with patch.object(data, "_legacy", return_value=ROWS):
            with self.assertRaises(data.SourceUnavailable): data.levels("BTCUSDT", now_ms=NOW, compute=reject)

    def test_invalid_symbol(self):
        with self.assertRaises(ValueError): data.levels("BTC;DROP")

    @unittest.skipUnless(math_sdk(), "Math SDK not importable (set MATH_SDK_PYTHON to math/python)")
    def test_real_math_sdk_matches_direct_math_levels(self):
        api = math_sdk()
        import market_math
        from decimal import Decimal
        with patch.object(data, "_legacy", return_value=ROWS):
            out = data.levels("BTCUSDT", now_ms=NOW)
        direct = market_math.untouched_decimal_levels([(int(r["t"]), Decimal(repr(r["h"])), Decimal(repr(r["l"]))) for r in ROWS[:10]])
        self.assertEqual([(o["side"], o["price_text"], o["origin_ms"]) for o in out],
                         [(s, str(p), t) for s, p, t in direct])
        self.assertTrue(out, "fixture must yield at least one untouched level")


if __name__ == "__main__":
    unittest.main()
