# MarketDx — Market Diagnosis Platform

> **"Diagnosis, Not Prediction."**  
> A Structural Intelligence Framework for Understanding Daily Market Conditions in Indian Equity Markets (NSE & BSE)

---

## 📋 Project Overview

**MarketDx** is an academic market diagnosis platform developed for the Department of Computer Science & Engineering. It evaluates the daily structural condition of Indian stock markets using End-of-Day (EOD) data and provides explainable AI-driven insights — without making buy/sell predictions.

### Project Members
| Name | Roll Number |
|------|------------|
| Aakash R | 61232312001 |
| Arun K | 61232312011 |
| Arun R | 61232312012 |
| Naveenkumar S | 61232312048 |

**Guided by:** Dr B. Sujatha M.E., PhD (Dean-Academics)

---

## 🚀 Quick Deploy (3 Commands)

```bash
cp .env.example .env
# Optionally edit .env to change passwords
docker compose up --build -d
# Open http://localhost
```

**Default admin credentials:**
- Email: `admin@marketdx.com`
- Password: `Admin@123`

---

## 🏗 Architecture

```
MarketDx/
├── backend/          FastAPI + Python ML engine
│   ├── app/
│   │   ├── api/      REST endpoints (auth, stocks, diagnosis, dashboard, admin)
│   │   ├── core/     DB, config, JWT security
│   │   ├── models/   SQLAlchemy models
│   │   ├── schemas/  Pydantic schemas
│   │   └── services/ Diagnosis engine + Yahoo Finance fetcher
│   └── scripts/      Seed script
├── frontend/         Nginx + Vanilla JS SPA
│   └── templates/    index.html (login) + dashboard.html (full app)
└── docker/           PostgreSQL init SQL
```

---

## 🔬 Diagnosis Methodology

### Composite Score (0–100)
| Component | Weight | Indicators Used |
|-----------|--------|-----------------|
| Trend Score | 25% | SMA 20/50/200 alignment |
| Momentum Score | 25% | RSI, MACD, Stochastics |
| Volatility Score | 20% | ATR, Bollinger Bands, India VIX |
| Volume Score | 15% | Volume ratio, OBV |
| Regime Score | 15% | Market regime classification |

### Market Regimes (8 States)
`STRONG_BULL` → `BULL` → `SIDEWAYS_BULL` → `SIDEWAYS` → `SIDEWAYS_BEAR` → `BEAR` → `STRONG_BEAR` → `HIGH_VOLATILE`

### Pattern Recognition (10 Patterns)
Doji · Hammer · Shooting Star · Bullish Engulfing · Bearish Engulfing · Morning Star · Evening Star · Strong Bullish/Bearish Candle · Normal Candle

### Market Health Score
Aggregates NSE + BSE stock scores with India VIX penalty/bonus and market breadth (advancers ratio). Outputs `STABLE / CAUTIOUS / STRESSED`.

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/login` | Login |
| POST | `/api/auth/register` | Register |
| GET | `/api/auth/me` | Current user |
| GET | `/api/stocks/search?q=` | Search stocks |
| GET | `/api/stocks/{symbol}/diagnosis` | Full stock diagnosis |
| GET | `/api/stocks/{symbol}/eod` | EOD history |
| GET | `/api/diagnosis/market-health` | Overall market health |
| GET | `/api/diagnosis/compare?symbols=` | Multi-stock comparison |
| GET | `/api/dashboard/summary` | Index summary |
| GET | `/api/dashboard/indices` | All indices |
| GET | `/api/admin/users` | List users (admin) |
| GET | `/api/admin/stats` | Platform stats (admin) |

**Swagger UI:** http://localhost/docs

---

## ⚙️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Vanilla JS SPA, Chart.js, Nginx |
| Backend | Python 3.11, FastAPI |
| Database | PostgreSQL 15 |
| ML Engine | NumPy, Pandas |
| Data Source | Yahoo Finance (async, via aiohttp) |
| Auth | JWT (python-jose) + bcrypt |
| Deploy | Docker Compose |

---

## ⚖️ Compliance & Ethics

This platform:
- ✗ Does NOT give buy/sell recommendations
- ✗ Does NOT predict future prices  
- ✗ Does NOT replace financial advisors
- ✓ IS research-oriented and academically structured
- ✓ IS transparent, explainable, and non-predictive
- ✓ Functions ONLY as a diagnostic and analytical tool
