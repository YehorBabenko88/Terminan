import unittest
from terminan.flow_style import flow_cell_style
from terminan.freshness import freshness_state, freshness_for_feed
from terminan.freshness_style import freshness_colors, freshness_colors_for_feed, FRESHNESS_COLORS

class CompanionPresentationTests(unittest.TestCase):
    def test_quality_never_promoted(self):
        for quality in ("STALE", "UNVERIFIED", "UNKNOWN", "VERIFIED"):
            self.assertEqual(flow_cell_style(3, "1", quality), ("#DCE6F4", "#101C2D"))
        self.assertEqual(flow_cell_style(5, "1", "STALE"), ("#F0BC70", "#44321D"))

    def test_exact_sign_and_invalid(self):
        self.assertEqual(flow_cell_style(3, "0.000000000000000001", "PROVISIONAL"), ("#68D7B0", "#17372F"))
        self.assertEqual(flow_cell_style(7, "-0.000000000000000001", "PROVISIONAL"), ("#F38B91", "#3D222B"))
        for value in ("NaN", "Infinity", "invalid", "0"):
            self.assertEqual(flow_cell_style(3, value, "PROVISIONAL"), ("#DCE6F4", "#101C2D"))

    def test_streaming_boundaries(self):
        for age, expected in [(None,"UNKNOWN"), (-1,"UNKNOWN"), (float("nan"),"UNKNOWN"), (1.99,"FRESH"), (2,"DELAYED"), (10,"STALE")]:
            self.assertEqual(freshness_state(age), expected)
            self.assertEqual(freshness_colors(age), FRESHNESS_COLORS[expected])

    def test_polled_boundaries(self):
        for age, expected in [(359,"FRESH"), (360,"DELAYED"), (600,"STALE")]:
            self.assertEqual(freshness_for_feed("open_interest:BTCUSDT", age), expected)
            self.assertEqual(freshness_colors_for_feed("open_interest:BTCUSDT", age), FRESHNESS_COLORS[expected])
        self.assertEqual(freshness_for_feed("unknown", 10), "STALE")
