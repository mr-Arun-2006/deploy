from sqlalchemy import Column, Integer, String, Float, Date, DateTime, JSON, ForeignKey, func
from app.core.database import Base


class Stock(Base):
    __tablename__ = "stocks"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    exchange = Column(String, default="NSE")  # NSE | BSE
    sector = Column(String, nullable=True)
    industry = Column(String, nullable=True)
    is_active = Column(Integer, default=1)


class EODData(Base):
    __tablename__ = "eod_data"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True, nullable=False)
    date = Column(Date, nullable=False)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Float)
    exchange = Column(String, default="NSE")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class MarketDiagnosis(Base):
    __tablename__ = "market_diagnoses"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String, index=True, nullable=False)
    date = Column(Date, nullable=False)
    overall_score = Column(Float)
    trend_score = Column(Float)
    momentum_score = Column(Float)
    volatility_score = Column(Float)
    volume_score = Column(Float)
    regime_score = Column(Float)
    market_regime = Column(String)
    regime_confidence = Column(Float)
    ai_pattern = Column(String)
    ai_signal = Column(String)
    ai_explanation = Column(String)
    ai_prediction = Column(String)
    indicators = Column(JSON)
    key_levels = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class MarketHealthReport(Base):
    __tablename__ = "market_health_reports"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, unique=True, nullable=False, index=True)
    health_score = Column(Float)
    regime = Column(String)        # STABLE | CAUTIOUS | STRESSED
    nse_score = Column(Float)
    bse_score = Column(Float)
    nse_vs_bse_diff = Column(Float)
    india_vix = Column(Float)
    breadth_ratio = Column(Float)  # advancers / total
    narrative = Column(String)
    indicators_summary = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
