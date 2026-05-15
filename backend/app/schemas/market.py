from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any
from datetime import date, datetime


# ── Auth ──────────────────────────────────────────────────────────────────────
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    full_name: Optional[str]

class UserOut(BaseModel):
    id: int
    email: str
    full_name: Optional[str]
    role: str
    is_active: bool
    created_at: datetime
    class Config:
        from_attributes = True


# ── Stocks ────────────────────────────────────────────────────────────────────
class StockOut(BaseModel):
    id: int
    symbol: str
    name: str
    exchange: str
    sector: Optional[str]
    class Config:
        from_attributes = True

class EODDataOut(BaseModel):
    symbol: str
    date: date
    open: Optional[float]
    high: Optional[float]
    low: Optional[float]
    close: Optional[float]
    volume: Optional[float]
    class Config:
        from_attributes = True


# ── Diagnosis ─────────────────────────────────────────────────────────────────
class DiagnosisOut(BaseModel):
    symbol: str
    date: date
    overall_score: float
    trend_score: float
    momentum_score: float
    volatility_score: float
    volume_score: float
    regime_score: float
    market_regime: str
    regime_confidence: float
    rsi: Optional[float]
    macd: Optional[float]
    macd_signal: Optional[float]
    sma_20: Optional[float]
    sma_50: Optional[float]
    sma_200: Optional[float]
    ema_20: Optional[float]
    atr: Optional[float]
    bb_upper: Optional[float]
    bb_lower: Optional[float]
    adx: Optional[float]
    stoch_k: Optional[float]
    stoch_d: Optional[float]
    india_vix: Optional[float]
    ai_pattern: str
    ai_signal: str
    ai_explanation: str
    ai_prediction: str
    key_levels: Dict[str, Any]


# ── Market Health ─────────────────────────────────────────────────────────────
class MarketHealthOut(BaseModel):
    date: date
    health_score: float
    regime: str
    nse_score: float
    bse_score: float
    nse_vs_bse_diff: float
    india_vix: float
    breadth_ratio: float
    narrative: str
    indicators_summary: Optional[Dict[str, Any]]
    class Config:
        from_attributes = True
