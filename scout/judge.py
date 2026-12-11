"""第3段：判定（候補／様子見／除外）。売買の指示ではなく、調べる順番を決めるための仕分け。

考え方（キャリー）：資金調達率が正なら、無期限を売る側が払いを受ける。Solana の DEX で現物を買い、
同じ量の無期限を売ると、値動きをおおむね打ち消して払いだけを受ける形になる。負のときは逆向き
（現物を借りて売る）が要り、DEX の現物だけでは組めないので候補にしない。
決まりの数（しきい値）は仮の値。根拠と変え方は NOTES.md に書く。"""

INTERVAL_H_DEFAULT = 8  # 12/9 に主な5取引所で8時間と確かめた。取引所ごとの間隔はまだ使っていない
MIN_CARRY_PCT_PER_8H = 0.01   # 0.01%/8h ≒ 年 10.95%
from scout.config import CONFIG  # noqa: E402

MIN_APR_PCT = CONFIG["min_apr_pct"]  # 年率の下限（既定15%、SCOUT_MIN_APR_PCT で変えられる）。0.01%/8h（年 10.95%）は多くの取引所の「金利の部分」の既定値で、
                              # 12/9 は多くの銘柄がちょうどこの値だった。既定値を超える分を見るため、上に余白を取った（仮の値）
MIN_POSITIVE_SHARE = 0.7      # 過去7日で、正だった回の割合の下限
MIN_COVERAGE = 0.3            # 間隔の分かる市場が建玉に占める割合の下限
MIN_LIQ_TOP3_USD = CONFIG["min_liq_usd"]  # DEX の上位3プールの流動性の合計（既定 $1M、SCOUT_MIN_LIQ_USD）
HARD_MIN_LIQ_USD = 100_000
MIN_EXCHANGES = 3
MIN_GT_SCORE = 50
MAX_TOP10_PCT = 90


def annualized_pct(rate_pct_per_period, interval_h=INTERVAL_H_DEFAULT):
    return rate_pct_per_period * (24 / interval_h) * 365


NEG_MARK = "Negative funding"  # メモが「負の資金調達率」の銘柄を数えるときの目印


def negative_note(apr):
    """年率が負のときに理由へ足す文。負なら払いを受けるのは無期限を買う側で、DEX の現物だけでは組めない。
    逆向き（現物を借りて売り、無期限を買う）は借りる費用・借りられる量を見ていないので扱わない（12/10 弱点3）。"""
    if apr is None or apr >= 0:
        return ""
    s = f". {NEG_MARK}: the perp long side receives the payment. The reverse trade (borrow and sell spot) cannot be built with DEX spot and is not covered"
    if -apr >= MIN_APR_PCT:
        s += f" (the reverse trade would be {-apr:.1f}% APR, but borrow cost and borrowable size are not checked)"
    return s


