# 作業メモ（朝に読む用）

## 決定（12/10 Dai、公式の提出規定を読んだうえで）
1. 判定基準: 年率15%・流動性100万ドルのまま。設定で変えられるようにする
2. 費用: DEX 0.25%。先物の手数料は、既定は取引所ごとの実際の値（Bybit 0.055%、Hyperliquid 0.045% など）、値がわからない取引所だけ0.05%。どちらも設定で変えられるようにする。入りと出の往復で計算し、各結果の横に前提（どの手数料を使ったか）を表示する
3. Claude API: 既定では呼ばない。ANTHROPIC_API_KEYがあるときだけ使う任意機能にする。キーなしでREADMEどおりに動くこと
4. 公開: 12/14夜。その前に履歴全体にキーが残っていないかを確かめる。公開そのものはDaiが行う（pushしない）
5. 部門: Trading & Financial Markets。審査の観点は「数字が正しく、リスクが見えること」。利益を示す必要はない

提出物（規定）: 公開GitHubリポジトリ／3分以内のデモ動画／README（使い方、.env.example、"How Coingecko API is used"、"How Solana is used"、画面写真2〜4枚）／CoinGeckoのデータを出す所すべてに出典表示。キーのコミットと結果のでっち上げは失格。締切は12/16 8:59 JST。

## 朝に読む要点（2026-12-10 18時台の毎時の回の後）

- **できたこと：** 資金調達率の取得（CoinGecko）→ Solana の DEX の流動性・安全性 → 判定（候補／様子見／除外）→ 出典つきのメモ → 費用の見込み → Claude に渡す指示文、まで一通り動く。ローカルだけ（GitHub へは送っていない）。テスト47本が通る。
- **決定1・2は入った：** しきい値と手数料は環境変数（SCOUT_*）で変えられる。メモの冒頭に使った設定と変えた項目、各銘柄の費用の横に前提（DEX の手数料、先物の手数料とその出どころ〔公開ページで確かめた値／設定で変えた値／分からないときの0.05%〕、往復）が出る（10時台）。
- **出典表示（規定）は、メモとエージェントの指示文に入った（11時台）：** CoinGecko（資金調達率・建玉・銘柄の一覧）と GeckoTerminal（DEX の流動性・プール・安全性）を分けて書く。
- **README の英語版ができた（12時台）：** 提出用の README.md は英語。日本語版は README.ja.md。画面写真はまだ（置き場と撮る候補だけ docs/screenshots/）。
- **鍵なしで README どおりに全部通る（13時台）：** 鍵を外した環境で step1 → step2 → memo → agent → テストが通った。step2 は鍵なしで約30分（README に書いた）。
- **結果（最新）：** out/memo-2026-12-10T180634.md（12/10 18:06、Pro の鍵、値段のずれたプールを外した版）。60銘柄で候補5（JELLYJELLY・BAN・ARC・ZEREBRO・STONK。14:06 と同じ）・様子見31・除外24。台本・画面写真・README もこの版に合わせた（18時台）。**売買の勧めではない。**
- **動画の台本の下書き（14時台）：** docs/demo-script.md（英語、語りは345語、数字は上のメモから写した）。
- **画面写真4枚を README に貼った（15時台）：** docs/screenshots/01〜04.png。上のメモと指示文から道具（docs/screenshots/render.py、Chrome で撮る）で切り出したので、数字は手で打っていない。
- **公開前の鍵の確かめ（16時台）：** 履歴全体（全コミットの差分・メッセージ・全ファイル、宙に浮いた blob）と作業フォルダ（無視したファイルを含む）を鍵の文字列で探し、どれも0件。送り先（remote）も0。
- **指示文の並びを直した（16時台）：** 候補5銘柄が先、様子見34が後。
- **VIRTUAL の流動性 $100M は誤り（17時台）：** 取引0件の古いプール（KAI / VIRTUAL）の中で VIRTUAL が $1.30（実際は約 $0.27）と計算され、膨らんでいた。値段が CoinGecko から50%超ずれたプールを流動性から外す決まりを足した。18時台に out/ を作り直した。
- **一番の学び：** CoinGecko の資金調達率は「その取引所の1回分の %」。Binance の小さめの銘柄は4時間ごとなので、8時間と見なすと年率が半分に出る。
- **鍵：** ~/.zshenv の鍵は Pro の鍵。値は表示・記録・コミットしていない（ファイル全体を鍵の文字列で探して0件）。

