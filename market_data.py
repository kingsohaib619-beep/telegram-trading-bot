import os
from typing import List, Dict
import httpx

API_KEY = os.getenv("TWELVE_DATA_API_KEY")
BASE_URL = "https://api.twelvedata.com/time_series"

class MarketDataError(Exception):
    pass

async def get_candles(symbol: str, interval: str, outputsize: int = 120) -> List[Dict]:
    if not API_KEY:
        raise MarketDataError("TWELVE_DATA_API_KEY غير موجود في Environment Variables.")

    params = {
        "symbol": symbol,
        "interval": interval,
        "outputsize": outputsize,
        "apikey": API_KEY,
        "format": "JSON",
    }

    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get(BASE_URL, params=params)

    if response.status_code != 200:
        raise MarketDataError(f"HTTP {response.status_code}: {response.text[:500]}")

    data = response.json()

    if data.get("status") == "error":
        raise MarketDataError(data.get("message", "Unknown Twelve Data error"))

    values = data.get("values")
    if not values:
        raise MarketDataError("لم تصل بيانات شموع.")

    # API returns newest first; analysis expects oldest first.
    values.reverse()

    candles = []
    for x in values:
        try:
            candles.append({
                "datetime": x["datetime"],
                "open": float(x["open"]),
                "high": float(x["high"]),
                "low": float(x["low"]),
                "close": float(x["close"]),
                "volume": float(x.get("volume", 0) or 0),
            })
        except (KeyError, ValueError) as e:
            raise MarketDataError(f"بيانات شمعة غير صالحة: {e}")

    return candles
