"""
MarketDx Data Fetcher
======================
Async Yahoo Finance fetcher for NSE/BSE EOD data, indices, and India VIX.
"""

import asyncio
import aiohttp
import pandas as pd
from typing import Optional, Dict, List, Any
import logging

logger = logging.getLogger(__name__)

NSE_SUFFIX = ".NS"
BSE_SUFFIX = ".BO"
BASE_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"

INDICES = {
    "NIFTY 50":     "^NSEI",
    "SENSEX":       "^BSESN",
    "NIFTY BANK":   "^NSEBANK",
    "NIFTY IT":     "^CNXIT",
    "NIFTY AUTO":   "^CNXAUTO",
    "NIFTY PHARMA": "^CNXPHARMA",
    "NIFTY FMCG":   "^CNXFMCG",
    "NIFTY METAL":  "^CNXMETAL",
    "India VIX":    "^INDIAVIX",
}

NIFTY50_SYMBOLS = [
    "ADANIENT","ADANIPORTS","APOLLOHOSP","ASIANPAINT","AXISBANK",
    "BAJAJ-AUTO","BAJAJFINSV","BAJFINANCE","BHARTIARTL","BPCL",
    "BRITANNIA","CIPLA","COALINDIA","DIVISLAB","DRREDDY",
    "EICHERMOT","GRASIM","HCLTECH","HDFCBANK","HDFCLIFE",
    "HEROMOTOCO","HINDALCO","HINDUNILVR","ICICIBANK","INDUSINDBK",
    "INFY","ITC","JSWSTEEL","KOTAKBANK","LT",
    "M&M","MARUTI","NESTLEIND","NTPC","ONGC",
    "POWERGRID","RELIANCE","SBILIFE","SBIN","SHREECEM",
    "SUNPHARMA","TATACONSUM","TATAMOTORS","TATASTEEL","TCS",
    "TECHM","TITAN","ULTRACEMCO","WIPRO","ZOMATO",
]

SECTORS = {
    "IT":      ["TCS","INFY","WIPRO","HCLTECH","TECHM"],
    "Banking": ["HDFCBANK","ICICIBANK","SBIN","KOTAKBANK","AXISBANK"],
    "Auto":    ["MARUTI","TATAMOTORS","M&M","BAJAJ-AUTO","HEROMOTOCO"],
    "Pharma":  ["SUNPHARMA","DRREDDY","CIPLA","DIVISLAB","APOLLOHOSP"],
    "FMCG":    ["HINDUNILVR","ITC","NESTLEIND","BRITANNIA","DABUR"],
    "Metal":   ["TATASTEEL","JSWSTEEL","HINDALCO","VEDL","COALINDIA"],
    "Energy":  ["RELIANCE","ONGC","POWERGRID","NTPC","BPCL"],
    "Infra":   ["LT","ADANIPORTS","ULTRACEMCO","GRASIM","BHARTIARTL"],
}


class YahooFinanceFetcher:

    async def fetch_ohlcv(
        self, symbol: str, exchange: str = "NSE", period: str = "1y", interval: str = "1d"
    ) -> Optional[pd.DataFrame]:
        suffix = NSE_SUFFIX if exchange.upper() == "NSE" else BSE_SUFFIX
        url = BASE_URL.format(symbol=f"{symbol}{suffix}")
        params = {"range": period, "interval": interval, "includePrePost": "false"}
        headers = {"User-Agent": "Mozilla/5.0"}
        try:
            async with aiohttp.ClientSession(headers=headers) as session:
                async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    if resp.status != 200:
                        return None
                    data = await resp.json()
            result = data.get("chart", {}).get("result", [])
            if not result:
                return None
            chart = result[0]
            ts = chart.get("timestamp", [])
            q = chart.get("indicators", {}).get("quote", [{}])[0]
            df = pd.DataFrame({
                "date": pd.to_datetime(ts, unit="s").normalize(),
                "open": q.get("open"), "high": q.get("high"),
                "low": q.get("low"), "close": q.get("close"), "volume": q.get("volume"),
            })
            df = df.dropna(subset=["close"]).sort_values("date").reset_index(drop=True)
            return df
        except Exception as e:
            logger.error(f"Fetch error {symbol}: {e}")
            return None

    async def fetch_multiple(
        self, symbols: List[str], exchange: str = "NSE", period: str = "1y"
    ) -> Dict[str, pd.DataFrame]:
        sem = asyncio.Semaphore(8)

        async def bounded(sym):
            async with sem:
                await asyncio.sleep(0.1)
                df = await self.fetch_ohlcv(sym, exchange, period)
                return sym, df

        results = await asyncio.gather(*[bounded(s) for s in symbols], return_exceptions=True)
        return {r[0]: r[1] for r in results if isinstance(r, tuple) and r[1] is not None}

    async def fetch_index(self, symbol: str) -> Optional[pd.DataFrame]:
        url = BASE_URL.format(symbol=symbol)
        params = {"range": "5d", "interval": "1d", "includePrePost": "false"}
        headers = {"User-Agent": "Mozilla/5.0"}
        try:
            async with aiohttp.ClientSession(headers=headers) as session:
                async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status != 200:
                        return None
                    data = await resp.json()
            result = data.get("chart", {}).get("result", [])
            if not result:
                return None
            chart = result[0]
            q = chart["indicators"]["quote"][0]
            df = pd.DataFrame({
                "date": pd.to_datetime(chart["timestamp"], unit="s").normalize(),
                "open": q.get("open"), "high": q.get("high"),
                "low": q.get("low"), "close": q.get("close"), "volume": q.get("volume"),
            })
            return df.dropna(subset=["close"])
        except Exception as e:
            logger.error(f"Index fetch error {symbol}: {e}")
            return None

    async def fetch_all_indices(self) -> Dict[str, Any]:
        results = {}

        async def one(name, sym):
            df = await self.fetch_index(sym)
            if df is not None and len(df) >= 2:
                latest, prev = df.iloc[-1], df.iloc[-2]
                chg = (latest["close"] - prev["close"]) / prev["close"] * 100
                results[name] = {
                    "close": round(float(latest["close"]), 2),
                    "open":  round(float(latest["open"] or 0), 2),
                    "high":  round(float(latest["high"] or 0), 2),
                    "low":   round(float(latest["low"] or 0), 2),
                    "change_pct": round(float(chg), 2),
                    "date": str(latest["date"].date()),
                }

        await asyncio.gather(*[one(n, s) for n, s in INDICES.items()], return_exceptions=True)
        return results

    async def get_india_vix(self) -> float:
        df = await self.fetch_index("^INDIAVIX")
        if df is not None and len(df) > 0:
            return float(df["close"].iloc[-1])
        return 15.0