def judge(item):
    """item は step2 の1件。戻り値は (区分, 理由の一覧)。"""
    f = item.get("funding") or {}
    o = item.get("onchain") or {}
    reasons = []
    if not f:
        return "exclude", ["no perpetual funding rate"]
    if not o or "error" in o:
        return "watch", ["could not fetch Solana-side data"]
    # 除外：安全性
    bridged = bool(item.get("other_chains"))
    if o.get("mint_authority") == "yes" and not bridged:
        reasons.append("mint authority still enabled")
    if o.get("freeze_authority") == "yes":
        reasons.append("freeze authority still enabled")
    if o.get("is_honeypot") == "yes":
        reasons.append("flagged as a honeypot (cannot sell)")
    if (o.get("liquidity_top3_usd") or 0) < HARD_MIN_LIQ_USD:
        reasons.append(f"DEX liquidity below ${HARD_MIN_LIQ_USD:,}")
    if o.get("gt_score") is not None and o["gt_score"] < MIN_GT_SCORE and not bridged:
        reasons.append(f"GeckoTerminal score below {MIN_GT_SCORE}")
    if reasons:
        return "exclude", reasons
    # 12/9 の取得で、中央値が多くの銘柄でちょうど +0.0050% にそろっていた。Binance などが4時間ごとに
    # 払う銘柄で、8時間と見なすと年率が半分に出ていた（NOTES.md）
    soft = []
    rate, apr, venue = None, None, None
    hist = item.get("history") or {}
    hv = {k: v for k, v in hist.items() if k != "days" and isinstance(v, dict) and v.get("apr_pct") is not None}
    if hv:
        # 12/9 夜の直し2：取引所ごとに払われる率が大きく違った（ZEREBRO の過去7日：Binance +29.9%・Bybit +11.0%）。
        # 組み立ては1か所で行うので、一番良い取引所の「過去7日に実際に払われた率」で判定する
        venue, best = max(hv.items(), key=lambda kv: kv[1]["apr_pct"])
        apr = best["apr_pct"]
        if apr < MIN_APR_PCT:
            soft.append(f"best venue ({venue}): past-{hist.get('days')}-day APR {apr:+.1f}% is below {MIN_APR_PCT:g}%" + negative_note(apr))
        elif (best.get("positive_share") or 0) < MIN_POSITIVE_SHARE:
            soft.append(f"{venue}, past {hist.get('days')} days: positive payments {best['positive_share']:.0%} (below {MIN_POSITIVE_SHARE:.0%})")
    elif "apr_oi_weighted_known_pct" in f:
        # 履歴が無いとき：取引所ごとの間隔で年率に直し、建玉加重と中央値の小さい方（控えめな方）で判定する
        a1, a2 = f.get("apr_oi_weighted_known_pct"), f.get("apr_median_known_pct")
        if a1 is None or a2 is None or f.get("apr_coverage_oi_share", 0) < MIN_COVERAGE:
            soft.append(f"markets with a known payment interval are below {MIN_COVERAGE:.0%} of open interest ({f.get('apr_coverage_oi_share', 0):.0%}), so no APR")
        else:
            apr = min(a1, a2)
            if apr < MIN_APR_PCT:
                soft.append(f"APR (conservative) {apr:+.1f}% is below {MIN_APR_PCT:g}%" + negative_note(apr))
    else:  # 間隔の情報が無い古いデータ：8時間と仮定
        rate = min(f["median_pct"], f["oi_weighted_pct"]) if f.get("oi_weighted_pct") is not None else f["median_pct"]
        apr = annualized_pct(rate)
        if rate < MIN_CARRY_PCT_PER_8H:
            soft.append(f"funding rate (lower of median and OI-weighted) {rate:+.4f}%/8h ({apr:+.1f}% APR) is below {MIN_CARRY_PCT_PER_8H}%" +
                        negative_note(apr))
    if (o.get("liquidity_top3_usd") or 0) < MIN_LIQ_TOP3_USD:
        soft.append(f"DEX liquidity (top 3) below ${MIN_LIQ_TOP3_USD:,.0f}")
    if f.get("n_exchanges", 0) < MIN_EXCHANGES:
        soft.append(f"fewer than {MIN_EXCHANGES} exchanges list the perpetual")
    if o.get("top10_pct") and o["top10_pct"] > MAX_TOP10_PCT:
        soft.append(f"top 10 holders own over {MAX_TOP10_PCT}%")
    if bridged and (o.get("mint_authority") == "yes" or (o.get("gt_score") or 100) < MIN_GT_SCORE):
        soft.append(f"bridged token (also has addresses on {', '.join(item['other_chains'][:3])}); mint authority and score belong to the bridge, so not excluded")
    if soft:
        return "watch", soft
    head = (f"{venue} past-{hist.get('days')}-day APR {apr:+.1f}% (actually paid, {hv[venue]['positive_share']:.0%} of payments positive)" if venue
            else f"APR (annualized with each exchange's interval, lower of OI-weighted and median) {apr:+.1f}%" if rate is None
            else f"funding rate (lower of median and OI-weighted) {rate:+.4f}%/8h ({apr:+.1f}% APR, assuming every 8 hours)")
    return "candidate", [head,
                        f"DEX liquidity (top 3) ${o['liquidity_top3_usd']/1e6:.1f}M", f"{f['n_exchanges']} exchanges"]
