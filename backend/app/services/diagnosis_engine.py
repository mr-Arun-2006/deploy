"""
MarketDx Diagnosis Engine
==========================
Multi-factor ML scoring engine with:
- Trend analysis (SMA/EMA alignment)
- Momentum scoring (RSI, MACD, Stochastics)
- Volatility health (ATR, Bollinger Bands, India VIX)
- Volume quality (OBV, VWAP, volume ratio)
- Regime classification (8 states)
- Candlestick pattern recognition (10 patterns)
- Exchange-level comparison (NSE vs BSE)
- Structural Market Health Score (0-100)
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass, field


@dataclass
class DiagnosisResult:
    symbol: str
    regime: str
    regime_confidence: float
    overall_score: float
    trend_score: float
    momentum_score: float
    volatility_score: float
    volume_score: float
    regime_score: float
    indicators: Dict[str, float]
    ai_pattern: str
    ai_signal: str
    ai_explanation: str
    ai_prediction: str
    key_levels: Dict[str, Any]


@dataclass
class MarketHealthResult:
    health_score: float
    regime: str                 # STABLE | CAUTIOUS | STRESSED
    nse_score: float
    bse_score: float
    nse_vs_bse_diff: float
    india_vix: float
    breadth_ratio: float        # advancers / total stocks
    narrative: str
    indicators_summary: Dict[str, Any] = field(default_factory=dict)


# ─────────────────────────────────────────────
#  Technical Indicators
# ─────────────────────────────────────────────

class TI:
    @staticmethod
    def sma(s: pd.Series, p: int) -> pd.Series:
        return s.rolling(p, min_periods=1).mean()

    @staticmethod
    def ema(s: pd.Series, p: int) -> pd.Series:
        return s.ewm(span=p, adjust=False).mean()

    @staticmethod
    def rsi(s: pd.Series, p: int = 14) -> pd.Series:
        d = s.diff()
        gain = d.where(d > 0, 0.0).rolling(p).mean()
        loss = (-d.where(d < 0, 0.0)).rolling(p).mean()
        return 100 - (100 / (1 + gain / (loss + 1e-10)))

    @staticmethod
    def macd(s: pd.Series) -> Tuple[pd.Series, pd.Series, pd.Series]:
        e12 = s.ewm(span=12, adjust=False).mean()
        e26 = s.ewm(span=26, adjust=False).mean()
        m = e12 - e26
        sig = m.ewm(span=9, adjust=False).mean()
        return m, sig, m - sig

    @staticmethod
    def bollinger(s: pd.Series, p: int = 20, k: float = 2.0):
        mid = s.rolling(p).mean()
        std = s.rolling(p).std()
        return mid + k * std, mid, mid - k * std

    @staticmethod
    def atr(h: pd.Series, l: pd.Series, c: pd.Series, p: int = 14) -> pd.Series:
        tr = pd.concat([h - l, (h - c.shift(1)).abs(), (l - c.shift(1)).abs()], axis=1).max(axis=1)
        return tr.rolling(p).mean()

    @staticmethod
    def adx(h: pd.Series, l: pd.Series, c: pd.Series, p: int = 14) -> pd.Series:
        tr = TI.atr(h, l, c, p)
        dmp = (h - h.shift(1)).where((h - h.shift(1)) > (l.shift(1) - l), 0.0).clip(lower=0)
        dmm = (l.shift(1) - l).where((l.shift(1) - l) > (h - h.shift(1)), 0.0).clip(lower=0)
        dip = 100 * dmp.rolling(p).mean() / (tr + 1e-10)
        dim = 100 * dmm.rolling(p).mean() / (tr + 1e-10)
        dx = 100 * (dip - dim).abs() / (dip + dim + 1e-10)
        return dx.rolling(p).mean()

    @staticmethod
    def stoch(h: pd.Series, l: pd.Series, c: pd.Series, k: int = 14, d: int = 3):
        ll = l.rolling(k).min()
        hh = h.rolling(k).max()
        sk = 100 * (c - ll) / (hh - ll + 1e-10)
        return sk, sk.rolling(d).mean()

    @staticmethod
    def obv(c: pd.Series, v: pd.Series) -> pd.Series:
        return (np.sign(c.diff()) * v).fillna(0).cumsum()

    @staticmethod
    def vwap(h: pd.Series, l: pd.Series, c: pd.Series, v: pd.Series) -> pd.Series:
        tp = (h + l + c) / 3
        return (tp * v).cumsum() / (v.cumsum() + 1e-10)


# ─────────────────────────────────────────────
#  Regime Classifier
# ─────────────────────────────────────────────

class RegimeClassifier:
    LABELS = {
        "STRONG_BULL": "Strong Bullish Trend",
        "BULL":        "Bullish Trend",
        "SIDEWAYS_BULL": "Sideways — Bullish Bias",
        "SIDEWAYS":    "Range-Bound / Sideways",
        "SIDEWAYS_BEAR": "Sideways — Bearish Bias",
        "BEAR":        "Bearish Trend",
        "STRONG_BEAR": "Strong Bearish Trend",
        "HIGH_VOLATILE": "High Volatility / Uncertain",
    }

    @staticmethod
    def classify(df: pd.DataFrame) -> Tuple[str, float]:
        if len(df) < 50:
            return "SIDEWAYS", 0.5
        c, h, l = df["close"], df["high"], df["low"]
        price = c.iloc[-1]
        s20 = TI.sma(c, 20).iloc[-1]
        s50 = TI.sma(c, 50).iloc[-1]
        s200 = TI.sma(c, min(200, len(df))).iloc[-1]
        rsi = TI.rsi(c).iloc[-1]
        ml, ms, _ = TI.macd(c)
        adx = TI.adx(h, l, c).iloc[-1]
        atr = TI.atr(h, l, c).iloc[-1]
        atr_pct = atr / price * 100 if price > 0 else 0

        tp = sum([
            1.0 if price > s20 else -1.0,
            1.0 if price > s50 else -1.0,
            1.0 if price > s200 else -1.0,
            0.5 if s20 > s50 else -0.5,
            0.5 if s50 > s200 else -0.5,
        ])

        if atr_pct > 3.5:
            return "HIGH_VOLATILE", 0.65

        bull_m = rsi > 55 and ml.iloc[-1] > ms.iloc[-1]
        bear_m = rsi < 45 and ml.iloc[-1] < ms.iloc[-1]

        if tp >= 3.5:
            return ("STRONG_BULL", min(0.95, 0.72 + tp * 0.05)) if rsi > 65 else ("BULL", min(0.88, 0.62 + tp * 0.04))
        elif tp >= 2:
            return ("SIDEWAYS_BULL", 0.65) if bull_m else ("SIDEWAYS", 0.60)
        elif tp >= 0:
            return ("SIDEWAYS_BEAR", 0.62) if bear_m else ("SIDEWAYS", 0.55)
        elif tp >= -1.5:
            return ("STRONG_BEAR", min(0.92, 0.66 + abs(tp) * 0.05)) if rsi < 35 else ("BEAR", 0.70)
        else:
            return "STRONG_BEAR", 0.85


# ─────────────────────────────────────────────
#  Pattern Recognizer
# ─────────────────────────────────────────────

class PatternRecognizer:
    @staticmethod
    def detect(df: pd.DataFrame) -> Tuple[str, str, str]:
        if len(df) < 5:
            return "Insufficient Data", "HOLD", "Not enough data for pattern analysis."

        r = df.tail(5).reset_index(drop=True)
        c, o, h, l = r["close"], r["open"], r["high"], r["low"]
        lc, lo, lh, ll = c.iloc[-1], o.iloc[-1], h.iloc[-1], l.iloc[-1]
        pc, po = c.iloc[-2], o.iloc[-2]
        body = abs(lc - lo)
        up_sh = lh - max(lc, lo)
        dn_sh = min(lc, lo) - ll
        avg_r = (h - l).mean()

        if body < avg_r * 0.10:
            return "Doji", "WATCH", "Doji candle signals market indecision — buyers and sellers are in balance. Monitor for a directional breakout next session."
        if dn_sh > body * 2 and up_sh < body * 0.5 and lc > lo and pc < po:
            return "Hammer", "BUY", "Hammer detected — a bullish reversal signal. Strong buying pressure at lower levels rejected the downside. Entry on confirmation."
        if up_sh > body * 2 and dn_sh < body * 0.5 and lc < lo:
            return "Shooting Star", "SELL", "Shooting Star — bearish reversal. Sellers rejected higher prices firmly. Caution on longs; confirmation needed."
        if lc > lo and pc < po and lc > po and lo < pc and body > abs(pc - po):
            return "Bullish Engulfing", "BUY", "Bullish Engulfing — strong reversal. Current session completely absorbed prior bearish candle. High-conviction bullish setup."
        if lc < lo and pc > po and lc < po and lo > pc and body > abs(pc - po):
            return "Bearish Engulfing", "SELL", "Bearish Engulfing — strong reversal. Bears overpowered bulls entirely. Exit longs or consider defensive positioning."
        if len(r) >= 3:
            c0, c1, c2 = c.iloc[-3], c.iloc[-2], c.iloc[-1]
            o0, o1, o2 = o.iloc[-3], o.iloc[-2], o.iloc[-1]
            if c0 < o0 and abs(c1 - o1) < avg_r * 0.3 and c2 > o2 and c2 > (c0 + o0) / 2:
                return "Morning Star", "BUY", "Morning Star — classic 3-candle bullish reversal. Indecision after bearish move resolved by strong bullish close."
            if c0 > o0 and abs(c1 - o1) < avg_r * 0.3 and c2 < o2 and c2 < (c0 + o0) / 2:
                return "Evening Star", "SELL", "Evening Star — 3-candle bearish reversal. Bulls lost conviction; bears took control. High reliability reversal signal."
        if lc > lo and body > avg_r * 1.5:
            return "Strong Bullish Candle", "BUY", "Above-average bullish candle. Strong buying momentum with decisive close. Volume confirmation strengthens the case."
        if lc < lo and body > avg_r * 1.5:
            return "Strong Bearish Candle", "SELL", "Above-average bearish candle. Sellers dominating with strong conviction. Risk management advised for open longs."

        sig = "BUY" if lc > pc else ("SELL" if lc < pc else "HOLD")
        return "Normal Candle", sig, f"No distinct candlestick pattern. Stock is {'gaining' if lc > pc else 'losing'} momentum with moderate activity."


# ─────────────────────────────────────────────
#  Stock Diagnosis Engine
# ─────────────────────────────────────────────

class DiagnosisEngine:
    """
    Composite score (0–100):
      Trend     25%
      Momentum  25%
      Volatility 20%
      Volume    15%
      Regime    15%
    """

    def run(self, df: pd.DataFrame, symbol: str, india_vix: float = 15.0) -> DiagnosisResult:
        if len(df) < 20:
            return self._empty(symbol)

        c, h, l, v = df["close"], df["high"], df["low"], df["volume"]
        price = c.iloc[-1]

        s20 = TI.sma(c, 20).iloc[-1]
        s50 = TI.sma(c, 50).iloc[-1]
        s200 = TI.sma(c, min(200, len(df))).iloc[-1]
        e20 = TI.ema(c, 20).iloc[-1]
        rsi = TI.rsi(c).iloc[-1]
        ml, ms, _ = TI.macd(c)
        bbu, bbm, bbl = TI.bollinger(c)
        atr = TI.atr(h, l, c).iloc[-1]
        adx = TI.adx(h, l, c).iloc[-1]
        sk, sd = TI.stoch(h, l, c)
        obv = TI.obv(c, v).iloc[-1]
        vwap = TI.vwap(h, l, c, v).iloc[-1]

        # Trend Score
        ts = 50.0
        ts += 10 if price > s20 else -10
        ts += 10 if price > s50 else -10
        ts += 15 if price > s200 else -15
        ts += 7 if s20 > s50 else -7
        ts += 8 if s50 > s200 else -8
        ts = float(np.clip(ts, 0, 100))

        # Momentum Score
        ms_ = 50.0 + (rsi - 50) * 0.8
        ms_ += 10 if ml.iloc[-1] > ms.iloc[-1] else -10
        ms_ += 8 if sk.iloc[-1] > 50 else -8
        ms_ = float(np.clip(ms_, 0, 100))

        # Volatility Score
        atr_pct = atr / price * 100 if price > 0 else 0
        vix_f = max(0, 1 - (india_vix - 12) / 25)
        bb_pos = (price - bbl.iloc[-1]) / (bbu.iloc[-1] - bbl.iloc[-1] + 1e-10)
        vs = 50.0 + (vix_f - 0.5) * 30
        vs += 15 if 0.3 < bb_pos < 0.7 else (-20 if bb_pos > 0.9 or bb_pos < 0.1 else 0)
        vs += 10 if atr_pct < 2 else (-15 if atr_pct > 4 else 0)
        vs = float(np.clip(vs, 0, 100))

        # Volume Score
        vs20 = TI.sma(v, 20).iloc[-1]
        vr = v.iloc[-1] / (vs20 + 1e-10)
        volsc = 50.0
        volsc += 25 if vr > 1.5 else (15 if vr > 1.2 else (-20 if vr < 0.7 else 0))
        obv_t = obv - TI.obv(c, v).iloc[-5] if len(c) > 5 else 0
        volsc += 10 if obv_t > 0 else -10
        volsc = float(np.clip(volsc, 0, 100))

        # Regime Score
        regime, conf = RegimeClassifier.classify(df)
        rs = {
            "STRONG_BULL": min(95, 75 + conf * 20),
            "BULL": min(88, 65 + conf * 15),
            "SIDEWAYS_BULL": 60.0,
            "SIDEWAYS": 50.0,
            "SIDEWAYS_BEAR": 40.0,
            "BEAR": max(15, 35 - conf * 10),
            "STRONG_BEAR": max(5, 25 - conf * 15),
            "HIGH_VOLATILE": 35.0,
        }.get(regime, 50.0)

        overall = float(np.clip(ts * .25 + ms_ * .25 + vs * .20 + volsc * .15 + rs * .15, 0, 100))
        pattern, signal, expl = PatternRecognizer.detect(df)
        prediction = self._prediction(overall, regime, rsi, ts, df)

        rh = float(h.tail(20).max())
        rl = float(l.tail(20).min())
        s1 = float(l.tail(5).min())
        r1 = float(h.tail(5).max())

        indicators = {
            "rsi": round(rsi, 2), "macd": round(ml.iloc[-1], 4), "macd_signal": round(ms.iloc[-1], 4),
            "sma_20": round(s20, 2), "sma_50": round(s50, 2), "sma_200": round(s200, 2),
            "ema_20": round(e20, 2), "atr": round(atr, 2),
            "bb_upper": round(bbu.iloc[-1], 2), "bb_lower": round(bbl.iloc[-1], 2), "bb_middle": round(bbm.iloc[-1], 2),
            "adx": round(adx, 2), "stoch_k": round(sk.iloc[-1], 2), "stoch_d": round(sd.iloc[-1], 2),
            "obv": round(obv, 0), "vwap": round(vwap, 2), "india_vix": india_vix,
        }
        key_levels = {
            "support_1": round(s1, 2), "support_2": round(rl, 2),
            "resistance_1": round(r1, 2), "resistance_2": round(rh, 2),
            "pivot": round((rh + rl + price) / 3, 2),
        }
        return DiagnosisResult(
            symbol=symbol, regime=regime, regime_confidence=round(conf, 3),
            overall_score=round(overall, 2), trend_score=round(ts, 2),
            momentum_score=round(ms_, 2), volatility_score=round(vs, 2),
            volume_score=round(volsc, 2), regime_score=round(rs, 2),
            indicators=indicators, ai_pattern=pattern, ai_signal=signal,
            ai_explanation=expl, ai_prediction=prediction, key_levels=key_levels,
        )

    def _prediction(self, score, regime, rsi, ts, df):
        c = df["close"]
        price = c.iloc[-1]
        ch5 = (price - c.iloc[-6]) / c.iloc[-6] * 100 if len(c) > 5 else 0
        rl = RegimeClassifier.LABELS.get(regime, regime)
        outlook = "bullish" if score >= 60 else ("bearish" if score <= 40 else "neutral")
        lines = [
            f"Market Regime: {rl}",
            f"Current Price: ₹{price:.2f}  |  5-Day Change: {ch5:+.2f}%",
            "",
            f"Diagnosis Score: {score:.1f}/100 — Market posture is {outlook}.",
        ]
        if rsi > 70:
            lines.append("⚠ RSI overbought (>70). Elevated risk of short-term pullback.")
        elif rsi < 30:
            lines.append("⚠ RSI oversold (<30). Potential mean-reversion bounce possible.")
        else:
            lines.append(f"RSI at {rsi:.1f} — within healthy range, no extreme reading.")
        if ts > 70:
            lines.append("Trend strongly bullish — price above all key moving averages.")
        elif ts < 30:
            lines.append("Trend bearish — price below key MAs. Exercise caution.")
        lines += [
            "",
            "Near-Term Outlook: " + (
                "Expect continuation of uptrend." if score > 65
                else ("Sustained selling pressure likely." if score < 35
                      else "Range-bound price action expected.")
            ),
            "⚡ Always verify with next session open and volume before acting.",
        ]
        return "\n".join(lines)

    def _empty(self, symbol):
        return DiagnosisResult(
            symbol=symbol, regime="UNKNOWN", regime_confidence=0,
            overall_score=0, trend_score=0, momentum_score=0,
            volatility_score=0, volume_score=0, regime_score=0,
            indicators={}, ai_pattern="Insufficient Data",
            ai_signal="HOLD", ai_explanation="Not enough historical data for analysis.",
            ai_prediction="Unable to generate prediction.", key_levels={},
        )


# ─────────────────────────────────────────────
#  Market Health Engine (NSE vs BSE)
# ─────────────────────────────────────────────

class MarketHealthEngine:
    """
    Generates a holistic Market Health Score (0–100) and regime
    (STABLE / CAUTIOUS / STRESSED) by aggregating across NSE & BSE stocks.
    Also computes exchange-level structural difference (NSE vs BSE).
    """

    def compute(
        self,
        nse_scores: list,
        bse_scores: list,
        india_vix: float,
        advancers: int,
        total: int,
    ) -> MarketHealthResult:
        nse_avg = float(np.mean(nse_scores)) if nse_scores else 50.0
        bse_avg = float(np.mean(bse_scores)) if bse_scores else 50.0
        combined = float(np.mean(nse_scores + bse_scores)) if (nse_scores or bse_scores) else 50.0
        diff = round(nse_avg - bse_avg, 2)
        breadth = advancers / max(total, 1)

        # VIX penalty
        if india_vix > 25:
            vix_penalty = -20
        elif india_vix > 20:
            vix_penalty = -10
        elif india_vix < 14:
            vix_penalty = 5
        else:
            vix_penalty = 0

        # Breadth bonus
        breadth_bonus = (breadth - 0.5) * 20

        health = float(np.clip(combined + vix_penalty + breadth_bonus, 0, 100))

        # Regime
        if health >= 65 and india_vix < 18:
            regime = "STABLE"
        elif health >= 45:
            regime = "CAUTIOUS"
        else:
            regime = "STRESSED"

        narrative = self._narrative(health, regime, india_vix, diff, breadth)

        return MarketHealthResult(
            health_score=round(health, 2),
            regime=regime,
            nse_score=round(nse_avg, 2),
            bse_score=round(bse_avg, 2),
            nse_vs_bse_diff=diff,
            india_vix=india_vix,
            breadth_ratio=round(breadth, 3),
            narrative=narrative,
            indicators_summary={
                "nse_stock_count": len(nse_scores),
                "bse_stock_count": len(bse_scores),
                "advancers": advancers,
                "total_stocks": total,
                "vix_penalty": vix_penalty,
                "breadth_bonus": round(breadth_bonus, 2),
            },
        )

    def _narrative(self, score, regime, vix, diff, breadth):
        parts = []
        # Regime sentence
        if regime == "STABLE":
            parts.append(f"The market is structurally STABLE with a Health Score of {score:.1f}/100.")
        elif regime == "CAUTIOUS":
            parts.append(f"The market is in a CAUTIOUS state. Health Score: {score:.1f}/100. Investors should monitor developments closely.")
        else:
            parts.append(f"⚠ Market is STRESSED. Health Score: {score:.1f}/100. Elevated risk environment — defensive positioning advised.")

        # VIX
        if vix > 22:
            parts.append(f"India VIX at {vix:.1f} signals elevated fear and uncertainty in options markets.")
        elif vix < 14:
            parts.append(f"India VIX at {vix:.1f} — complacency levels. Low volatility can precede sharp moves.")
        else:
            parts.append(f"India VIX at {vix:.1f} is within normal range.")

        # Exchange diff
        if abs(diff) > 3:
            leader = "NSE" if diff > 0 else "BSE"
            parts.append(f"Notable exchange divergence: {leader} is outperforming by {abs(diff):.1f} points — worth monitoring for structural imbalances.")
        else:
            parts.append("NSE and BSE are moving in close alignment — no exchange-level divergence detected.")

        # Breadth
        if breadth > 0.65:
            parts.append(f"Market breadth is positive ({breadth*100:.0f}% advancers) — broad-based participation supports the current move.")
        elif breadth < 0.35:
            parts.append(f"Market breadth is weak ({breadth*100:.0f}% advancers) — narrow participation may signal unsustainable action.")
        else:
            parts.append(f"Market breadth is mixed ({breadth*100:.0f}% advancers) — selective movement across sectors.")

        return " ".join(parts)