## 次にやること（毎時の予約が上から1つずつ進める。済んだら消して、下の作業メモに結果を書く。上の「決定」に合わせる）

1. 弱点の残り（作業メモの「分かった弱点」の3：負の資金調達率の扱い）。
2. 公開の直前（12/14夜、Dai が push する前）に、もう一度鍵の確かめ（16時台の作業メモのやり方）を走らせる。新しいコミットが入るため。

## 朝に確かめてほしいこと（私が仮に決めた所）

（12/10 の前の6項目は、上の「決定」で決まった。新しく迷った所だけをここに足す）

- 出典表示の書き方を「Data: CoinGecko（https://www.coingecko.com …）」と「On-chain data: GeckoTerminal（CoinGecko API の onchain 経由）」にした。CoinGecko の公式の出典表示の決まり（文言・ロゴ・リンクの要否）は読んでいない【未確認】。規定どおりか、提出の前に一度見てください（12/10 11時台）。
- .env.example は、この Mac の Claude の設定（.env を含む名前のファイルを読まない決まり）で私には開けない。README の設定の表と合っているか（特に COINGECKO_PLAN・ANTHROPIC_API_KEY・SCOUT_MODEL の行があるか）を、提出の前に一度目で見てください（12/10 12時台。13時台も grep が止められ、照らせなかった）。
- README は、英語版を README.md（提出の顔）にし、元の日本語版を README.ja.md に移した。日本語版を残さない・逆にする方がよければ言ってください（12/10 12時台）。
- README の出典表示は、メモの日本語の文をそのまま載せ、その下に英訳を添えた。提出の審査は英語の見込みなので、メモの出典の文そのものを英語にする方がよいかもしれません【推測】（12/10 12時台）。
- 設定の置き場を環境変数（SCOUT_*、.env に書く）にした。設定ファイル（JSON など）の方がよければ言ってください（12/10 9時台）。
- out/ に 12/9 の版（223232）と 12/10 の版（140628）が両方ある。古い版は消さずに残した。提出の前に古い版を消すか残すかを決めてください（12/10 14時台）。
- 動画の台本（docs/demo-script.md）は英語で書いた。語りの声・字幕を誰がどう入れるかは決めていません（12/10 14時台）。
- プールを外す値段のずれの上限を50%にした（scout/pools.py の MAX_PRICE_DEV、仮の値）。小さなプールでは正しい値段でも外れることがあり、外すと流動性が少なめに出る側に倒れる。設定（SCOUT_*）にするかは決めていません（12/10 17時台）。
- 台本の 2:05–2:30 の行を書き直した。前の版の FARTCOIN（+6.2%）・PNUT（+0.0%）は過去7日の値だったが、新しい版ではこの2銘柄の過去7日を取っていない（step2 は年率10%以上の物だけ履歴を取る）。そこで表の年率（建玉加重）PNUT +4.2%・FARTCOIN -13.5%（負なので DEX の現物では組めない）を使った。「中央値が既定の水準にそろう」の文は、新しい版で照らしていないので消した（12/10 18時台）。
- out/ の古い版（223232・140628）は消さずに残した。140628 は VIRTUAL の流動性が膨らんだ版なので、提出の前に消す方がよいかもしれません【推測】（12/10 18時台）。
- 画面写真の表（02）は60行のうち上の12行だけにし、写真の下に「first 12 of 60 table rows」と書いた。04 の指示文は冒頭18行だけ（JSON の中身は省いた）。全部を載せる方がよければ言ってください（12/10 15時台）。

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

## 2026-12-10 9時台（毎時の回）：しきい値と手数料を設定で変えられるようにした（決定1・2）

