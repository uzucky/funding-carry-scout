"""出典表示（規定）と、エージェントの指示文に費用の見込みと前提が届くかのテスト。"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scout import agent, memo  # noqa: E402

ITEM = {"symbol": "TST", "name": "Test", "coin_id": "test", "solana_address": "So1",
        "funding": {"n_exchanges": 4, "total_oi_usd": 5e6, "apr_oi_weighted_known_pct": 30.0,
                    "apr_median_known_pct": 25.0, "apr_coverage_oi_share": 0.9,
                    "top_oi_market": "Bybit", "top_oi_symbol": "TSTUSDT", "top_oi_rate_pct": 0.01},
        "history": {"bybit": {"apr_pct": 30.0, "n": 42, "positive_share": 0.9, "interval_h_observed": 4}},
        "onchain": {"liquidity_top_pool_usd": 2_000_000, "liquidity_top3_usd": 3_000_000, "gt_score": 80,
                    "top_pool": "TST/SOL", "top_pool_dex": "raydium", "n_pools": 5, "dex_volume_24h_usd": 1e6,
                    "mint_authority": "no", "freeze_authority": "no", "is_honeypot": "no", "top10_pct": 20}}


class AttributionTest(unittest.TestCase):
    def test_attribution_names_both_sources(self):
        # CoinGecko の attribution guide の承認済みの書き方（リンク付き）
        self.assertIn("Data provided by [CoinGecko](https://www.coingecko.com)", memo.ATTRIBUTION)
        self.assertIn("On-chain data provided by [GeckoTerminal](https://www.geckoterminal.com)", memo.ATTRIBUTION)

    def test_cost_summary_has_assumptions(self):
        cs = memo.cost_summary(ITEM)
        self.assertEqual(cs["venue"], "bybit")
        self.assertTrue(any("bybit" in a for a in cs["assumptions"]))
        self.assertEqual([z["notional_usd"] for z in cs["sizes"]], [1_000, 10_000])
        self.assertIsNone(memo.cost_summary({"onchain": {}}))

    def test_cost_line_unchanged_shape(self):
        line = memo._cost_line(ITEM)
        self.assertTrue(line.startswith("- Cost estimate (assuming bybit's past-7-day APR of +30.0% continues)"))
        self.assertIn("Assumptions", line)

    def test_agent_payload_carries_cost_and_attribution(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "step2-x.json")
            with open(p, "w") as fh:
                json.dump({"fetched_at": "t", "items": [ITEM]}, fh)
            _, rows = agent.build_payload(p)
        self.assertEqual(len(rows), 1)
        self.assertIsNotNone(rows[0]["cost_estimate"])
        self.assertIn("assumptions", rows[0]["cost_estimate"])
        self.assertIn("attribution", agent.SYSTEM)


if __name__ == "__main__":
    unittest.main()
