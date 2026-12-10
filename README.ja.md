# Funding Carry Scout（試作）

English: [README.md](README.md)（提出用は英語版）

> 正は英語版（README.md）。この日本語版は 2026-12-10 昼までの内容で、その後の追記（候補の表・プールの確かめ・Limits・出典表示の書き方）は入っていない。

CoinGecko の無期限先物の資金調達率（funding rate）と、Solana の DEX の現物の流動性・安全性を合わせて、銘柄を「候補／様子見／除外」に分け、出典つきのメモを出すエージェントの試作。**売買はしない**（読むだけ）。

- 対象：CoinGecko × Superteam Long Tail ハッカソン（提出締切 2026-12-16 8:59 JST）。第一の目標は学ぶこと、提出は次。
- 提出物（規定より。原文は未確認・依頼文の写し）：公開リポジトリ、3分以内の動画、README、.env.example

## 動かし方

```
cp .env.example .env   # COINGECKO_API_KEY を入れる（コミットしない。.gitignore 済み）
set -a; . ./.env; set +a
python3 scout/step1_funding.py     # BTC・ETH・SOL の資金調達率（CoinGecko）と MEXC の比べ
python3 scout/step1b_intervals.py  # 取引所ごとの支払いの間隔
python3 scout/step2_universe.py    # Solana の銘柄 × 無期限 × DEX の流動性・安全性（Pro の鍵で約3分、鍵なしで約30分）
python3 scout/memo.py              # 判定して out/memo-*.md を書く
python3 -m unittest tests.test_judge
```

鍵が無い・形が合わないときは、CoinGecko の鍵なし（Keyless）の公開 API と GeckoTerminal の公開 API で動く（遅い。2026-12-10 の鍵なしの試しで step2_universe.py は約30分。銘柄ごとに1行ずつ進み具合を出す）。上の手順はテストを含め、鍵なしで全部通る。鍵があれば Pro か Demo かを /ping で見分ける。標準ライブラリだけを使う。

## 段

1. 資金調達率を取る・単位と間隔を確かめる（済み。NOTES.md）
2. Solana 側：DEX の流動性・安全性（済み・試作）
3. 判定（候補／様子見／除外）とテスト（済み・試作。tests/test_judge.py）
4. 出典つきのメモの出力（済み・試作。out/）
5. 残り：エージェントとしての形（Claude が memo を読んで説明を書く等）、動画、公開リポジトリ
