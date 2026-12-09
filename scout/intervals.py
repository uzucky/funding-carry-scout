"""取引所ごとの資金調達の間隔（時間）。CoinGecko の funding_rate は「その取引所の1回分の率（%）」なので、
年率に直すには間隔が要る（12/9：Binance は多くの銘柄が4時間、Hyperliquid は1時間と確かめた。NOTES.md）。
分からない市場は None を返し、年率の計算から外す。"""
import json
import urllib.request

from scout import sources

HYPERLIQUID_H = 1  # Hyperliquid の文書「The funding rate on Hyperliquid is paid every hour」


def _get(url):
    return sources._get(url)


class Intervals:
    def __init__(self):
        self.binance = {x["symbol"]: x["fundingIntervalHours"] for x in _get("https://fapi.binance.com/fapi/v1/fundingInfo")}
        self.bybit = {x["symbol"]: int(x["fundingInterval"]) / 60 for x in
                      _get("https://api.bybit.com/v5/market/instruments-info?category=linear&limit=1000")["result"]["list"]}
        self.gate = {x["name"]: x["funding_interval"] / 3600 for x in _get("https://api.gateio.ws/api/v4/futures/usdt/contracts")}
        self._okx, self._mexc = {}, {}

    def okx(self, inst):
        if inst not in self._okx:
            try:
                x = _get(f"https://www.okx.com/api/v5/public/funding-rate?instId={inst}")["data"][0]
                self._okx[inst] = (int(x["nextFundingTime"]) - int(x["fundingTime"])) / 3.6e6
            except Exception:
                self._okx[inst] = None
        return self._okx[inst]

    def mexc(self, sym):
        if sym not in self._mexc:
            try:
                self._mexc[sym] = sources.mexc_funding(sym)["collectCycle"]
            except Exception:
                self._mexc[sym] = None
        return self._mexc[sym]

    def hours(self, market, symbol):
        if market.startswith("Binance (Futures)"):
            return self.binance.get(symbol, 8)  # fundingInfo に無い銘柄は8時間と見なす【未確認】
        if market.startswith("Bybit"):
            return self.bybit.get(symbol)
        if market.startswith("Gate"):
            return self.gate.get(symbol)
        if market.startswith("OKX"):
            return self.okx(symbol)
        if market.startswith("MEXC"):
            return self.mexc(symbol)
        if market.startswith("Hyperliquid"):
            return HYPERLIQUID_H
        return None
