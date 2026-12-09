# 作業メモ（朝に読む用）

## 朝に読む要点（2026-12-10 8時台の毎時の回の後）

- **できたこと：** 資金調達率の取得（CoinGecko）→ Solana の DEX の流動性・安全性 → 判定（候補／様子見／除外）→ 出典つきのメモ → 費用の見込み → Claude に渡す指示文、まで一通り動く。ローカルだけ（GitHub へは送っていない）。テスト28本が通る。
- **結果：** out/memo-2026-12-09T223232.md（12/9 夜の版）。60銘柄で候補5（ZEREBRO・BAN・ARC・STONK・JELLYJELLY）。**売買の勧めではない。**
- **12/10 朝の回：** 費用の見込みに、取引所ごとの先物の手数料（Bybit 0.055%・Hyperliquid 0.045% は公開ページで確認、Binance は未確認）と、履歴から見た払いの間隔、プールの形の印を入れた。
- **一番の学び：** CoinGecko の資金調達率は「その取引所の1回分の %」。Binance の小さめの銘柄は4時間ごとなので、8時間と見なすと年率が半分に出る。取引所ごとに払われる率も大きく違う。
- **鍵：** ~/.zshenv の鍵は Pro の鍵。値は表示・記録・コミットしていない（ファイル全体を鍵の文字列で探して0件）。

## 次にやること（毎時の予約が上から1つずつ進める。済んだら消して、下の作業メモに結果を書く）

1. 提出の規定：Superteam Earn の CoinGecko × Superteam「Long Tail」の公開ページを読み、提出物・審査の観点・締切を、出典の URL つきで要点だけ書く（読めなければ「読めず」と書く）。
2. README の英語版と、エージェントの説明文（何を読み、何を判定し、何を出すか。売買しないこと）。
3. デモの出力：python3 scout/step2_universe.py → memo.py → agent.py（API は呼ばない）を1回通し、out/ に最新を置き、3分動画の台本の下書きを docs/demo-script.md に書く。
4. 弱点の残り（作業メモの「分かった弱点」）から1つ。
5. 費用の残り：Binance の先物の手数料を確かめる（公開ページは curl で中身が返らなかった。公開 API に手数料の一覧があるかを文書で探す）。Bybit の Innovation Zone（taker 0.11%）に候補の銘柄が入るかを確かめる。GeckoTerminal の "raydium"・"orca"・"meteora" の id がどの形のプールかを確かめる（プールの住所から各 DEX のプログラムを引く、など）。

## 朝に確かめてほしいこと（私が仮に決めた所）

1. 判定のしきい値（年率15%、DEX 流動性 $1M、正の回70% など）。どれも仮の値（scout/judge.py の頭）。
2. 費用の仮の値（DEX の手数料 0.25%、Binance の先物 0.05%、滑りは x*y=k と見なす）。Bybit・Hyperliquid の先物は 12/10 に公開ページで確かめた値に替えた。
3. エージェントの層で API を呼ぶか（scout/agent.py --run。Anthropic の API の費用がかかるので、まだ呼んでいない）。
4. 公開リポジトリにするか・いつか（提出に要る。今はローカルだけ）。
5. 提出の規定（Superteam Earn のページ）は、私はまだ読んでいない。依頼文の写しだけ。
6. 費用：DEX の手数料は仮の 0.25% のまま（GeckoTerminal のプールの値に手数料の欄が無い）。Binance の先物は仮の 0.05%（未確認）。集中流動性のプールの滑りは、x*y=k の見込みに印を付けるだけで、別の計算はしていない（向きも大きさも、プールの中の置かれ方が要る）。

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

## 2026-12-09 夜（続き） 第2〜4段：Solana 側・判定・メモ

### 鍵
- 22:13 に ~/.zshenv の COINGECKO_API_KEY が鍵の形（英数字27文字）に替わった。値は見ていない。
- **この鍵は Pro の鍵だった**：api.coingecko.com に送ると「Pro の鍵なら pro-api.coingecko.com へ」と返され、pro-api.coingecko.com と `x-cg-pro-api-key` で /ping が通った。道具は /ping で Pro か Demo かを見分ける（COINGECKO_PLAN=auto）。
- Pro の鍵で `/derivatives/underlyings` も取れた。ただしその funding_rate の集め方は文書に無く、BTC は行の建玉加重平均に近い（-0.00049 対 -0.00054）が、ETH・SOL は合わない。今は使わず、行（取引所ごと）から自分で集める。

