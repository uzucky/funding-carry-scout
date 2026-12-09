# 作業メモ（朝に読む用）

## 2026-12-09 夜 第1段：資金調達率の取得と、単位・間隔の確かめ

### 5行のまとめ
1. CoinGecko の `/derivatives` は鍵なしでも取れ、BTC・ETH・SOL の無期限は合わせて425行（BTC 150・ETH 146・SOL 129）。1ページは最大250行なので、ページ送りが要る（最初は送らずに250行で切れていた）。
2. **単位：CoinGecko の `funding_rate` は「%」と見てよい【推測・強い】。** 同じ MEXC の BTC_USDT で、CoinGecko 0.0022 に対し MEXC の公開 API は 0.000022（割合）で、ちょうど100倍。SOL も約100倍（-0.006 対 -0.0000590）。CoinGecko の文書には単位の記載が無い【確認済み：docs の derivatives-tickers.md の説明は「Derivative funding rate」だけ】。
3. **間隔：** Binance・Bybit・OKX・Gate・MEXC の5か所で、BTC・ETH・SOL はどれも8時間ごと【確認済み：各取引所の公開 API。data/intervals.json】。CoinGecko の値に間隔は付かないので、年率に直すには取引所ごとの間隔が要る。Hyperliquid（1時間ごとと言われる）は未確認。
4. **注意：** CoinGecko の値は丸められている（MEXC の ETH は -0.0002% だが CoinGecko は 0.0、符号が消える）。また Globe (Derivatives) が3銘柄とも -0.3333…% という外れ値を出しており、判定の前に外れ値を除く決まりが要る。
5. **`/derivatives/underlyings`（銘柄ごとにまとめた資金調達率）は有料の Analyst プラン以上でだけ使える**（鍵なしで 401。文書にも「Analyst Plan and Above」）。無料（Demo）の鍵では使えない見込み【推測：鍵で試していない】。

### 鍵（COINGECKO_API_KEY）
- ~/.zshenv（12/9 22:09 更新）に名前はあるが、値は5文字で英数字以外を含み、鍵の形ではない（仮の文字の見込み）。値は見ていない。
- そのため、今回は鍵なしの公開 API で動かした。鍵での疎通確認は未。

### 次の段の候補（Solana 側）
- CoinGecko の onchain（GeckoTerminal）系で、Solana のプールの流動性（reserve_in_usd）と出来高を取る。鍵なし・Demo で使える範囲を先に文書で確かめる。
- 安全性：上場からの日数・プールの数・流動性の集中を指標の候補にする。

### 出典
- CoinGecko 文書：docs/src/ に保存（derivatives-tickers / derivatives-underlyings / derivatives-underlyings-list / derivatives-exchanges-id）
- 取得した生データ：data/step1-*.json、data/intervals.json（data/raw/ はコミットしない）