### 結果
- scout/config.py を足した。環境変数（値は %、流動性はドル）：SCOUT_MIN_APR_PCT（既定15）・SCOUT_MIN_LIQ_USD（1000000）・SCOUT_DEX_FEE_PCT（0.25）・SCOUT_CEX_TAKER_PCT（0.05、取引所ごとの値が分からないときだけ）・SCOUT_CEX_TAKER_BY_VENUE（例 "bybit=0.055,hyperliquid=0.045"。書いた取引所だけ既定を上書き）。
- 読めない値（文字・負の数）は既定のまま使い、標準エラーに警告を出す。
- 設定の置き場は環境変数にした（設定ファイルにしなかった）。理由：鍵（COINGECKO_API_KEY）と同じく .env → `set -a; . ./.env` の流れ（README）にそろえられ、読む道具を足さずに済む。
- judge.py・costs.py が設定の値を使う。設定で変えた取引所の手数料は「公開ページで確かめた」と出さない（既定のまま変えていない Bybit・Hyperliquid だけが「確かめた」）。
- .env.example に項目を足した（値の例だけ。鍵は書いていない）。
- テスト：tests/test_config.py の6本（既定・上書き・読めない値・取引所の表の合成・判定に届くか・費用に届くか）。合わせて34本が通る（test_judge・test_costs・test_history・test_config）。
- 写しのフォルダ（scratchpad）でメモを作り直して確かめた：既定で前と同じ費用の行が出る。SCOUT_CEX_TAKER_BY_VENUE="bybit=0.11" で ARC の先物の手数料が 0.110% になった。ただし「仮の値・未確認」と出るので、出どころの書き分けは次の項（費用を決定2に揃える）で直す。out/ の版は替えていない。

## 2026-12-10 10時台（毎時の回）：費用の前提を各結果の横に出す（決定2）

### 結果
- scout/costs.py に、先物の手数料の出どころを返す cex_taker_source を足した。4つに分ける：取引所の実際の値・公開ページで確かめた（既定のままの Bybit・Hyperliquid）／SCOUT_CEX_TAKER_BY_VENUE で変えた値／取引所の値が分からないときの既定（0.05%）／分からないときの値を SCOUT_CEX_TAKER_PCT で変えた。前の「仮の値・未確認」の1つにまとめていた出し方をやめた。
- メモの各銘柄の「費用の見込み」に前提の1行を入れた。例（12/9 のデータ、既定）：ARC「前提：DEX 0.250%（既定・仮の値）×2回、先物 0.055%（bybit、取引所の実際の値・公開ページで確かめた）×2回、入りと出の往復」。$10,000 の往復 2.27%・約22日は前と同じ。
- メモの冒頭に「設定」の行を足した：年率の下限・流動性の下限・DEX の手数料・取引所ごとの先物の手数料・ほかの取引所の値と、環境変数で変えた項目（無ければ「なし（すべて既定）」）。
- 写しのフォルダ（scratchpad）で確かめた：SCOUT_CEX_TAKER_BY_VENUE="bybit=0.11"・SCOUT_CEX_TAKER_PCT=0.07 で、冒頭に変えた2項目が出て、bybit の行は「SCOUT_CEX_TAKER_BY_VENUE で変えた値」、binance の行は「SCOUT_CEX_TAKER_PCT で変えた」と分かれて出た。out/ の版は替えていない。
- テスト：tests/test_costs.py に4本（出どころの既定・上書き、前提の文、メモの設定の行）。合わせて38本が通る。
- 前提は、費用を出す所（メモの銘柄ごとの節）に付けた。上の一覧の表には費用の列が無いので付けていない。エージェントへの指示文に費用と前提が届くかは、次の「出典表示」の項で指示文を見るときに合わせて確かめる。

## 2026-12-10 11時台（毎時の回）：出典表示（規定）

### 結果
- scout/memo.py に出典の文（ATTRIBUTION）を足し、メモの冒頭・一覧の表の下・末尾に付けた。CoinGecko（/derivatives・/coins/markets・/coins/list）と GeckoTerminal（CoinGecko API の onchain 経由：流動性・プール・安全性）と、取引所の公開 API（過去7日の率）を分けて書く。銘柄ごとの節の Solana の住所・一番大きいプール・安全性の行に「GeckoTerminal」、過去7日の行に「取引所の公開 API」と付けた。
- **エージェントの指示文に費用は届いていなかった**（10時台の回の残りの確かめ）。費用の計算を cost_summary にまとめてメモと共用し、指示文の各銘柄に cost_estimate（往復の費用・元が取れるまでの日数・前提）を入れた。指示文の先頭に attribution を置き、system に「費用を言うときは前提も言う」「出典を CoinGecko と GeckoTerminal で分ける」「最後に attribution の行をそのまま書く」を足した。
- 写しのフォルダ（scratchpad）で 12/9 のデータから作り直して確かめた：候補5・様子見33・除外22 は前と同じ。ARC の費用の行（$10,000 の往復 2.27%・約22日、前提の行）も前と同じ。指示文は38銘柄で、各銘柄に cost_estimate が入った。API は呼んでいない。out/ の版は替えていない（作り直しは「デモの出力」の項で行う）。
- テスト：tests/test_attribution.py の4本（出典の文、費用の要約、費用の行の形、指示文に費用と出典が届くか）。合わせて42本が通る（test_judge・test_costs・test_history・test_config・test_attribution）。
- README の出典表示は、次の「README の英語版」の項で入れる。CoinGecko の公式の出典表示の決まりは読んでいない【未確認】。

