from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List
import asyncio

from app.core.security import get_current_user
from app.services.data_fetcher import YahooFinanceFetcher, NIFTY50_SYMBOLS
from app.services.diagnosis_engine import DiagnosisEngine, MarketHealthEngine

router = APIRouter()
fetcher = YahooFinanceFetcher()
diag_engine = DiagnosisEngine()
health_engine = MarketHealthEngine()


@router.get("/compare")
async def compare_stocks(
    symbols: str = Query(..., description="Comma-separated symbols e.g. TCS,INFY,WIPRO"),
    exchange: str = Query(default="NSE"),
    _=Depends(get_current_user),
):
    sym_list = [s.strip().upper() for s in symbols.split(",") if s.strip()][:10]
    if len(sym_list) < 2:
        raise HTTPException(status_code=400, detail="Provide at least 2 symbols")

    india_vix = await fetcher.get_india_vix()
    results = []

    async def run_one(sym):
        df = await fetcher.fetch_ohlcv(sym, exchange)
        if df is not None and len(df) >= 20:
            r = diag_engine.run(df, sym, india_vix)
            return {
                "symbol": sym,
                "overall_score": r.overall_score,
                "trend_score": r.trend_score,
                "momentum_score": r.momentum_score,
                "regime": r.regime,
                "signal": r.ai_signal,
                "pattern": r.ai_pattern,
                "rsi": r.indicators.get("rsi"),
                "adx": r.indicators.get("adx"),
            }
        return None

    items = await asyncio.gather(*[run_one(s) for s in sym_list])
    return {"comparison": [i for i in items if i], "india_vix": india_vix}


@router.get("/market-health")
async def market_health(
    sample_size: int = Query(default=20, le=50),
    _=Depends(get_current_user),
):
    """
    Compute overall market health score using a sample of Nifty50 stocks.
    NSE vs BSE comparison included.
    """
    symbols = NIFTY50_SYMBOLS[:sample_size]
    india_vix = await fetcher.get_india_vix()

    nse_dfs = await fetcher.fetch_multiple(symbols[:len(symbols)//2], exchange="NSE")
    bse_dfs = await fetcher.fetch_multiple(symbols[len(symbols)//2:], exchange="BSE")

    nse_scores, bse_scores = [], []
    advancers, total = 0, 0

    for sym, df in nse_dfs.items():
        if df is not None and len(df) >= 20:
            r = diag_engine.run(df, sym, india_vix)
            nse_scores.append(r.overall_score)
            total += 1
            if len(df) > 1 and df["close"].iloc[-1] > df["close"].iloc[-2]:
                advancers += 1

    for sym, df in bse_dfs.items():
        if df is not None and len(df) >= 20:
            r = diag_engine.run(df, sym, india_vix)
            bse_scores.append(r.overall_score)
            total += 1
            if len(df) > 1 and df["close"].iloc[-1] > df["close"].iloc[-2]:
                advancers += 1

    result = health_engine.compute(nse_scores, bse_scores, india_vix, advancers, total)

    return {
        "health_score": result.health_score,
        "regime": result.regime,
        "nse_score": result.nse_score,
        "bse_score": result.bse_score,
        "nse_vs_bse_diff": result.nse_vs_bse_diff,
        "india_vix": result.india_vix,
        "breadth_ratio": result.breadth_ratio,
        "narrative": result.narrative,
        "indicators_summary": result.indicators_summary,
    }
