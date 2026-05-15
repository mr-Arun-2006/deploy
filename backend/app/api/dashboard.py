from fastapi import APIRouter, Depends
from app.core.security import get_current_user
from app.services.data_fetcher import YahooFinanceFetcher

router = APIRouter()
fetcher = YahooFinanceFetcher()


@router.get("/indices")
async def get_indices(_=Depends(get_current_user)):
    return await fetcher.fetch_all_indices()


@router.get("/summary")
async def get_summary(_=Depends(get_current_user)):
    indices = await fetcher.fetch_all_indices()
    vix = indices.get("India VIX", {}).get("close", 15.0)
    nifty = indices.get("NIFTY 50", {})
    sensex = indices.get("SENSEX", {})

    market_mood = "NEUTRAL"
    if vix and float(vix) > 22:
        market_mood = "FEARFUL"
    elif vix and float(vix) < 14:
        market_mood = "COMPLACENT"
    elif nifty.get("change_pct", 0) > 1:
        market_mood = "BULLISH"
    elif nifty.get("change_pct", 0) < -1:
        market_mood = "BEARISH"

    return {
        "nifty50": nifty,
        "sensex": sensex,
        "india_vix": indices.get("India VIX"),
        "market_mood": market_mood,
        "sector_indices": {
            k: v for k, v in indices.items()
            if k not in ("NIFTY 50", "SENSEX", "India VIX")
        },
    }