### 一番大きな学び：年率は取引所ごとの間隔で直さないと半分に出る
- CoinGecko の `funding_rate` は「その取引所の1回分の率（%）」。Hyperliquid の FARTCOIN は公式 API で 0.0000125/時、CoinGecko で 0.00125（%）と一致した。Hyperliquid は1時間ごと（公式の文書）。
- **Binance の fundingInfo に載る 842 銘柄のうち 466 銘柄が4時間ごと**（8時間 371・1時間 5。fundingInfo が全銘柄を載せるかは未確認）。BTC・ETH・SOL は8時間だが、Solana の小さめの銘柄（FARTCOIN・WIF・JUP・PUMP・TRUMP など）は4時間だった。
- 最初は全部8時間と見なしていたため、多くの銘柄の中央値がちょうど +0.0050%（年 5.5%）にそろって見えた。4時間で直すと年 10.95%＝「金利の部分」の既定値（0.01%/8h 相当）にそろう。つまり**多くの銘柄は既定値どおりで、上乗せが無い**。
- 間隔が取れる市場：Binance・Bybit・Gate（一覧）、OKX・MEXC（銘柄ごと）、Hyperliquid（1時間）。ほかの市場（OrangeX・Tapbit など）は間隔が分からないので年率から外し、「間隔が分かった建玉の割合」をメモに出す。30% 未満なら様子見。

### 第2〜4段でできた物
- scout/step2_universe.py：CoinGecko の Solana の銘柄（時価総額上位250 → 住所あり・安定通貨を除いて202）× /derivatives（2629行、無期限がある銘柄 102）→ 建玉の大きい60銘柄で、CoinGecko onchain の token info・top pools を取る。
- scout/judge.py：除外（mint・freeze の権限、honeypot、DEX 流動性10万ドル未満、GT 点数50未満）→ 様子見（年率15%未満、流動性100万ドル未満、取引所3か所未満、上位10の保有90%超、間隔の分かる建玉30%未満）→ 候補。しきい値は仮。tests/test_judge.py（この時点で12本。後の直しで16本）。
- scout/memo.py → out/memo-*.md（この版の結果は下の「直し2」の節）。

### 分かった弱点（次に直す）
1. **除外の「発行の権限」16件の多くは、橋渡しの銘柄（LINK・AAVE など、Wormhole で Solana に来た物）の見込み【推測】**。橋の仕組みが発行の権限を持つのは正常なので、本家の Solana 銘柄と分けて扱う必要がある。
2. GT 点数50未満の除外が19件で一番多い。橋渡しの銘柄は Solana 上の情報が薄く点数が低く出る見込み【推測】。
3. 正の資金調達率だけを候補にしている（DEX の現物を買い、無期限を売る形）。負の側は現物を借りる必要があり、今は様子見に入れている。
4. VIRTUAL の Solana の DEX 流動性が $100M と大きく出た。プールの流動性の値に変な物が混じっていないか、確かめていない。
5. 資金調達率は1回の取得（スナップショット）だけ。同じ値が続くかは見ていない。履歴（取引所の公開 API の過去の率）で平均を取るのが次の段。

### ハッカソンの提出に向けた残り（規定は依頼文の写し。Superteam Earn のページは未確認）
- エージェントの形（memo を読んで、Claude が銘柄ごとの説明と注意を書く、など）
- 公開リポジトリ（今はローカルだけ。GitHub へのプッシュはしない約束）、3分以内の動画、README、.env.example（済み）

## 2026-12-09 夜（続き2） 直し：橋渡しの銘柄と、過去7日の履歴

