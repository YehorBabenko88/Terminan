import os
import unittest
from unittest.mock import patch
from terminan import data

class AdapterTests(unittest.TestCase):
    def test_invalid_symbol(self):
        with self.assertRaises(ValueError): data.candles("BTC;DROP")
    def test_math_unavailable_even_with_legacy_env(self):
        with patch.dict(os.environ, {"TERMINAN_RESULTS_DB":"/old/db","TERMINAN_STRATTESTER_DB":"/old/db"}):
            with self.assertRaises(data.SourceUnavailable): data.research("BTCUSDT")
    def test_no_local_database(self):
        self.assertFalse(hasattr(data, "sqlite_ro"))
        self.assertFalse(hasattr(data, "grid_query"))
    def test_v1_legacy_route(self):
        with patch.object(data, "_legacy", return_value=[{"t":1}]) as call:
            self.assertEqual(data.candles("BTCUSDT"), [{"t":1}])
            call.assert_called_once_with("candles","rows","BTCUSDT",300)
    def test_no_invented_timeframe(self):
        with self.assertRaises(data.SourceUnavailable): data.candles("BTCUSDT","1h")
