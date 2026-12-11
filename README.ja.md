# Funding Carry Scout（日本語の要約）

English: [README.md](README.md)。**正は英語版です。** 手順・数・制限は英語版を見てください。

CoinGecko の無期限先物の資金調達率（funding rate）と、Solana の DEX の流動性・安全性（GeckoTerminal）を合わせて、銘柄を「候補／様子見／除外」に分け、出典つきのメモ（Markdown とウェブのページ）を出す調べ物の道具です。**売買はしません**（読むだけ）。投資の助言ではありません。

- 対象：CoinGecko × Superteam Long Tail ハッカソン、Trading & Financial Markets 部門
- すぐ試す（鍵もネットも要らない）：`python3 scout/memo.py data/step2-2026-12-10T180634.json` と `python3 scout/html_view.py data/step2-2026-12-10T180634.json`
- 新しいデータを取る手順・鍵の扱い・設定は英語版の Quick start にあります。

Data provided by [CoinGecko](https://www.coingecko.com) · On-chain data provided by [GeckoTerminal](https://www.geckoterminal.com)
