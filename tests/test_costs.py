import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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
        self.assertEqual(pool_kind("raydium-clmm"), "集中流動性")
        self.assertEqual(pool_kind("meteora-dlmm-pro"), "集中流動性")
        self.assertEqual(pool_kind("raydium"), "分からない")
        self.assertEqual(pool_kind("orca"), "分からない")


if __name__ == "__main__":
    unittest.main()
