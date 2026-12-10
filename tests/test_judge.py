import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scout.judge import annualized_pct, judge  # noqa: E402

SAFE = {"mint_authority": "no", "freeze_authority": "no", "is_honeypot": "no", "gt_score": 80,
        "liquidity_top3_usd": 5_000_000, "top10_pct": 40}


def item(rate=0.02, n=5, **onchain):
    return {"funding": {"median_pct": rate, "n_exchanges": n}, "onchain": {**SAFE, **onchain}}


class JudgeTest(unittest.TestCase):
    def test_annualized(self):
        self.assertAlmostEqual(annualized_pct(0.01), 10.95)

    def test_candidate(self):
        self.assertEqual(judge(item())[0], "候補")

    def test_negative_rate_is_watch(self):
        k, why = judge(item(rate=-0.02))
        self.assertEqual(k, "様子見")
        self.assertIn("負", why[0])

    def test_negative_note_mirror_apr(self):
        # 強く負のとき：逆向きの年率の目安を添え、借りる費用は見ていないと書く
        k, why = judge(item(rate=-0.05))
        self.assertEqual(k, "様子見")
        self.assertIn("無期限を買う側", why[0])
        self.assertIn("逆向きなら年率", why[0])

    def test_negative_note_small_no_mirror(self):
        k, why = judge(item(rate=-0.005))
        self.assertIn("無期限を買う側", why[0])
        self.assertNotIn("逆向きなら年率", why[0])

    def test_negative_history_best_venue(self):
        it = item()
        it["history"] = {"days": 7, "binance": {"apr_pct": -20.0, "positive_share": 0.1, "n": 42}}
        k, why = judge(it)
        self.assertEqual(k, "様子見")
        self.assertIn("負なので", why[0])
        self.assertIn("逆向きなら年率 20.0%", why[0])

    def test_positive_low_has_no_negative_note(self):
        k, why = judge(item(rate=0.005))
        self.assertNotIn("負なので", why[0])

    def test_mint_authority_excluded(self):
        self.assertEqual(judge(item(mint_authority="yes"))[0], "除外")

    def test_bridged_mint_authority_is_watch(self):
        it = item(mint_authority="yes")
        it["other_chains"] = ["ethereum"]
        k, why = judge(it)
        self.assertEqual(k, "様子見")
        self.assertIn("橋渡し", why[-1])

    def test_low_liquidity_excluded(self):
        self.assertEqual(judge(item(liquidity_top3_usd=50_000))[0], "除外")

    def test_mid_liquidity_watch(self):
        self.assertEqual(judge(item(liquidity_top3_usd=500_000))[0], "様子見")

    def test_no_funding_excluded(self):
        self.assertEqual(judge({"funding": None, "onchain": SAFE})[0], "除外")

    def test_uses_smaller_of_median_and_oi_weighted(self):
        it = item(rate=0.03)
        it["funding"]["oi_weighted_pct"] = 0.002
        self.assertEqual(judge(it)[0], "様子見")

    def test_apr_with_intervals(self):
        it = item()
        it["funding"].update({"apr_oi_weighted_known_pct": 25.0, "apr_median_known_pct": 15.0, "apr_coverage_oi_share": 0.6})
        self.assertEqual(judge(it)[0], "候補")
        it["funding"]["apr_median_known_pct"] = 5.0
        self.assertEqual(judge(it)[0], "様子見")

    def test_baseline_rate_is_not_candidate(self):
        it = item()
        it["funding"].update({"apr_oi_weighted_known_pct": 10.95, "apr_median_known_pct": 10.95, "apr_coverage_oi_share": 0.6})
        self.assertEqual(judge(it)[0], "様子見")

    def test_low_history_is_watch(self):
        it = item()
        it["funding"].update({"apr_oi_weighted_known_pct": 30.0, "apr_median_known_pct": 30.0, "apr_coverage_oi_share": 0.6})
        it["history"] = {"days": 7, "binance": {"apr_pct": 8.0, "n": 42, "positive_share": 0.9}}
        self.assertEqual(judge(it)[0], "様子見")

    def test_best_venue_history_is_candidate(self):
        it = item()
        it["funding"].update({"apr_oi_weighted_known_pct": 12.0, "apr_median_known_pct": 11.0, "apr_coverage_oi_share": 0.6})
        it["history"] = {"days": 7, "binance": {"apr_pct": 30.0, "n": 42, "positive_share": 0.95},
                         "bybit": {"apr_pct": 11.0, "n": 42, "positive_share": 1.0}}
        k, why = judge(it)
        self.assertEqual(k, "候補")
        self.assertIn("binance", why[0])

    def test_flipping_sign_is_watch(self):
        it = item()
        it["history"] = {"days": 7, "binance": {"apr_pct": 30.0, "n": 42, "positive_share": 0.5}}
        self.assertEqual(judge(it)[0], "様子見")

    def test_low_interval_coverage_watch(self):
        it = item()
        it["funding"].update({"apr_oi_weighted_known_pct": 25.0, "apr_median_known_pct": 25.0, "apr_coverage_oi_share": 0.1})
        k, why = judge(it)
        self.assertEqual(k, "様子見")
        self.assertIn("間隔", why[0])

    def test_onchain_error_watch(self):
        self.assertEqual(judge({"funding": {"median_pct": 0.02, "n_exchanges": 5}, "onchain": {"error": "x"}})[0], "様子見")


if __name__ == "__main__":
    unittest.main()