### 直したこと
- **橋渡しの銘柄**：CoinGecko の /coins/list で Solana のほかにも住所がある銘柄は、発行の権限・GT 点数で除外せず、様子見にして理由を書く（弱点1・2）。
- **過去7日の履歴**（scout/history.py）：年率が10%以上に見えた銘柄だけ、Binance と Bybit の公開 API で、過去7日に実際に払われた率を取る（弱点5）。
- **判定を「一番良い取引所」で見るように替えた**：同じ銘柄でも取引所で払われる率が大きく違った（ZEREBRO の過去7日：Binance +29.9%、Bybit +11.0%。FARTCOIN：Binance +6.5%、Bybit +5.5%）。組み立ては1か所の取引所で行うので、取引所をまたいだ最小で落とすのは厳しすぎた。正だった回が70%未満なら様子見。
- 判定のテストは16本で、通った（その後、費用のテスト4本を足し、合わせて20本）。

### 結果（out/memo-2026-12-09T223232.md）
- 60銘柄で、候補5・様子見33・除外22。
- 候補：ZEREBRO（Binance の過去7日 +29.9%）、BAN（Binance +26.0%）、ARC（Bybit +37.3%）、STONK（Bybit +22.6%）、JELLYJELLY（Binance +21.4%）。どれも DEX の流動性（上位3）は約 $2〜4M。
- 注意：候補でも、取引の手数料・DEX の価格の滑り・資金の移し替えの費用は入れていない。$2M の流動性では、大きな額は組めない。**売買の勧めではない。**

### 次の段の候補
1. 費用を入れる（往復の手数料と、DEX で一定額を買ったときの滑り。GeckoTerminal のプールの値から近似）
2. エージェントの形：memo と NOTES を材料に、Claude が銘柄ごとの説明を書く（出典の行を必ず添える）
3. 提出の物：公開リポジトリ（オーナーの了承の後）、3分以内の動画、README の英語版

## 2026-12-10 8時台（毎時の回）：費用の見込みの仕上げ

### 結果
- **先物の手数料（成行、一番下の段の口座）：** Bybit の無期限 0.0550%【確認済み：https://www.bybit.com/en/help-center/article/Trading-Fee-Structure の VIP 0】、Hyperliquid の Perps 0.045%【確認済み：https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees の Base rate・tier 0】。抜き書きは docs/src/fee-bybit.md・fee-hyperliquid.md。
  - Binance（https://www.binance.com/en/fee/futureFee）は curl で 202・中身0バイトで読めず、仮の 0.05% のまま【未確認】。
  - 同じ Bybit のページに、Innovation Zone の無期限は taker 0.11% とある。小さめの銘柄がそこに入るかは見ていない【未確認】。
- **4時間・1時間払いの補正は、費用の計算に入っていた：** 費用の年率は scout/history.py の過去7日の年率を使い、その年率は取引所ごとの間隔で直していた。今回、払われた時刻の間隔からも間隔を出すようにした（設定の値がずれていても、実際の間隔で直る）。公開 API で試すと、ZEREBRO・FARTCOIN は Binance・Bybit とも 4時間（7日で42回）、BTC は8時間（21回）で、設定と合った。
- **プールの形：** GeckoTerminal の /networks/solana/dexes の1ページ目（40件）で DEX の id を確かめた。名前に CLMM・V3・DLMM が入る4つ（raydium-clmm・pancakeswap-v3-solana・saros-dlmm・meteora-dlmm-pro）を集中流動性とし、メモに「滑りは x*y=k の見込みから外れる」と印を付ける。それ以外（raydium・orca・meteora など）は名前だけでは形が分からないので「確かめておらず、x*y=k と見なした」と書く。
  - 候補5銘柄の一番大きいプールは、ZEREBRO・BAN・JELLYJELLY・ARC が raydium、STONK が orca（今朝の取得）。どちらも形は確かめていない。
  - step2 は、一番大きいプールの DEX の id（top_pool_dex）を残すようにした。前は「一番大きいプール」の名前に API の並びの先頭を使っていて、流動性が最大の物とは限らなかったので、流動性で選ぶように直した。
- **テスト：** 費用4本（取引所ごとの手数料・プールの形）と、履歴5本（tests/test_history.py。間隔の見分け）を足した。合わせて28本が通る。
- 12/9 のデータでメモを作り直して確かめた（out/ の版は替えていない。作り直しは「デモの出力」の項で行う）：例 ARC は Bybit の手数料 0.055% で、$10,000 の往復 2.27%・元が取れるまで約22日。
