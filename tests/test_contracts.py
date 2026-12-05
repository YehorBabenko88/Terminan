import unittest
from terminan import contracts

class OwnershipTests(unittest.TestCase):
    def test_no_local_registry_or_calculation(self):
        for name in ("StrategyRegistry", "strategy_fingerprint", "StrategyDefinition",
                     "aggregate_footprint", "poc_close_events", "executable_hypotheses"):
            self.assertFalse(hasattr(contracts, name), name)
    def test_viewport_preserves_trade_times(self):
        t = contracts.TradeEvent.parse(dict(run_id="r",strategy_id="s",symbol="BTCUSDT",
            trade_id="t",entry_ms=100,exit_ms=200,entry_price=10,exit_price=12,
            side="long",quantity=2,pnl=4))
        self.assertEqual(contracts.align_trades([t],150,160),[t])
