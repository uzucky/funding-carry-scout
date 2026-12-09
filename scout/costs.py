"""費用のざっくりの見込み（仮の値。朝に確かめてほしいこと）。売買はしない、計算だけ。
- DEX の滑り：一番大きいプールを「x*y=k の形」と見なし、買う額 N に対して 価格の動き ≈ N / (流動性/2)。
  集中流動性（CLMM）のプールでは実際は違う【推測】。
- 手数料：DEX のスワップ 0.25%、取引所の先物の成行 0.05%（どちらも仮の値。プールや取引所で違う）。
- 往復（入って出る）で、DEX 2回・先物 2回。"""

DEX_FEE = 0.0025
CEX_TAKER = 0.0005


def round_trip_cost_frac(notional_usd, top_pool_liq_usd):
    if not top_pool_liq_usd:
        return None
    impact = notional_usd / (top_pool_liq_usd / 2)
    return 2 * (impact + DEX_FEE) + 2 * CEX_TAKER


def breakeven_days(notional_usd, top_pool_liq_usd, apr_pct):
    c = round_trip_cost_frac(notional_usd, top_pool_liq_usd)
    if c is None or not apr_pct or apr_pct <= 0:
        return None
    return c / (apr_pct / 100 / 365)