## 2026-12-10 12時台（毎時の回）：README の英語版（規定）

### 結果
- README.md を英語で書き直した：Quick start（step1 → step1b → step2 → memo → agent → テスト）、設定の表（COINGECKO_* と SCOUT_*、ANTHROPIC_API_KEY・SCOUT_MODEL は任意）、How it works、"How CoinGecko API is used"（使っている6つのエンドポイントの表と、確かめた3点：単位は %/回・4時間払い・丸めと外れ値）、"How Solana is used"（現物の側。流動性・発行と凍結の権限・honeypot・GT 点数・上位10の保有。ウォレットにはつながない）、出典表示、限界、フォルダの説明。
- 部門は Trading & Financial Markets、売買しない・利益を主張しない・数字とリスクを見せる道具だと冒頭に書いた。Claude API は `--run` と ANTHROPIC_API_KEY の両方があるときだけ呼ぶと書いた（agent.py の実物と照らした）。
- 判定の決まりは judge.py の実物と照らして書いた（凍結の権限は橋渡しの銘柄でも除外、発行の権限と GT 点数50未満は Solana 本家の銘柄だけ除外、橋渡しは様子見、負の率は候補にしない）。
- 出典表示：memo.py の ATTRIBUTION と同じ文（日本語）を「Example output」に引き、英訳を添えた。画面写真の節にも「どの写真にもこの出典が当たる」と書いた。
- 元の日本語の README は README.ja.md に移し、英語版への案内を1行足した。
- docs/screenshots/README.md：撮る候補4枚（メモの冒頭・表・候補1銘柄の節・指示文）。撮るのは out/ を作り直した後（今の out/ は前提の行が入る前の版のため）。
- テストの走らせ方を README で `python3 -m unittest discover -s tests` にした（42本が通るのを確かめた）。
- .env.example の中身は、私の読み取りの決まりで開けず、README の設定の表と照らしていない【未確認】。表は scout/config.py・sources.py・agent.py の実物から作った。「キーなしで動くか」の項で確かめる。
- 鍵の文字列の検索：0件。

## 2026-12-10 13時台（毎時の回）：鍵なしで README どおりに動くか（決定3）

### 結果
- リポジトリを写しのフォルダ（scratchpad）に clone し、`env -i`（HOME と PATH だけ。COINGECKO_API_KEY・ANTHROPIC_API_KEY なし）で README の Quick start を順に走らせた。step1_funding → step1b_intervals → step2_universe → memo → agent → `unittest discover -s tests` が、どれもエラーなく通った（テスト42本）。
  - step2：鍵の状態は「なし（鍵なしの公開 API で動かす）」。候補201・/derivatives 2621行・無期限がある銘柄101・onchain を取った60銘柄で取得の失敗0・過去7日の履歴28銘柄。
  - memo：候補5・様子見34・除外21（この写しの中の版。out/ の版は替えていない。売買の勧めではない）。
  - agent：指示文を作り「API は呼んでいない」と出た（--run なし）。agent.py は --run があっても ANTHROPIC_API_KEY が無ければ呼ばない作り（コードで確かめた。--run 付きは走らせていない）。
- **詰まった所：** step2 は鍵なしで約29分かかった（取得の開始 13:06:36、終わりを見たのが 13:35 ごろ）。その間、出力をファイルへ回すと何も出ず、止まって見えた（Python が出力をためるため）。
  - 直し：step2 の出力を1行ずつ出すようにした（sys.stdout.reconfigure(line_buffering=True)）。
  - README（英・日）に鍵なしの所要時間（約30分）と「鍵なしで全部通る」を書いた。
