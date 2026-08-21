from dataclasses import dataclass
from typing import List, Dict
import math

@dataclass
class SignalResult:
    signal: str
    score: int
    price: float
    reasons: List[str]


def ema(values, period):
    if len(values) < period:
        return None
    k = 2 / (period + 1)
    result = sum(values[:period]) / period
    for price in values[period:]:
        result = price * k + result * (1 - k)
    return result


def rsi(values, period=14):
    if len(values) <= period:
        return None
    gains, losses = [], []
    for i in range(1, len(values)):
        diff = values[i] - values[i - 1]
        gains.append(max(diff, 0))
        losses.append(max(-diff, 0))
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def macd(values):
    fast = ema(values, 12)
    slow = ema(values, 26)
    if fast is None or slow is None:
        return None, None
    # For a lightweight bot we use current MACD and approximate signal line
    # from recent MACD values.
    macds = []
    for i in range(26, len(values) + 1):
        a = ema(values[:i], 12)
        b = ema(values[:i], 26)
        if a is not None and b is not None:
            macds.append(a - b)
    line = macds[-1]
    signal = ema(macds, 9) if len(macds) >= 9 else None
    return line, signal


def bollinger(values, period=20, mult=2):
    if len(values) < period:
        return None, None, None
    window = values[-period:]
    mean = sum(window) / period
    variance = sum((x - mean) ** 2 for x in window) / period
    sd = math.sqrt(variance)
    return mean - mult * sd, mean, mean + mult * sd


def analyze(candles: List[Dict]) -> SignalResult:
    if len(candles) < 60:
        raise ValueError("Not enough candles for analysis.")

    closes = [c["close"] for c in candles]
    highs = [c["high"] for c in candles]
    lows = [c["low"] for c in candles]
    price = closes[-1]

    e9 = ema(closes, 9)
    e21 = ema(closes, 21)
    e50 = ema(closes, 50)
    r = rsi(closes, 14)
    m, ms = macd(closes)
    lower, middle, upper = bollinger(closes, 20, 2)

    buy = 0
    sell = 0
    buy_reasons, sell_reasons = [], []

    # Trend / EMA: 30 points
    if e9 > e21:
        buy += 15
        buy_reasons.append("EMA 9 أعلى من EMA 21")
    elif e9 < e21:
        sell += 15
        sell_reasons.append("EMA 9 أسفل EMA 21")

    if e21 > e50:
        buy += 15
        buy_reasons.append("الاتجاه المتوسط صاعد")
    elif e21 < e50:
        sell += 15
        sell_reasons.append("الاتجاه المتوسط هابط")

    # RSI: 20 points, avoiding entries in extreme zones
    if 52 <= r <= 68:
        buy += 20
        buy_reasons.append(f"RSI يدعم الصعود ({r:.1f})")
    elif 32 <= r <= 48:
        sell += 20
        sell_reasons.append(f"RSI يدعم الهبوط ({r:.1f})")
    elif r > 70:
        sell += 8
        sell_reasons.append(f"RSI مرتفع ({r:.1f})")
    elif r < 30:
        buy += 8
        buy_reasons.append(f"RSI منخفض ({r:.1f})")

    # MACD: 20 points
    if m is not None and ms is not None:
        if m > ms and m > 0:
            buy += 20
            buy_reasons.append("MACD إيجابي")
        elif m < ms and m < 0:
            sell += 20
            sell_reasons.append("MACD سلبي")
        elif m > ms:
            buy += 10
        else:
            sell += 10

    # Bollinger / price position: 15 points
    if lower is not None:
        if price > middle:
            buy += 10
            buy_reasons.append("السعر فوق منتصف Bollinger")
        elif price < middle:
            sell += 10
            sell_reasons.append("السعر تحت منتصف Bollinger")

        if price <= lower:
            buy += 5
            buy_reasons.append("السعر قريب من الحد السفلي")
        elif price >= upper:
            sell += 5
            sell_reasons.append("السعر قريب من الحد العلوي")

    # Last candle momentum: 15 points
    body = closes[-1] - candles[-1]["open"]
    recent_range = max(highs[-1] - lows[-1], 1e-12)
    body_ratio = abs(body) / recent_range
    if body > 0 and body_ratio >= 0.55:
        buy += 15
        buy_reasons.append("شمعة صاعدة قوية")
    elif body < 0 and body_ratio >= 0.55:
        sell += 15
        sell_reasons.append("شمعة هابطة قوية")

    score = max(buy, sell)

    # Require directional advantage and minimum confidence.
    if buy >= 65 and buy >= sell + 10:
        signal = "BUY"
        reasons = buy_reasons
    elif sell >= 65 and sell >= buy + 10:
        signal = "SELL"
        reasons = sell_reasons
    else:
        signal = "WAIT"
        reasons = ["المؤشرات غير متوافقة بما يكفي للدخول."]

    return SignalResult(
        signal=signal,
        score=min(100, int(score)),
        price=price,
        reasons=reasons[:6],
    )
