import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scout.costs import breakeven_days, round_trip_cost_frac  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
