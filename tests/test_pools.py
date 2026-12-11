"""プールの値段のずれで外す決まり（scout/pools.py）のテスト。ネットにはつながない。
値の形は 12/10 17時台に GeckoTerminal から取った VIRTUAL のプールに合わせた（数字は丸めた例）。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from scout.pools import split_by_price, token_price_in_pool  # noqa: E402
from scout.memo import dropped_pool_lines  # noqa: E402

ADDR = "VIRT"


def pool(name, side, px, reserve, vol=0.0, dex="meteora"):
    other = "solana_OTHER"
    rel = {"base_token": {"data": {"id": f"solana_{ADDR}" if side == "base" else other}},
           "quote_token": {"data": {"id": f"solana_{ADDR}" if side == "quote" else other}},
           "dex": {"data": {"id": dex}}}
    a = {"name": name, "reserve_in_usd": str(reserve), "volume_usd": {"h24": str(vol)},
         "base_token_price_usd": str(px if side == "base" else 0.00001),
         "quote_token_price_usd": str(px if side == "quote" else 0.00001)}
    return {"attributes": a, "relationships": rel}


class TestPools(unittest.TestCase):
    def test_price_side(self):
        self.assertAlmostEqual(token_price_in_pool(pool("V / SOL", "base", 0.27, 1), ADDR), 0.27)
        self.assertAlmostEqual(token_price_in_pool(pool("KAI / V", "quote", 1.30, 1), ADDR), 1.30)
        self.assertIsNone(token_price_in_pool({"attributes": {}, "relationships": {}}, ADDR))

    def test_drop_stale_pool(self):
        ps = [pool("KAI / V", "quote", 1.30, 99_182_802, 0, "virtuals-solana"),
              pool("V / SOL", "base", 0.2748, 525_835, 38_090)]
        kept, dropped = split_by_price(ps, ADDR, 0.2719)
        self.assertEqual([p["attributes"]["name"] for p in kept], ["V / SOL"])
        self.assertEqual(len(dropped), 1)
        self.assertEqual(dropped[0]["dex"], "virtuals-solana")
        self.assertGreater(dropped[0]["price_dev_pct"], 300)

    def test_keep_when_unknown(self):
        ps = [pool("KAI / V", "quote", 1.30, 99_182_802)]
        self.assertEqual(len(split_by_price(ps, ADDR, None)[0]), 1)  # CoinGecko の値段が無い
        self.assertEqual(len(split_by_price(ps, "OTHERADDR", 0.27)[0]), 1)  # プールの中の値段が分からない

    def test_memo_lines(self):
        _, dropped = split_by_price([pool("KAI / V", "quote", 1.30, 99_182_802, 0, "virtuals-solana")], ADDR, 0.2719)
        L = dropped_pool_lines([{"symbol": "VIRTUAL", "onchain": {"pools_dropped_price": dropped}}])
        self.assertTrue(L[0].startswith("## Pools dropped from liquidity"))
        self.assertIn("VIRTUAL: KAI / V (virtuals-solana)", L[2])
        self.assertEqual(dropped_pool_lines([{"symbol": "X", "onchain": {}}]), [])


if __name__ == "__main__":
    unittest.main()
