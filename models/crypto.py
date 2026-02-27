from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class Crypto(BaseModel):
    """
    Unified cryptocurrency view used in lists.
    """
    id: str
    name: str
    symbol: str
    current_price: Optional[float] = None
    market_cap: Optional[float] = None
    total_volume: Optional[float] = None
    price_change_24h: Optional[float] = None
    price_change_percentage_24h: Optional[float] = None
    prediction: Optional["Prediction"] = None


class Prediction(BaseModel):
    """
    Simple single-point prediction (not used by the main OpenAI flow).
    Kept for compatibility.
    """
    predicted_price: float
    confidence: float
    prediction_date: str


class HistoricalData(BaseModel):
    """
    Normalized historical OHLC snapshot (we currently use close price + volume).
    """
    date: str
    price: float
    volume: float


class Predictions(BaseModel):
    """
    Multi-horizon predictions returned by the API and shown on the frontend.
    Primary focus: 2h, 3h, 6h (intraday). Secondary: 7d, 30d, 90d.
    """
    two_hours: float
    three_hours: float
    six_hours: float
    short_term: float   # 7 days
    medium_term: float  # 30 days
    long_term: float    # 90 days
    confidence: float


class SourceSnapshot(BaseModel):
    """
    Per‑source unified snapshot so OpenAI can see data from all platforms.
    """
    source: str  # e.g. "Binance", "CoinGecko", "Coinbase", "Blockchain.com"
    symbol: str
    current_price: Optional[float] = None
    market_cap: Optional[float] = None
    total_volume: Optional[float] = None
    price_change_24h: Optional[float] = None
    price_change_percentage_24h: Optional[float] = None


class DepthLevel(BaseModel):
    """
    Buy/sell pressure at a single depth band (e.g. within ±1% of mid price).
    - buy_pressure_usd: total $ of limit BUY orders within this % below current price (bids).
    - sell_pressure_usd: total $ of limit SELL orders within this % above current price (asks).
    """
    depth_pct: int  # 1, 2, ..., 10
    buy_pressure_usd: float
    sell_pressure_usd: float


class OrderBookDepth(BaseModel):
    """
    Order book depth from one exchange. Used for short-term prediction:
    when sell pressure grows vs buy pressure, price is more likely to turn down.
    """
    exchange: str
    symbol: str
    current_price: float
    depth_levels: List[DepthLevel]  # 1% through 10% depth


class LiquidationLevel(BaseModel):
    """Aggregated liquidation cluster (longs or shorts) at a price level."""
    price: float
    size_usd: float
    side: str  # "long" or "short"


class LiquidationData(BaseModel):
    """
    Leverage/liquidation context. When price approaches large liquidation clusters,
    cascading liquidations can amplify moves (long liquidations → more downside, etc.).
    """
    symbol: str
    # Liquidation clusters: when many positions are liquidated here, price can spike further
    long_liquidations: Optional[List[LiquidationLevel]] = None   # price levels below current
    short_liquidations: Optional[List[LiquidationLevel]] = None  # price levels above current
    source_note: Optional[str] = None  # e.g. "Binance Futures", "Coinglass"


class CryptoDetail(Crypto):
    """
    Detailed unified view for a single asset.
    """
    historical_data: Optional[List[HistoricalData]] = None
    predictions: Optional[Predictions] = None
    # Per‑source current snapshots (used for OpenAI prompt and debugging)
    sources: Optional[List[SourceSnapshot]] = None
    # Order book depth from major exchanges (buy/sell pressure within 1–10% of price)
    order_book_depths: Optional[List[OrderBookDepth]] = None
    # Leverage/liquidation data (optional; improves short-term prediction)
    liquidation_data: Optional[LiquidationData] = None