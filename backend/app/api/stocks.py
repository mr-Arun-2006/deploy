from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.market import Stock, EODData
from app.schemas.market import StockOut, EODDataOut, DiagnosisOut
from app.services.data_fetcher import YahooFinanceFetcher
from app.services.diagnosis_engine import DiagnosisEngine

router = APIRouter()
fetcher = YahooFinanceFetcher()
engine = DiagnosisEngine()


@router.get("/search")
async def search(
    q: str = Query(..., min_length=1),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Stock).where(
            (Stock.symbol.ilike(f"%{q}%")) | (Stock.name.ilike(f"%{q}%"))
        ).limit(20)
    )
    return [{"symbol": s.symbol, "name": s.name, "exchange": s.exchange, "sector": s.sector}
            for s in result.scalars().all()]


@router.get("/list", response_model=List[StockOut])
async def list_stocks(
    exchange: str = Query(default="NSE"),
    sector: str = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = select(Stock).where(Stock.exchange == exchange.upper())
    if sector:
        q = q.where(Stock.sector == sector)
    result = await db.execute(q.limit(200))
    return result.scalars().all()


@router.get("/{symbol}/eod", response_model=List[EODDataOut])
async def get_eod(
    symbol: str,
    days: int = Query(default=252, le=1000),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
):
    result = await db.execute(
        select(EODData)
        .where(EODData.symbol == symbol.upper())
        .order_by(desc(EODData.date))
        .limit(days)
    )
    return result.scalars().all()


@router.get("/{symbol}/diagnosis", response_model=DiagnosisOut)
async def get_diagnosis(
    symbol: str,
    exchange: str = Query(default="NSE"),
    _: User = Depends(get_current_user),
):
    df = await fetcher.fetch_ohlcv(symbol.upper(), exchange, period="1y")
    if df is None or len(df) < 20:
        raise HTTPException(status_code=404, detail=f"Insufficient data for {symbol}")

    india_vix = await fetcher.get_india_vix()
    r = engine.run(df, symbol.upper(), india_vix=india_vix)

    return DiagnosisOut(
        symbol=r.symbol, date=df["date"].iloc[-1].date(),
        overall_score=r.overall_score, trend_score=r.trend_score,
        momentum_score=r.momentum_score, volatility_score=r.volatility_score,
        volume_score=r.volume_score, regime_score=r.regime_score,
        market_regime=r.regime, regime_confidence=r.regime_confidence,
        rsi=r.indicators.get("rsi"), macd=r.indicators.get("macd"),
        macd_signal=r.indicators.get("macd_signal"),
        sma_20=r.indicators.get("sma_20"), sma_50=r.indicators.get("sma_50"),
        sma_200=r.indicators.get("sma_200"), ema_20=r.indicators.get("ema_20"),
        atr=r.indicators.get("atr"), bb_upper=r.indicators.get("bb_upper"),
        bb_lower=r.indicators.get("bb_lower"), adx=r.indicators.get("adx"),
        stoch_k=r.indicators.get("stoch_k"), stoch_d=r.indicators.get("stoch_d"),
        india_vix=r.indicators.get("india_vix"),
        ai_pattern=r.ai_pattern, ai_signal=r.ai_signal,
        ai_explanation=r.ai_explanation, ai_prediction=r.ai_prediction,
        key_levels=r.key_levels,
    )
