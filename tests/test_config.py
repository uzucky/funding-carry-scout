import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scout.config import DEFAULTS, load  # noqa: E402


class ConfigTest(unittest.TestCase):
    def test_defaults(self):
        c = load({})
        self.assertEqual(c["min_apr_pct"], 15.0)
        self.assertEqual(c["min_liq_usd"], 1_000_000.0)
        self.assertEqual(c["dex_fee_pct"], 0.25)
        self.assertEqual(c["cex_taker_pct"], 0.05)
        self.assertEqual(c["cex_taker_by_venue_pct"], {"bybit": 0.055, "hyperliquid": 0.045})
        self.assertEqual(c["overridden"], [])

    def test_override(self):
        c = load({"SCOUT_MIN_APR_PCT": "20", "SCOUT_MIN_LIQ_USD": "500000",
                  "SCOUT_DEX_FEE_PCT": "0.3", "SCOUT_CEX_TAKER_PCT": "0.06"})
        self.assertEqual((c["min_apr_pct"], c["min_liq_usd"], c["dex_fee_pct"], c["cex_taker_pct"]),
                         (20.0, 500_000.0, 0.3, 0.06))
        self.assertEqual(len(c["overridden"]), 4)

    def test_bad_value_keeps_default(self):
        c = load({"SCOUT_MIN_APR_PCT": "abc", "SCOUT_DEX_FEE_PCT": "-1", "SCOUT_MIN_LIQ_USD": " "})
        self.assertEqual(c["min_apr_pct"], 15.0)
        self.assertEqual(c["dex_fee_pct"], 0.25)
        self.assertEqual(c["min_liq_usd"], 1_000_000.0)
        self.assertEqual(c["overridden"], [])

    def test_venues_merge(self):
        c = load({"SCOUT_CEX_TAKER_BY_VENUE": "Binance=0.05, bybit=0.11, bad, x=y"})
        self.assertEqual(c["cex_taker_by_venue_pct"], {"bybit": 0.11, "hyperliquid": 0.045, "binance": 0.05})
        # 既定の表は変わらない
        self.assertEqual(DEFAULTS["cex_taker_by_venue_pct"]["bybit"], 0.055)


class ConfigWiringTest(unittest.TestCase):
    """設定の値が判定と費用に届くか（モジュールの値を差し替えて確かめる）。"""

    def test_judge_threshold(self):
        from scout import judge as j
        it = {"funding": {"median_pct": 0.02, "n_exchanges": 5},  # 0.02%/8h ≒ 年 21.9%
              "onchain": {"mint_authority": "no", "freeze_authority": "no", "is_honeypot": "no",
                          "gt_score": 80, "liquidity_top3_usd": 800_000, "top10_pct": 40},
              "history": {"days": 7, "bybit": {"apr_pct": 21.9, "positive_share": 1.0}}}
        old = (j.MIN_APR_PCT, j.MIN_LIQ_TOP3_USD)
        try:
            self.assertEqual(j.judge(it)[0], "watch")  # 既定の $1M に届かない
            j.MIN_LIQ_TOP3_USD = 500_000
            self.assertEqual(j.judge(it)[0], "candidate")
            j.MIN_APR_PCT = 25.0
            self.assertEqual(j.judge(it)[0], "watch")
        finally:
            j.MIN_APR_PCT, j.MIN_LIQ_TOP3_USD = old

    def test_cost_fee_override_not_marked_verified(self):
        from scout import costs as c
        old = dict(c.CEX_TAKER_BY_VENUE)
        try:
            self.assertEqual(c.cex_taker("bybit"), (0.00055, True))
            c.CEX_TAKER_BY_VENUE["bybit"] = 0.0011
            self.assertEqual(c.cex_taker("bybit"), (0.0011, False))
        finally:
            c.CEX_TAKER_BY_VENUE.clear()
            c.CEX_TAKER_BY_VENUE.update(old)


if __name__ == "__main__":
    unittest.main()