- README の `cp .env.example .env; . ./.env` の行は試していない（.env を含む名前のファイルは、この Mac の Claude の設定で読めない）。鍵なしの道は .env 無しでも動くことを確かめた。
- .env.example の中身（COINGECKO_PLAN・ANTHROPIC_API_KEY・SCOUT_MODEL の行の有無）は、grep も設定で止められ、照らせなかった（朝に確かめてほしいことに残した）。
- コミット：a982b07

## 2026-12-10 14時台（毎時の回）：デモの出力と動画の台本

### 結果
- Pro の鍵で step1 → step1b → step2 → memo → agent を通した（step2 の取得の開始 14:06:28。数分で終わった）。out/memo-2026-12-10T140628.md と out/agent-prompt-2026-12-10T140628.md を置いた。前提の行・設定の行・出典の行が入っている。API は呼んでいない。
  - 60銘柄で候補5・様子見34・除外21。候補：ZEREBRO（binance の過去7日 +34.3%）・JELLYJELLY（binance +21.2%）・ARC（bybit +42.4%）・BAN（binance +29.1%）・STONK（bybit +25.1%）。12/9 夜と同じ5銘柄。**売買の勧めではない。**
  - STONK は「間隔が分かった建玉の割合」25% だが候補。judge.py は、過去7日の履歴があるときは30%の決まりを使わない作り（履歴が無いときだけ使う）で、README の書き方とも合っている。
- docs/demo-script.md：3分以内の台本の下書き（英語）。数字はメモから写し、照らす数字の一覧を末尾に書いた。語りは345語（スクリプトで数えた）。
- 気づいた点：指示文は「候補を先に」と頼むが、JSON の先頭は様子見の ENA。次にやることに足した。
- テスト42本が通る（unittest discover）。鍵の文字列の検索：0件。
- 画面写真は撮っていない（次にやることの1に残した）。
- コミット：fd1ffe9

## 2026-12-10 15時台（毎時の回）：画面写真（規定）

