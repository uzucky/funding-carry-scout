import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scout import costs  # noqa: E402
from scout.costs import breakeven_days, cex_taker, pool_kind, round_trip_cost_frac  # noqa: E402


class CostsTest(unittest.TestCase):
    def test_round_trip(self):
        # 流動性 $2M のプールで $10k：滑り 1% ×2 + DEX 0.25% ×2 + 先物 0.05% ×2 = 2.6%
        self.assertAlmostEqual(round_trip_cost_frac(10_000, 2_000_000), 0.026)

    def test_breakeven(self):
        # 往復 2.6%、年率 26% → 約 36.5 日
        self.assertAlmostEqual(breakeven_days(10_000, 2_000_000, 26.0), 36.5)

    def test_no_liquidity(self):
        self.assertIsNone(round_trip_cost_frac(1_000, 0))

    def test_negative_apr(self):
        self.assertIsNone(breakeven_days(1_000, 2_000_000, -5))

    def test_venue_fee(self):
        # Bybit 0.055%：滑り 1% ×2 + DEX 0.25% ×2 + 0.055% ×2 = 2.61%
        self.assertAlmostEqual(round_trip_cost_frac(10_000, 2_000_000, "bybit"), 0.0261)
        self.assertEqual(cex_taker("hyperliquid"), (0.00045, True))
        self.assertEqual(cex_taker("binance"), (0.0005, False))  # 未確認なので仮の値

    def test_breakeven_with_venue(self):
        # 往復 2.61%、年率 26.1% → 36.5 日
        self.assertAlmostEqual(breakeven_days(10_000, 2_000_000, 26.1, "bybit"), 36.5)

    def test_pool_kind(self):
        self.assertEqual(pool_kind("raydium-clmm"), "concentrated")
        self.assertEqual(pool_kind("meteora-dlmm-pro"), "concentrated")
        self.assertEqual(pool_kind("raydium"), "unknown")
        self.assertEqual(pool_kind("orca"), "unknown")

class SourceTest(unittest.TestCase):
    """先物の手数料の出どころを、確かめた値・設定で変えた値・分からないときの値で分けて出す（決定2）。"""

    def setUp(self):
        self.old = (dict(costs.CEX_TAKER_BY_VENUE), costs.CEX_TAKER, costs.DEX_FEE)

    def tearDown(self):
        costs.CEX_TAKER_BY_VENUE.clear()
        costs.CEX_TAKER_BY_VENUE.update(self.old[0])
        costs.CEX_TAKER, costs.DEX_FEE = self.old[1], self.old[2]

    def test_default_sources(self):
        self.assertEqual(costs.cex_taker_source("bybit"), (0.00055, "verified"))
        self.assertEqual(costs.cex_taker_source("binance"), (0.0005, "fallback"))
        self.assertEqual(costs.cex_taker_source(None), (0.0005, "fallback"))

    def test_override_sources(self):
        costs.CEX_TAKER_BY_VENUE["bybit"] = 0.0011
        costs.CEX_TAKER_BY_VENUE["binance"] = 0.0004
        costs.CEX_TAKER = 0.0007
        self.assertEqual(costs.cex_taker_source("bybit"), (0.0011, "override"))
        self.assertEqual(costs.cex_taker_source("binance"), (0.0004, "override"))
        self.assertEqual(costs.cex_taker_source("gate"), (0.0007, "fallback_override"))

    def test_assumptions_text(self):
        t = costs.assumptions_text("bybit")
        self.assertIn("DEX 0.250% (default, provisional)", t)
        self.assertIn("perp 0.055% (bybit, exchange's own rate, checked on its public fee page)", t)
        self.assertIn("round trip", t)
        costs.DEX_FEE = 0.003
        costs.CEX_TAKER_BY_VENUE["bybit"] = 0.0011
        t = costs.assumptions_text("bybit")
        self.assertIn("SCOUT_DEX_FEE_PCT", t)
        self.assertIn("SCOUT_CEX_TAKER_BY_VENUE", t)
        self.assertNotIn("checked", t)

    def test_memo_settings_line(self):
        from scout import memo
        line = memo.settings_line({"overridden": []})
        self.assertIn("min APR 15%", line)
        self.assertIn("bybit 0.055%", line)
        self.assertIn("none (all defaults)", line)
        self.assertIn("SCOUT_DEX_FEE_PCT", memo.settings_line({"overridden": ["SCOUT_DEX_FEE_PCT"]}))



class InnovationZoneTest(unittest.TestCase):
    def test_innovation_symbol_uses_higher_fee(self):
        old = costs.BYBIT_INNOVATION
        try:
            costs.BYBIT_INNOVATION = {"STONK"}
            self.assertEqual(costs.cex_taker_source("bybit", "STONK"), (0.0011, "verified_innovation"))
            self.assertEqual(costs.cex_taker_source("bybit", "ARC"), (0.00055, "verified"))
            self.assertEqual(costs.cex_taker_source("binance", "STONK"), (0.0005, "fallback"))
        finally:
            costs.BYBIT_INNOVATION = old

    def test_missing_list_is_flagged(self):
        old = costs.BYBIT_INNOVATION
        try:
            costs.BYBIT_INNOVATION = None
            self.assertEqual(costs.cex_taker_source("bybit", "ARC"), (0.00055, "verified_zone_unknown"))
            self.assertIn("Innovation Zone (0.110%) not checked", costs.assumptions_text("bybit", "ARC"))
        finally:
            costs.BYBIT_INNOVATION = old

if __name__ == "__main__":
    unittest.main()
