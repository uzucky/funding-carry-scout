"""プールの値の確かめ（ネットにはつながない。テストしやすいように step2 から分けた）。

12/10 17時台：VIRTUAL の Solana の DEX 流動性が $100M と出た。原因は KAI / VIRTUAL のプール
（virtuals-solana、24時間の取引0件）で、そのプールの中の VIRTUAL の値段が $1.30 と、CoinGecko の値段
（$0.27）の約4.8倍になっていたこと。古い値段で reserve_in_usd が膨らんでいた。
そこで、プールの中の「調べている銘柄の値段」が CoinGecko の値段から大きく離れたプールは、流動性の合計から外す。
"""

MAX_PRICE_DEV = 0.5  # 値段のずれの上限（50%）。仮の値。


def token_price_in_pool(pool, addr):
    """プールの中の、住所 addr の銘柄の値段（ドル）。分からなければ None。"""
    a = pool.get("attributes") or {}
    rel = pool.get("relationships") or {}
    tid = f"solana_{addr}"
    for side in ("base_token", "quote_token"):
        if ((rel.get(side) or {}).get("data") or {}).get("id") == tid:
            v = a.get(f"{side}_price_usd")
            try:
                return float(v) if v is not None else None
            except (TypeError, ValueError):
                return None
    return None


def split_by_price(pools, addr, ref_price, max_dev=MAX_PRICE_DEV):
    """(使うプール, 外したプールの説明の一覧) を返す。
    ref_price が無い・プールの値段が分からないときは外さない（確かめられない物を落とさない）。"""
    kept, dropped = [], []
    for p in pools:
        px = token_price_in_pool(p, addr)
        if ref_price and px is not None and ref_price > 0:
            dev = abs(px - ref_price) / ref_price
            if dev > max_dev:
                a = p.get("attributes") or {}
                dropped.append({"name": a.get("name"),
                                "dex": (((p.get("relationships") or {}).get("dex") or {}).get("data") or {}).get("id"),
                                "reserve_in_usd": float(a.get("reserve_in_usd") or 0),
                                "price_in_pool_usd": px, "ref_price_usd": ref_price,
                                "price_dev_pct": round(dev * 100, 1),
                                "volume_24h_usd": float((a.get("volume_usd") or {}).get("h24") or 0)})
                continue
        kept.append(p)
    return kept, dropped