- docs/screenshots/render.py を足した：out/ の生成物から行の範囲を切り出し、HTML にして Chrome（ヘッドレス）で撮る。標準の Python と Chrome だけで動く。数字は手で打たない。
- 撮った物（out/*-2026-12-10T140628.md から）：01 メモの冒頭（出典・設定・件数）、02 分類の表（60行のうち上の12行＋表の下の出典）、03 ZEREBRO の節（出典・住所・7日の履歴・費用の前提・安全性）、04 エージェントの指示文の冒頭18行。各写真の下に元のファイルと行を書いた。4枚とも目で見て、文字の欠け・切れが無いことを確かめた。
- README.md の印（<!-- screenshots -->）を4枚の画像と説明に置き換えた。docs/screenshots/README.md も撮り方に書き直した。README.ja.md には写真の節が無いので触っていない。
- テスト：全42本が通った（discover）。鍵の文字列はフォルダ全体で0件。
- コミット：880f805

## 2026-12-10 16時台（毎時の回）：公開前の鍵の確かめ（決定4）と、指示文の並び

### 鍵の確かめ（値は表示していない。数は道具の出力の写し）
- やり方：`source ~/.zshenv` で鍵を読み、表示せずに `grep -F` で探した。対象は、`git log -p --all`（差分）、`git log --all --format=%B`（メッセージ）、`git grep -lF <鍵> $(git rev-list --all)`（全コミットの全ファイル）、`git fsck --unreachable --no-reflogs` の宙に浮いた blob、作業フォルダ全体（.gitignore で外した物を含む。.git は除く）。
- 結果：どれも0件。この時点のコミットは27、枝は refs/heads/master だけ、stash 0、remote 0。CG- や sk-ant- で始まる鍵の形の文字列も、履歴の差分に0件。ANTHROPIC_API_KEY は ~/.zshenv に無かったので、その値では探していない。
- 公開の前に新しいコミットが入るので、push の前にもう一度同じ確かめが要る（次にやることの2）。

### 指示文の並び
- scout/agent.py の build_payload で、候補 → 様子見の順に並べ替えた（同じ分類の中は step2 の並びのまま）。
- tests/test_agent_order.py（1本）を足した：data/ の step2 の各版で、様子見の後に候補が来ないか。合わせて43本が通る（test_judge・test_costs・test_history・test_config・test_attribution・test_agent_order）。
- out/agent-prompt-2026-12-10T140628.md を作り直した。前の版と銘柄・分類の組（39銘柄）は同じで、並びだけが変わった。先頭は BAN・JELLYJELLY・ARC・ZEREBRO・STONK（候補）、次に ENA（様子見）。1〜19行目は前と同じなので、画面写真 04（冒頭18行）は撮り直していない。
- 12/9 の版（223232）の指示文は作り直していない（agent.py は一番新しい step2 だけを使う）。
- コミット：ce68224

## 2026-12-10 17時台（毎時の回）：弱点4（VIRTUAL の流動性 $100M）

### 結果
- **$100M は誤りだった。** 14:06 の step2 で、VIRTUAL の一番大きいプールは KAI / VIRTUAL（DEX は virtuals-solana）、reserve $99.18M。17時台に GeckoTerminal（Pro の鍵、/networks/solana/tokens/{住所}/pools の1ページ目）で同じプールを見ると、reserve は同じ $99,182,802、24時間の出来高 $0・売買0回、プールの中の VIRTUAL の値段 $1.3029。CoinGecko の VIRTUAL の値段は $0.27189（step2 の /coins/markets）、ほかのプール（VIRTUAL / SOL、meteora）の中では $0.2748。古い値段で reserve が約4.8倍に膨らんでいた見込み【推測：GeckoTerminal の計算の中身は文書で確かめていない】。このプールの market_cap_usd $858M が fdv_usd $41M より大きいのも、値がおかしい印。
- 直し：scout/pools.py を足した。プールの中の「調べている銘柄の値段」（relationships で base か quote かを見分ける）が CoinGecko の値段から50%超ずれたプールは、流動性の合計から外す。値段が分からないときは外さない。step2 は外したプールを onchain.pools_dropped_price に残し、メモに「流動性から外したプール」の節を出す。
- 試し（写しの計算。out/ は替えていない）：14:06 の step2 の60銘柄で、今のプールを取り直して決まりを当てた。外すプールがあった銘柄は33。VIRTUAL の上位3の流動性は $100.0M → $0.67M。分類が変わるのは3銘柄（APE・ZAMA・IO が様子見→除外。流動性10万ドル未満になるため）。候補5銘柄の分類は変わらなかった。VIRTUAL は凍結の権限で、もとから除外。ただしこの比べは、14:06 の流動性と17時台のプールを並べたので、時間の差も混じる。
- テスト：tests/test_pools.py の4本。合わせて47本が通る（unittest discover）。
- 鍵の文字列の検索：0件。
- コミット：5690cb9

## 2026-12-10 18時台（毎時の回）：out/ の作り直し

- Pro の鍵で step1 → step1b → step2 → memo → agent を通した（step2 の取得の開始 18:06:34、約1分48秒）。out/memo-2026-12-10T180634.md と out/agent-prompt-2026-12-10T180634.md（36銘柄）を置いた。API は呼んでいない。
- 60銘柄で候補5・様子見31・除外24（memo.py の出力の写し）。14:06 の版と分類を銘柄ごとに比べた（スクリプトで表の行を照らした）：APE・IO・ZAMA が様子見→除外（17時台の試しの見込みどおり）。SKR が新しく入り（除外）、SLX（前は除外）が対象の60銘柄から外れた。候補5銘柄は同じ。
- VIRTUAL：KAI / VIRTUAL の $99.18M を含む3つのプールが外れ、流動性（上位3）$0.66M。分類は除外のまま（凍結の権限）。
- 台本（docs/demo-script.md）：件数 5 / 31 / 24、ZEREBRO の $10,000 の往復 2.51% → 2.54%（ほかの ZEREBRO の数字 +34.3%・+11.0%・42回・27日は同じ）、2:05–2:30 の行を PNUT +4.2%・FARTCOIN -13.5% に書き直した。語りは352語（前の版で同じ数え方をすると345語に戻ることを確かめた）。
- 画面写真：render.py の STAMP を新しい版に替え、4枚を撮り直し、目で見て文字の欠け・切れが無いことを確かめた。README.md と docs/screenshots/README.md の版の名前も替えた。
- data/intervals.json の差分は取得の日時の1行だけ。
- テスト：47本が通った（unittest discover）。鍵の文字列の検索：0件。
- コミット：0ad2f4f
