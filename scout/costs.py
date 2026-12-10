"""費用のざっくりの見込み。売買はしない、計算だけ。
- 往復（入って出る）で、DEX 2回・先物 2回。
- 先物の手数料（成行＝taker、一番下の段の口座）：取引所ごと。出典は docs/src/fee-*.md。
  確かめられた物：Bybit 0.055%（無期限、VIP 0）、Hyperliquid 0.045%（Perps の Base rate、tier 0）。
  Binance は公開ページが読めず（2026-12-10）、仮の 0.05% のまま【未確認】。
  Bybit の「Innovation Zone」の無期限は taker 0.11%（同じページ）。小さめの銘柄がそこに入るかは見ていない【未確認】。
- DEX の手数料：プールごとに違うが、GeckoTerminal のプールの値に手数料の欄が無い。仮の 0.25%。
- DEX の滑り：x*y=k の形と見なし、買う額 N に対して 価格の動き ≈ N / (流動性/2)。
  集中流動性（CLMM・DLMM）のプールでは、同じ流動性でも今の値の近くに厚く置かれていれば滑りはもっと小さく、
  値が置かれた幅の外へ出れば大きい。向きも大きさも x*y=k からは分からないので、そう印を付けて出す。"""

from scout.config import CONFIG, DEFAULTS

# 値は scout/config.py の環境変数で変えられる（決定2）。既定：DEX 0.25%、取引所が分からないときの先物 0.05%、
# 取引所ごとの先物は Bybit 0.055%（docs/src/fee-bybit.md）・Hyperliquid 0.045%（docs/src/fee-hyperliquid.md）。
# Binance は未確認なので取引所ごとの表に入れず、分からないときの値を使う
DEX_FEE = CONFIG["dex_fee_pct"] / 100
CEX_TAKER = CONFIG["cex_taker_pct"] / 100
CEX_TAKER_BY_VENUE = {k: v / 100 for k, v in CONFIG["cex_taker_by_venue_pct"].items()}
# 公開ページで確かめた値（既定のまま変えていない取引所だけ「確かめた」と出す）
_VERIFIED = {k: v / 100 for k, v in DEFAULTS["cex_taker_by_venue_pct"].items()}

# GeckoTerminal の DEX の id（/networks/solana/dexes で 2026-12-10 に確かめた id）→ プールの形
CONCENTRATED = {"raydium-clmm", "pancakeswap-v3-solana", "saros-dlmm", "meteora-dlmm-pro"}  # 名前に CLMM・V3・DLMM が入る
# "raydium"（AMM v4・CPMM の見込み）、"orca"（Whirlpool＝集中流動性の見込み）、"meteora"（DLMM の見込み）などは
# id の名前だけでは形が分からない【推測】ので「分からない」に入れる


def pool_kind(dex_id):
    if dex_id in CONCENTRATED:
        return "集中流動性"
    return "分からない"


def cex_taker(venue=None):
    """(率, 公開ページで確かめたか)。設定で変えた値は「確かめた」に入れない。"""
    if venue in CEX_TAKER_BY_VENUE:
        v = CEX_TAKER_BY_VENUE[venue]
        return v, _VERIFIED.get(venue) == v
    return CEX_TAKER, False


def round_trip_cost_frac(notional_usd, top_pool_liq_usd, venue=None):
    if not top_pool_liq_usd:
        return None
    impact = notional_usd / (top_pool_liq_usd / 2)
    return 2 * (impact + DEX_FEE) + 2 * cex_taker(venue)[0]


def breakeven_days(notional_usd, top_pool_liq_usd, apr_pct, venue=None):
    c = round_trip_cost_frac(notional_usd, top_pool_liq_usd, venue)
    if c is None or not apr_pct or apr_pct <= 0:
        return None
    return c / (apr_pct / 100 / 365)
