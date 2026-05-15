"""
Seed script — runs once on container startup.
Creates admin user + 60 NSE/BSE stocks.
"""

import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import select
from app.core.config import settings
from app.core.database import Base
from app.core.security import hash_password
from app.models.user import User
from app.models.market import Stock

STOCKS = [
    # IT
    ("TCS",        "Tata Consultancy Services",   "NSE", "IT"),
    ("INFY",       "Infosys Limited",              "NSE", "IT"),
    ("WIPRO",      "Wipro Limited",                "NSE", "IT"),
    ("HCLTECH",    "HCL Technologies",             "NSE", "IT"),
    ("TECHM",      "Tech Mahindra",                "NSE", "IT"),
    ("MPHASIS",    "Mphasis Limited",              "NSE", "IT"),
    # Banking
    ("HDFCBANK",   "HDFC Bank",                    "NSE", "Banking"),
    ("ICICIBANK",  "ICICI Bank",                   "NSE", "Banking"),
    ("SBIN",       "State Bank of India",          "NSE", "Banking"),
    ("KOTAKBANK",  "Kotak Mahindra Bank",          "NSE", "Banking"),
    ("AXISBANK",   "Axis Bank",                    "NSE", "Banking"),
    ("BANKBARODA", "Bank of Baroda",               "NSE", "Banking"),
    ("INDUSINDBK", "IndusInd Bank",                "NSE", "Banking"),
    # Auto
    ("MARUTI",     "Maruti Suzuki India",          "NSE", "Auto"),
    ("TATAMOTORS", "Tata Motors",                  "NSE", "Auto"),
    ("M&M",        "Mahindra & Mahindra",          "NSE", "Auto"),
    ("BAJAJ-AUTO", "Bajaj Auto",                   "NSE", "Auto"),
    ("HEROMOTOCO", "Hero MotoCorp",                "NSE", "Auto"),
    ("EICHERMOT",  "Eicher Motors",                "NSE", "Auto"),
    # Pharma
    ("SUNPHARMA",  "Sun Pharmaceutical",           "NSE", "Pharma"),
    ("DRREDDY",    "Dr. Reddy's Laboratories",     "NSE", "Pharma"),
    ("CIPLA",      "Cipla Limited",                "NSE", "Pharma"),
    ("DIVISLAB",   "Divi's Laboratories",          "NSE", "Pharma"),
    ("APOLLOHOSP", "Apollo Hospitals",             "NSE", "Pharma"),
    ("LUPIN",      "Lupin Limited",                "NSE", "Pharma"),
    # FMCG
    ("HINDUNILVR", "Hindustan Unilever",           "NSE", "FMCG"),
    ("ITC",        "ITC Limited",                  "NSE", "FMCG"),
    ("NESTLEIND",  "Nestle India",                 "NSE", "FMCG"),
    ("BRITANNIA",  "Britannia Industries",         "NSE", "FMCG"),
    ("DABUR",      "Dabur India",                  "NSE", "FMCG"),
    ("MARICO",     "Marico Limited",               "NSE", "FMCG"),
    # Metal
    ("TATASTEEL",  "Tata Steel",                   "NSE", "Metal"),
    ("JSWSTEEL",   "JSW Steel",                    "NSE", "Metal"),
    ("HINDALCO",   "Hindalco Industries",          "NSE", "Metal"),
    ("VEDL",       "Vedanta Limited",              "NSE", "Metal"),
    ("COALINDIA",  "Coal India",                   "NSE", "Metal"),
    ("NMDC",       "NMDC Limited",                 "NSE", "Metal"),
    # Energy
    ("RELIANCE",   "Reliance Industries",          "NSE", "Energy"),
    ("ONGC",       "Oil & Natural Gas Corporation","NSE", "Energy"),
    ("POWERGRID",  "Power Grid Corporation",       "NSE", "Energy"),
    ("NTPC",       "NTPC Limited",                 "NSE", "Energy"),
    ("BPCL",       "Bharat Petroleum",             "NSE", "Energy"),
    ("IOC",        "Indian Oil Corporation",       "NSE", "Energy"),
    # Infra / Conglomerate
    ("LT",         "Larsen & Toubro",              "NSE", "Infra"),
    ("ADANIPORTS", "Adani Ports & SEZ",            "NSE", "Infra"),
    ("ULTRACEMCO", "UltraTech Cement",             "NSE", "Infra"),
    ("GRASIM",     "Grasim Industries",            "NSE", "Infra"),
    ("BHARTIARTL", "Bharti Airtel",                "NSE", "Infra"),
    # Finance / Others
    ("BAJFINANCE", "Bajaj Finance",                "NSE", "Finance"),
    ("BAJAJFINSV", "Bajaj Finserv",                "NSE", "Finance"),
    ("HDFCLIFE",   "HDFC Life Insurance",          "NSE", "Finance"),
    ("SBILIFE",    "SBI Life Insurance",           "NSE", "Finance"),
    ("ASIANPAINT", "Asian Paints",                 "NSE", "Consumer"),
    ("TITAN",      "Titan Company",                "NSE", "Consumer"),
    ("TATACONSUM", "Tata Consumer Products",       "NSE", "Consumer"),
    ("ZOMATO",     "Zomato Limited",               "NSE", "Consumer"),
    # BSE only
    ("RELIANCE",   "Reliance Industries",          "BSE", "Energy"),
    ("TCS",        "Tata Consultancy Services",    "BSE", "IT"),
    ("HDFCBANK",   "HDFC Bank",                    "BSE", "Banking"),
    ("INFY",       "Infosys Limited",              "BSE", "IT"),
]


async def seed():
    engine = create_async_engine(settings.database_url, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with Session() as db:
        # Admin user
        existing = await db.execute(select(User).where(User.email == settings.admin_email))
        if not existing.scalar_one_or_none():
            admin = User(
                email=settings.admin_email,
                full_name="Admin",
                hashed_password=hash_password(settings.admin_password),
                role="admin",
            )
            db.add(admin)
            print(f"✅ Admin created: {settings.admin_email}")

        # Stocks
        for symbol, name, exchange, sector in STOCKS:
            ex = await db.execute(
                select(Stock).where(Stock.symbol == symbol, Stock.exchange == exchange)
            )
            if not ex.scalar_one_or_none():
                db.add(Stock(symbol=symbol, name=name, exchange=exchange, sector=sector))

        await db.commit()
        print(f"✅ Stocks seeded: {len(STOCKS)} entries")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
