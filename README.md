# Funding Carry Scout（試作）

CoinGecko の無期限先物の資金調達率（funding rate）と、Solana の DEX の現物の流動性・安全性を合わせて、銘柄を「候補／様子見／除外」に分け、出典つきのメモを出すエージェントの試作。**売買はしない**（読むだけ）。

- 対象：CoinGecko × Superteam Long Tail ハッカソン（提出締切 2026-12-16 8:59 JST）。第一の目標は学ぶこと、提出は次。
- 提出物（規定より。原文は未確認・依頼文の写し）：公開リポジトリ、3分以内の動画、README、.env.example

## 動かし方

```
cp .env.example .env   # COINGECKO_API_KEY を入れる（コミットしない。.gitignore 済み）
set -a; . ./.env; set +a
python3 scout/step1_funding.py     # BTC・ETH・SOL の資金調達率（CoinGecko）と MEXC の比べ
python3 scout/step1b_intervals.py  # 取引所ごとの支払いの間隔
```

鍵が無い・形が合わないときは、CoinGecko の鍵なし（Keyless）の公開 API で動く。標準ライブラリだけを使う。

## 段

1. 資金調達率を取る・単位と間隔を確かめる（済み。NOTES.md）
2. Solana 側：DEX の流動性・安全性（未着手）
3. 判定（候補／様子見／除外）とテスト（未着手）
4. 出典つきのメモの出力（未着手）
