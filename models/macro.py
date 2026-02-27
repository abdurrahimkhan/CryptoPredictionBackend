from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class InterestRate(BaseModel):
    """
    Interest rate information from central banks
    """
    country: str  # e.g., "US", "EU", "UK"
    central_bank: str  # e.g., "Federal Reserve", "ECB"
    rate: Optional[float] = None
    rate_type: str  # e.g., "Federal Funds Rate", "Base Rate"
    last_updated: Optional[str] = None
    change: Optional[float] = None  # Change from previous rate
    trend: Optional[str] = None  # "increasing", "decreasing", "stable"


class EconomicIndicator(BaseModel):
    """
    Key economic indicators
    """
    name: str  # e.g., "GDP Growth", "Inflation Rate", "Unemployment Rate"
    country: str
    value: Optional[float] = None
    unit: str  # e.g., "%", "USD"
    period: str  # e.g., "Q4 2024", "December 2024"
    trend: Optional[str] = None  # "up", "down", "stable"


class FinancialNews(BaseModel):
    """
    Relevant financial news item
    """
    title: str
    source: str
    published_at: str
    relevance: str  # "high", "medium", "low"
    sentiment: Optional[str] = None  # "positive", "negative", "neutral"
    summary: Optional[str] = None


class MacroEconomicContext(BaseModel):
    """
    Unified macroeconomic context for predictions
    """
    interest_rates: List[InterestRate] = []
    economic_indicators: List[EconomicIndicator] = []
    financial_news: List[FinancialNews] = []
    market_sentiment: Optional[str] = None  # "bullish", "bearish", "neutral"
    risk_level: Optional[str] = None  # "low", "medium", "high"
    last_updated: str
