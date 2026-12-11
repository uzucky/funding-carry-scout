"""費用のざっくりの見込み。売買はしない、計算だけ。
- 往復（入って出る）で、DEX 2回・先物 2回。
- 先物の手数料（成行＝taker、一番下の段の口座）：取引所ごと。出典は docs/src/fee-*.md。
  確かめられた物：Bybit 0.055%（無期限、VIP 0）、Hyperliquid 0.045%（Perps の Base rate、tier 0）。
  Binance は公開ページが読めず（2026-12-10）、仮の 0.05% のまま【未確認】。
  Bybit の「Innovation Zone」の無期限は taker 0.11%（同じページ、VIP 0。2026-12-11 に確かめた）。どの銘柄がそこに入るかは
  Bybit の instruments-info の symbolType（data/bybit-innovation.json、step1b で取る）で見る。
- DEX の手数料：プールごとに違うが、GeckoTerminal のプールの値に手数料の欄が無い。仮の 0.25%。
- DEX の滑り：x*y=k の形と見なし、買う額 N に対して 価格の動き ≈ N / (流動性/2)。
  集中流動性（CLMM・DLMM）のプールでは、同じ流動性でも今の値の近くに厚く置かれていれば滑りはもっと小さく、
  値が置かれた幅の外へ出れば大きい。向きも大きさも x*y=k からは分からないので、そう印を付けて出す。"""

import json
import os

from scout.config import CONFIG, DEFAULTS

# Bybit の Innovation Zone の無期限（taker、VIP 0）。docs/src/fee-bybit.md
BYBIT_INNOVATION_TAKER = 0.0011
_INN_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "bybit-innovation.json")
try:
    BYBIT_INNOVATION = set(json.load(open(_INN_PATH))["base_coins"])
except (OSError, ValueError, KeyError):
    BYBIT_INNOVATION = None  # 一覧が無い：区分は確かめていないと前提に書く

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
        return "concentrated"
    return "unknown"


# 先物の手数料の出どころ（決定2：各結果の横に前提を出す）
SOURCE_LABEL = {
    "verified": "exchange's own rate, checked on its public fee page",
    "override": "value set via SCOUT_CEX_TAKER_BY_VENUE",
    "fallback": "default used when the exchange's rate is unknown",
    "fallback_override": "value used when the exchange's rate is unknown, set via SCOUT_CEX_TAKER_PCT",
    "verified_innovation": "Bybit Innovation Zone rate, checked on its public fee page; zone from Bybit's instruments API",
    "verified_zone_unknown": "exchange's own rate, checked on its public fee page; Innovation Zone (0.110%) not checked",
}


def cex_taker_source(venue=None, symbol=None):
    """(率, 出どころ)。出どころは SOURCE_LABEL の鍵。symbol を渡すと Bybit の Innovation Zone を見る。"""
    if venue in CEX_TAKER_BY_VENUE:
        v = CEX_TAKER_BY_VENUE[venue]
        if _VERIFIED.get(venue) != v:
            return v, "override"
        if venue == "bybit" and symbol is not None:
            if BYBIT_INNOVATION is None:
                return v, "verified_zone_unknown"
            if symbol in BYBIT_INNOVATION:
                return BYBIT_INNOVATION_TAKER, "verified_innovation"
        return v, "verified"
    default = DEFAULTS["cex_taker_pct"] / 100
    return CEX_TAKER, ("fallback" if abs(CEX_TAKER - default) < 1e-12 else "fallback_override")


def cex_taker(venue=None, symbol=None):
    """(率, 公開ページで確かめたか)。設定で変えた値は「確かめた」に入れない。"""
    v, src = cex_taker_source(venue, symbol)
    return v, src.startswith("verified")


def dex_fee_source():
    """(率, 既定のままか)。既定の 0.25% は仮の値（プールごとの手数料は取れていない）。"""
    return DEX_FEE, abs(DEX_FEE - DEFAULTS["dex_fee_pct"] / 100) < 1e-12


def assumptions_text(venue=None, symbol=None):
    """各結果の横に出す前提の1行（決定2）。"""
    d, d_default = dex_fee_source()
    c, src = cex_taker_source(venue, symbol)
    dex_note = "default, provisional" if d_default else "value set via SCOUT_DEX_FEE_PCT"
    return (f"Assumptions: DEX {d*100:.3f}% ({dex_note}) x2, perp {c*100:.3f}% ({venue or 'exchange unknown'}, "
            f"{SOURCE_LABEL[src]}) x2, round trip (entry and exit)")


def round_trip_cost_frac(notional_usd, top_pool_liq_usd, venue=None, symbol=None):
    if not top_pool_liq_usd:
        return None
    impact = notional_usd / (top_pool_liq_usd / 2)
    return 2 * (impact + DEX_FEE) + 2 * cex_taker(venue, symbol)[0]


def breakeven_days(notional_usd, top_pool_liq_usd, apr_pct, venue=None, symbol=None):
    c = round_trip_cost_frac(notional_usd, top_pool_liq_usd, venue, symbol)
    if c is None or not apr_pct or apr_pct <= 0:
        return None
    return c / (apr_pct / 100 / 365)
