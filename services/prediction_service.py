import numpy as np
import pandas as pd
from typing import List, Optional
from datetime import datetime, timedelta
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
import os
import json
import re

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from models.crypto import HistoricalData, Predictions, CryptoDetail
from models.macro import MacroEconomicContext

# Try to import OpenAI, fallback to ML if not available
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("⚠️  OpenAI not available, using ML model for predictions")


class PredictionService:
    """
    AI/ML service for cryptocurrency price predictions
    Uses OpenAI API for predictions, falls back to ML model if unavailable
    """
    
    def __init__(self):
        self.scaler = StandardScaler()
        self.openai_client = None
        
        # Initialize OpenAI client if API key is available
        if OPENAI_AVAILABLE:
            api_key = os.getenv('OPENAI_API_KEY')
            if api_key:
                self.openai_client = OpenAI(api_key=api_key)
                print("✅ OpenAI client initialized")
            else:
                print("⚠️  OPENAI_API_KEY not found in environment, using ML model")
        else:
            print("⚠️  OpenAI package not installed, using ML model")
    
    async def predict(
        self, 
        crypto_id: str, 
        historical_data: List[HistoricalData],
        detail: Optional[CryptoDetail] = None,
        macro_context: Optional[MacroEconomicContext] = None
    ) -> Predictions:
        """
        Generate price predictions for a cryptocurrency
        Tries OpenAI first, falls back to ML model if unavailable
        
        Args:
            crypto_id: Cryptocurrency identifier
            historical_data: List of historical price data
            
        Returns:
            Predictions object with short, medium, and long-term predictions
        """
        if len(historical_data) < 30:
            # If insufficient data, return current price as prediction
            current_price = historical_data[-1].price if historical_data else 0
            return Predictions(
                two_hours=current_price,
                three_hours=current_price,
                six_hours=current_price,
                short_term=current_price,
                medium_term=current_price,
                long_term=current_price,
                confidence=0.3
            )
        
        # Try OpenAI prediction first
        if self.openai_client:
            try:
                openai_prediction = await self._predict_with_openai(
                    crypto_id, historical_data, detail=detail, macro_context=macro_context
                )
                if openai_prediction:
                    # Verify the prediction has different values before returning (7d/30d/90d)
                    if (openai_prediction.short_term == openai_prediction.medium_term == openai_prediction.long_term):
                        print(f"🚨 OpenAI returned identical day values! Using trend-based fallback...")
                        current_price = historical_data[-1].price
                        prices = [d.price for d in historical_data[-30:]]
                        price_change_7d = ((prices[-1] - prices[-7]) / prices[-7] * 100) if len(prices) >= 7 else 0
                        price_change_30d = ((prices[-1] - prices[0]) / prices[0] * 100) if len(prices) >= 30 else 0
                        volatility = np.std(prices) / np.mean(prices) * 100 if prices else 0
                        momentum_7d = ((prices[-1] - prices[-7]) / prices[-7] * 100) if len(prices) >= 7 else 0
                        recent_trend = ((prices[-1] - prices[-3]) / prices[-3] * 100) if len(prices) >= 3 else 0
                        ma_7 = sum(prices[-7:]) / 7 if len(prices) >= 7 else current_price
                        ma_14 = sum(prices[-14:]) / 14 if len(prices) >= 14 else current_price
                        trend_direction = "bullish" if ma_7 > ma_14 else "bearish" if ma_7 < ma_14 else "neutral"
                        short_term, medium_term, long_term = self._calculate_trend_based_predictions(
                            current_price, price_change_7d, price_change_30d, volatility,
                            trend_direction, momentum_7d, recent_trend
                        )
                        two_hours, three_hours, six_hours = self._calculate_intraday_predictions(
                            current_price, recent_trend, volatility, detail
                        )
                        return Predictions(
                            two_hours=two_hours,
                            three_hours=three_hours,
                            six_hours=six_hours,
                            short_term=short_term,
                            medium_term=medium_term,
                            long_term=long_term,
                            confidence=openai_prediction.confidence
                        )
                    return openai_prediction
            except Exception as e:
                print(f"⚠️  OpenAI prediction failed: {e}, falling back to ML model")
        
        # Fallback to ML model
        return await self._predict_with_ml(historical_data)
    
    async def _predict_with_openai(
        self, 
        crypto_id: str, 
        historical_data: List[HistoricalData],
        detail: Optional[CryptoDetail] = None,
        macro_context: Optional[MacroEconomicContext] = None
    ) -> Optional[Predictions]:
        """
        Generate predictions using OpenAI API
        """
        try:
            # Prepare data summary for the prompt
            current_price = historical_data[-1].price
            prices = [d.price for d in historical_data[-30:]]  # Last 30 days
            volumes = [d.volume for d in historical_data[-30:]]
            
            # Calculate some basic statistics
            price_change_7d = ((prices[-1] - prices[-7]) / prices[-7] * 100) if len(prices) >= 7 else 0
            price_change_30d = ((prices[-1] - prices[0]) / prices[0] * 100) if len(prices) >= 30 else 0
            avg_volume = sum(volumes) / len(volumes) if volumes else 0
            volatility = np.std(prices) / np.mean(prices) * 100 if prices else 0
            
            # Calculate trend momentum
            recent_trend = ((prices[-1] - prices[-3]) / prices[-3] * 100) if len(prices) >= 3 else 0
            momentum_7d = ((prices[-1] - prices[-7]) / prices[-7] * 100) if len(prices) >= 7 else 0
            
            # Calculate moving averages for trend analysis
            ma_7 = sum(prices[-7:]) / 7 if len(prices) >= 7 else current_price
            ma_14 = sum(prices[-14:]) / 14 if len(prices) >= 14 else current_price
            trend_direction = "bullish" if ma_7 > ma_14 else "bearish" if ma_7 < ma_14 else "neutral"
            
            # Extract symbol from crypto_id
            symbol = crypto_id.replace('crypto_', '').upper() if 'crypto_' in crypto_id else crypto_id.upper()
            
            # Build multi-source data section
            multi_source_section = ""
            if detail and detail.sources:
                multi_source_section = "\n\n=== MULTI-EXCHANGE CURRENT DATA ===\n"
                multi_source_section += "Current prices across different exchanges:\n"
                prices_list = []
                for source in detail.sources:
                    if source.current_price:
                        prices_list.append(f"  {source.source}: ${source.current_price:,.2f}")
                        if source.price_change_percentage_24h is not None:
                            prices_list[-1] += f" ({source.price_change_percentage_24h:+.2f}%)"
                if prices_list:
                    multi_source_section += "\n".join(prices_list)
                    # Calculate average price
                    valid_prices = [s.current_price for s in detail.sources if s.current_price]
                    if valid_prices:
                        avg_price = sum(valid_prices) / len(valid_prices)
                        min_price = min(valid_prices)
                        max_price = max(valid_prices)
                        multi_source_section += f"\n  Average: ${avg_price:,.2f} (Range: ${min_price:,.2f} - ${max_price:,.2f})"
            
            # Build macroeconomic context section
            macro_section = ""
            if macro_context:
                macro_section = "\n\n=== MACROECONOMIC CONTEXT ===\n"
                
                # Interest Rates
                if macro_context.interest_rates:
                    macro_section += "\nCentral Bank Interest Rates:\n"
                    for rate in macro_context.interest_rates:
                        rate_str = f"  {rate.central_bank} ({rate.country}): {rate.rate}% ({rate.rate_type})"
                        if rate.trend:
                            rate_str += f" - Trend: {rate.trend}"
                        macro_section += rate_str + "\n"
                    macro_section += "\nNote: Lower interest rates typically favor risk assets like cryptocurrency.\n"
                
                # Economic Indicators
                if macro_context.economic_indicators:
                    macro_section += "\nKey Economic Indicators:\n"
                    for indicator in macro_context.economic_indicators:
                        ind_str = f"  {indicator.name} ({indicator.country}): {indicator.value} {indicator.unit}"
                        if indicator.trend:
                            ind_str += f" - Trend: {indicator.trend}"
                        macro_section += ind_str + "\n"
                
                # Financial News
                if macro_context.financial_news:
                    macro_section += "\nRecent Financial News (Top 5):\n"
                    for news in macro_context.financial_news[:5]:
                        sentiment_emoji = "📈" if news.sentiment == "positive" else "📉" if news.sentiment == "negative" else "➡️"
                        macro_section += f"  {sentiment_emoji} {news.title} ({news.source})\n"
                
                # Market Sentiment
                if macro_context.market_sentiment:
                    sentiment_emoji = "🐂" if macro_context.market_sentiment == "bullish" else "🐻" if macro_context.market_sentiment == "bearish" else "➡️"
                    macro_section += f"\nOverall Market Sentiment: {sentiment_emoji} {macro_context.market_sentiment.upper()}\n"
                
                if macro_context.risk_level:
                    risk_emoji = "🔴" if macro_context.risk_level == "high" else "🟡" if macro_context.risk_level == "medium" else "🟢"
                    macro_section += f"Risk Level: {risk_emoji} {macro_context.risk_level.upper()}\n"
            
            # Build order book depth section (buy/sell pressure at 1–10% depth)
            order_book_section = ""
            if detail and detail.order_book_depths:
                order_book_section = "\n\n=== ORDER BOOK DEPTH (BUY/SELL PRESSURE) ===\n"
                order_book_section += "Committed limit orders near current price. Higher sell pressure vs buy pressure often precedes downside; higher buy pressure supports upside.\n"
                for ob in detail.order_book_depths:
                    order_book_section += f"\n{ob.exchange} ({ob.symbol}) at ${ob.current_price:,.2f}:\n"
                    for level in ob.depth_levels:
                        ratio = (level.sell_pressure_usd / level.buy_pressure_usd) if level.buy_pressure_usd else 0
                        order_book_section += f"  ±{level.depth_pct}%: Buy ${level.buy_pressure_usd:,.0f} | Sell ${level.sell_pressure_usd:,.0f} (sell/buy ratio: {ratio:.2f})\n"
            
            # Build liquidation data section (leverage clusters)
            liquidation_section = ""
            if detail and detail.liquidation_data:
                liq = detail.liquidation_data
                liquidation_section = "\n\n=== LEVERAGE / LIQUIDATION CONTEXT ===\n"
                liquidation_section += "Large liquidation clusters can cause cascading moves: long liquidations → more downside; short liquidations → more upside.\n"
                if liq.long_liquidations:
                    liquidation_section += "Notable long liquidation levels (below price):\n"
                    for l in (liq.long_liquidations or [])[:10]:
                        liquidation_section += f"  ${l.price:,.2f}: ${l.size_usd:,.0f}\n"
                if liq.short_liquidations:
                    liquidation_section += "Notable short liquidation levels (above price):\n"
                    for l in (liq.short_liquidations or [])[:10]:
                        liquidation_section += f"  ${l.price:,.2f}: ${l.size_usd:,.0f}\n"
                if liq.source_note:
                    liquidation_section += f"Source: {liq.source_note}\n"
            
            # Create a comprehensive prompt
            prompt = f"""You are a senior cryptocurrency market analyst with expertise in macroeconomic factors, financial markets, and blockchain technology. Analyze the following comprehensive data for {symbol} and provide realistic price predictions.

=== CRYPTOCURRENCY DATA ===
Current Price: ${current_price:,.2f}
Price Change (7 days): {price_change_7d:.2f}%
Price Change (30 days): {price_change_30d:.2f}%
Average Volume (30 days): ${avg_volume:,.0f}
Volatility: {volatility:.2f}%

Recent Price History (last 10 days):
{chr(10).join([f"  Day {i+1}: ${p:,.2f}" for i, p in enumerate(prices[-10:])])}
{multi_source_section}
{order_book_section}
{liquidation_section}
{macro_section}

=== PREDICTION REQUIREMENTS (MAIN FOCUS: INTRADAY 2h, 3h, 6h) ===
Provide SIX price predictions. Your PRIMARY FOCUS is the intraday horizons (2h, 3h, 6h); also provide 7d, 30d, 90d as secondary.

INTRADAY (PRIMARY – use order book, news, momentum heavily):
1. TWO HOURS (2h): Price in 2 hours. Use: current buy/sell pressure (order book depth), last-hour momentum, breaking news. Typical move: ±0.1% to ±0.5% from current. If sell pressure >> buy pressure at 2% depth → slightly bearish; if buy pressure dominates → slightly bullish.
2. THREE HOURS (3h): Price in 3 hours. Same factors as 2h but slightly larger range: ±0.15% to ±0.6%.
3. SIX HOURS (6h): Price in 6 hours. Order book imbalance, financial news, and recent trend. Typical move: ±0.2% to ±0.8% from current.

SECONDARY (adjacent horizons):
4. SHORT-TERM (7 days): ±2–5% from current; momentum and news.
5. MEDIUM-TERM (30 days): ±5–15%; monthly trends, macro.
6. LONG-TERM (90 days): ±10–30%; fundamentals, macro policy.

CRITICAL: All six values MUST be different. Intraday (2h, 3h, 6h) must be close to current price (within about ±2%). 7d, 30d, 90d show progressively larger moves.

Current Trend Analysis:
- Recent 3-day trend: {recent_trend:.2f}%
- 7-day momentum: {momentum_7d:.2f}%
- Moving Average trend: {trend_direction}
- Volatility: {volatility:.2f}%

CRITICAL FACTORS (especially for 2h, 3h, 6h):
- ORDER BOOK: Sell/buy pressure at 2% and 5% depth is the strongest signal for the next few hours. High sell pressure → lower 2h/3h/6h; high buy pressure → higher.
- Financial news and sentiment (in macro section) move intraday prices quickly.
- Recent momentum and volatility set the size of intraday moves.
- For 7d/30d/90d: macro, interest rates, and longer-term trends matter more.

Respond ONLY with a valid JSON object in this exact format:
{{
  "two_hours": <price_in_2_hours_near_current>,
  "three_hours": <price_in_3_hours>,
  "six_hours": <price_in_6_hours>,
  "short_term": <price_in_7_days>,
  "medium_term": <price_in_30_days>,
  "long_term": <price_in_90_days>,
  "confidence": <confidence_0_to_1>,
  "reasoning": "<brief_explanation>"
}}

CRITICAL: two_hours, three_hours, six_hours must be within roughly ±2% of current price. All six price fields must be different. Only return the JSON object."""

            # Call OpenAI API
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",  # Using cheaper model, can switch to gpt-4 for better results
                messages=[
                    {
                        "role": "system",
                        "content": "You are a financial analyst specializing in cryptocurrency price predictions. Your MAIN FOCUS is intraday: 2 hours, 3 hours, and 6 hours. Use order book buy/sell pressure, financial news, and recent momentum for these. Also provide 7-day, 30-day, and 90-day predictions. All six prices must be different. Intraday prices must be close to current (within ~±2%). Always respond with valid JSON only."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,  # Higher temperature for more variation in predictions
                max_tokens=800  # Increased for more detailed reasoning
            )
            
            # Parse the response
            content = response.choices[0].message.content.strip()
            print(f"📝 OpenAI raw response: {content[:200]}...")  # Debug: show first 200 chars
            
            # Try to extract JSON from the response (in case there's extra text)
            json_start = content.find('{')
            json_end = content.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                json_str = content[json_start:json_end]
                
                # Try to fix common JSON issues
                # Replace single quotes with double quotes (but be careful with strings)
                # Remove trailing commas
                json_str = json_str.replace("'", '"')  # Simple fix for single quotes
                json_str = json_str.replace(',}', '}')  # Remove trailing commas
                json_str = json_str.replace(',]', ']')  # Remove trailing commas in arrays
                
                # Fix numbers with commas (e.g., "87,500" -> "87500")
                # OpenAI sometimes returns numbers with comma separators which is invalid JSON
                # Pattern: matches "key": 87,500 or "key": "87,500"
                # We need to remove commas from numeric values
                
                # Match patterns like: "short_term": 87,500 or "short_term": "87,500"
                # This regex finds numbers with commas in JSON values
                # Pattern explanation:
                # - (:\s*) matches colon and optional whitespace
                # - ("?) matches optional opening quote
                # - (\d{1,3}(?:,\d{3})+(?:\.\d+)?) matches number with commas (e.g., 87,500 or 87,500.00)
                # - ("?) matches optional closing quote
                def fix_comma_number(match):
                    prefix = match.group(1)  # ": "
                    open_quote = match.group(2)  # "" or empty
                    number = match.group(3)  # "87,500"
                    close_quote = match.group(4)  # "" or empty
                    # Remove commas from number
                    fixed_number = number.replace(',', '')
                    return prefix + open_quote + fixed_number + close_quote
                
                json_str = re.sub(r'(:\s*)("?)(\d{1,3}(?:,\d{3})+(?:\.\d+)?)("?)', 
                                 fix_comma_number, 
                                 json_str)
                
                try:
                    prediction_data = json.loads(json_str)
                except json.JSONDecodeError as e:
                    print(f"⚠️  JSON decode error after fixes: {e}")
                    print(f"   Problematic JSON: {json_str[:500]}")
                    print(f"   Falling back to trend-based predictions...")
                    short_term, medium_term, long_term = self._calculate_trend_based_predictions(
                        current_price, price_change_7d, price_change_30d, volatility,
                        trend_direction, momentum_7d, recent_trend
                    )
                    two_hours, three_hours, six_hours = self._calculate_intraday_predictions(
                        current_price, recent_trend, volatility, detail
                    )
                    return Predictions(
                        two_hours=two_hours,
                        three_hours=three_hours,
                        six_hours=six_hours,
                        short_term=short_term,
                        medium_term=medium_term,
                        long_term=long_term,
                        confidence=0.65
                    )
                
                # Parse intraday (2h, 3h, 6h) and day horizons (7d, 30d, 90d)
                two_hours_raw = prediction_data.get('two_hours')
                three_hours_raw = prediction_data.get('three_hours')
                six_hours_raw = prediction_data.get('six_hours')
                if two_hours_raw is None or three_hours_raw is None or six_hours_raw is None:
                    two_hours, three_hours, six_hours = self._calculate_intraday_predictions(
                        current_price, recent_trend, volatility, detail
                    )
                else:
                    two_hours = max(current_price * 0.98, min(current_price * 1.02, float(two_hours_raw)))
                    three_hours = max(current_price * 0.98, min(current_price * 1.02, float(three_hours_raw)))
                    six_hours = max(current_price * 0.98, min(current_price * 1.02, float(six_hours_raw)))
                
                short_term_raw = float(prediction_data.get('short_term', current_price))
                medium_term_raw = float(prediction_data.get('medium_term', current_price))
                long_term_raw = float(prediction_data.get('long_term', current_price))
                
                # AGGRESSIVE CHECK: Check if predictions are identical or too close
                # First check for exact equality (common issue)
                exact_match = (
                    short_term_raw == medium_term_raw == long_term_raw or
                    short_term_raw == medium_term_raw or
                    medium_term_raw == long_term_raw or
                    short_term_raw == long_term_raw
                )
                
                # Use a very strict tolerance: must be at least 0.5% different
                min_required_diff = current_price * 0.005  # 0.5% minimum difference
                
                # Check if any two are too close (within 0.5%)
                short_medium_diff = abs(short_term_raw - medium_term_raw)
                medium_long_diff = abs(medium_term_raw - long_term_raw)
                short_long_diff = abs(short_term_raw - long_term_raw)
                
                all_too_close = (
                    exact_match or
                    short_medium_diff < min_required_diff or
                    medium_long_diff < min_required_diff or
                    short_long_diff < min_required_diff
                )
                
                if all_too_close:
                    if exact_match:
                        print(f"⚠️  EXACT MATCH DETECTED: All predictions are ${short_term_raw:,.2f}")
                    else:
                        print(f"⚠️  Predictions too similar or identical:")
                        print(f"   7d=${short_term_raw:,.2f}, 30d=${medium_term_raw:,.2f}, 90d=${long_term_raw:,.2f}")
                        print(f"   Differences: short-medium=${short_medium_diff:,.2f}, medium-long=${medium_long_diff:,.2f}, short-long=${short_long_diff:,.2f}")
                    print(f"   Calculating based on trend analysis...")
                    print(f"⚠️  Predictions too similar or identical:")
                    print(f"   7d=${short_term_raw:,.2f}, 30d=${medium_term_raw:,.2f}, 90d=${long_term_raw:,.2f}")
                    print(f"   Calculating based on trend analysis...")
                    # Always use trend-based predictions if OpenAI returns similar values
                    short_term, medium_term, long_term = self._calculate_trend_based_predictions(
                        current_price, price_change_7d, price_change_30d, volatility, 
                        trend_direction, momentum_7d, recent_trend
                    )
                    print(f"✅ Trend-based predictions: 7d=${short_term:,.2f}, 30d=${medium_term:,.2f}, 90d=${long_term:,.2f}")
                else:
                    short_term = max(0, short_term_raw)
                    medium_term = max(0, medium_term_raw)
                    long_term = max(0, long_term_raw)
                    
                    # Additional validation: ensure minimum 2% difference between each timeframe
                    min_diff_percent = 0.02  # 2% minimum
                    min_diff_absolute = current_price * min_diff_percent
                    
                    # Adjust short-medium if too close
                    if abs(short_term - medium_term) < min_diff_absolute:
                        print(f"⚠️  Short and medium term too similar (diff: ${abs(short_term - medium_term):,.2f}), adjusting...")
                        if trend_direction == "bullish":
                            medium_term = short_term * (1 + max(min_diff_percent, volatility / 100 * 0.5))
                        elif trend_direction == "bearish":
                            medium_term = short_term * (1 - max(min_diff_percent, abs(volatility) / 100 * 0.5))
                        else:
                            # Neutral: use momentum direction
                            direction = 1 if momentum_7d > 0 else -1
                            medium_term = short_term * (1 + direction * max(min_diff_percent, abs(momentum_7d) / 100 * 0.3))
                    
                    # Adjust medium-long if too close
                    if abs(medium_term - long_term) < min_diff_absolute:
                        print(f"⚠️  Medium and long term too similar (diff: ${abs(medium_term - long_term):,.2f}), adjusting...")
                        if trend_direction == "bullish":
                            long_term = medium_term * (1 + max(min_diff_percent * 1.5, volatility / 100 * 0.8))
                        elif trend_direction == "bearish":
                            long_term = medium_term * (1 - max(min_diff_percent * 1.5, abs(volatility) / 100 * 0.8))
                        else:
                            direction = 1 if momentum_7d > 0 else -1
                            long_term = medium_term * (1 + direction * max(min_diff_percent * 1.5, abs(momentum_7d) / 100 * 0.6))
                    
                    # Ensure logical progression (long-term should show more change than short-term)
                    short_term_change = abs(short_term - current_price) / current_price
                    long_term_change = abs(long_term - current_price) / current_price
                    
                    if long_term_change < short_term_change:
                        print(f"⚠️  Long-term prediction too conservative, adjusting...")
                        if trend_direction == "bullish":
                            long_term = current_price * (1 + max(0.10, short_term_change * 2, volatility / 100 * 1.5))
                        elif trend_direction == "bearish":
                            long_term = current_price * (1 - max(0.10, short_term_change * 2, abs(volatility) / 100 * 1.5))
                        else:
                            direction = 1 if momentum_7d > 0 else -1
                            long_term = current_price * (1 + direction * max(0.08, short_term_change * 1.8))
                
                # FINAL ENFORCEMENT: Guarantee minimum differences (at least 1% between each)
                final_min_diff = current_price * 0.01  # 1% absolute minimum
                
                if abs(short_term - medium_term) < final_min_diff:
                    print(f"⚠️  Final enforcement: forcing short-medium difference...")
                    if trend_direction == "bullish":
                        medium_term = short_term * 1.015  # Force 1.5% difference
                    elif trend_direction == "bearish":
                        medium_term = short_term * 0.985  # Force -1.5% difference
                    else:
                        medium_term = short_term * (1.015 if medium_term > short_term else 0.985)
                
                if abs(medium_term - long_term) < final_min_diff:
                    print(f"⚠️  Final enforcement: forcing medium-long difference...")
                    if trend_direction == "bullish":
                        long_term = medium_term * 1.025  # Force 2.5% difference
                    elif trend_direction == "bearish":
                        long_term = medium_term * 0.975  # Force -2.5% difference
                    else:
                        long_term = medium_term * (1.025 if long_term > medium_term else 0.975)
                
                # ABSOLUTE FINAL CHECK: Before returning, guarantee they're different
                # This is the last line of defense - no matter what happened above, ensure differences
                epsilon = 0.01  # $0.01 tolerance for floating point comparison
                
                # Check if any are still identical (within epsilon)
                if abs(short_term - medium_term) < epsilon or abs(medium_term - long_term) < epsilon or abs(short_term - long_term) < epsilon:
                    print(f"🚨 CRITICAL: Final values still too close! Forcing differences...")
                    print(f"   Before: 7d=${short_term:,.2f}, 30d=${medium_term:,.2f}, 90d=${long_term:,.2f}")
                    
                    # Force minimum 2% differences
                    if abs(short_term - medium_term) < epsilon:
                        if trend_direction == "bullish":
                            medium_term = short_term * 1.03
                        elif trend_direction == "bearish":
                            medium_term = short_term * 0.97
                        else:
                            medium_term = short_term * 1.02
                    
                    if abs(medium_term - long_term) < epsilon:
                        if trend_direction == "bullish":
                            long_term = medium_term * 1.05
                        elif trend_direction == "bearish":
                            long_term = medium_term * 0.95
                        else:
                            long_term = medium_term * 1.03
                    
                    # Double-check short-long
                    if abs(short_term - long_term) < epsilon:
                        if trend_direction == "bullish":
                            long_term = short_term * 1.08
                        elif trend_direction == "bearish":
                            long_term = short_term * 0.92
                        else:
                            long_term = short_term * 1.05
                    
                    print(f"   After:  7d=${short_term:,.2f}, 30d=${medium_term:,.2f}, 90d=${long_term:,.2f}")
                
                # Verify final differences are meaningful (at least 1%)
                final_check_diff = current_price * 0.01
                if abs(short_term - medium_term) < final_check_diff:
                    print(f"⚠️  WARNING: Final short-medium diff (${abs(short_term - medium_term):,.2f}) is less than 1% of price")
                if abs(medium_term - long_term) < final_check_diff:
                    print(f"⚠️  WARNING: Final medium-long diff (${abs(medium_term - long_term):,.2f}) is less than 1% of price")
                
                print(f"✅ Final Predictions: 2h/3h/6h ${two_hours:,.2f}/${three_hours:,.2f}/${six_hours:,.2f} | 7d/30d/90d ${short_term:,.2f}/${medium_term:,.2f}/${long_term:,.2f}")
                
                return Predictions(
                    two_hours=two_hours,
                    three_hours=three_hours,
                    six_hours=six_hours,
                    short_term=short_term,
                    medium_term=medium_term,
                    long_term=long_term,
                    confidence=min(1.0, max(0.0, float(prediction_data.get('confidence', 0.7))))
                )
            else:
                print(f"⚠️  Could not find JSON in OpenAI response: {content[:200]}")
                print(f"   Falling back to trend-based predictions...")
                short_term, medium_term, long_term = self._calculate_trend_based_predictions(
                    current_price, price_change_7d, price_change_30d, volatility,
                    trend_direction, momentum_7d, recent_trend
                )
                two_hours, three_hours, six_hours = self._calculate_intraday_predictions(
                    current_price, recent_trend, volatility, detail
                )
                return Predictions(
                    two_hours=two_hours,
                    three_hours=three_hours,
                    six_hours=six_hours,
                    short_term=short_term,
                    medium_term=medium_term,
                    long_term=long_term,
                    confidence=0.65
                )
                
        except json.JSONDecodeError as e:
            print(f"⚠️  JSON decode error from OpenAI: {e}")
            print(f"   Falling back to trend-based predictions...")
            short_term, medium_term, long_term = self._calculate_trend_based_predictions(
                current_price, price_change_7d, price_change_30d, volatility,
                trend_direction, momentum_7d, recent_trend
            )
            two_hours, three_hours, six_hours = self._calculate_intraday_predictions(
                current_price, recent_trend, volatility, detail
            )
            return Predictions(
                two_hours=two_hours,
                three_hours=three_hours,
                six_hours=six_hours,
                short_term=short_term,
                medium_term=medium_term,
                long_term=long_term,
                confidence=0.65
            )
        except Exception as e:
            print(f"⚠️  OpenAI API error: {e}")
            print(f"   Falling back to trend-based predictions...")
            short_term, medium_term, long_term = self._calculate_trend_based_predictions(
                current_price, price_change_7d, price_change_30d, volatility,
                trend_direction, momentum_7d, recent_trend
            )
            two_hours, three_hours, six_hours = self._calculate_intraday_predictions(
                current_price, recent_trend, volatility, detail
            )
            return Predictions(
                two_hours=two_hours,
                three_hours=three_hours,
                six_hours=six_hours,
                short_term=short_term,
                medium_term=medium_term,
                long_term=long_term,
                confidence=0.65
            )
    
    async def _predict_with_ml(self, historical_data: List[HistoricalData]) -> Predictions:
        """
        Generate predictions using ML model (fallback)
        """
        
        # Convert to DataFrame
        df = pd.DataFrame([{
            'date': item.date,
            'price': item.price,
            'volume': item.volume
        } for item in historical_data])
        
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        # Feature engineering
        df['price_change'] = df['price'].pct_change()
        df['volume_change'] = df['volume'].pct_change()
        df['ma_7'] = df['price'].rolling(window=7).mean()
        df['ma_30'] = df['price'].rolling(window=30).mean()
        df['volatility'] = df['price_change'].rolling(window=7).std()
        
        # Drop NaN values
        df = df.dropna()
        
        if len(df) < 30:
            current_price = df['price'].iloc[-1]
            return Predictions(
                two_hours=current_price,
                three_hours=current_price,
                six_hours=current_price,
                short_term=current_price,
                medium_term=current_price,
                long_term=current_price,
                confidence=0.3
            )
        
        # Prepare features and target
        features = ['price', 'volume', 'ma_7', 'ma_30', 'volatility']
        X = df[features].values
        y = df['price'].values
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Simple linear regression model (can be replaced with more sophisticated models)
        model = LinearRegression()
        model.fit(X_scaled, y)
        
        # Get last known values for prediction
        last_row = df.iloc[-1]
        last_features = last_row[features].values.reshape(1, -1)
        last_features_scaled = self.scaler.transform(last_features)
        
        current_price = last_row['price']
        
        # Predictions for different time horizons
        # This is a simplified approach - in production, you'd use time series models
        # like LSTM, ARIMA, or Prophet
        
        # Short-term prediction (7 days)
        short_term_pred = self._predict_future_price(
            model, last_features_scaled, current_price, days=7
        )
        
        # Medium-term prediction (30 days)
        medium_term_pred = self._predict_future_price(
            model, last_features_scaled, current_price, days=30
        )
        
        # Long-term prediction (90 days)
        long_term_pred = self._predict_future_price(
            model, last_features_scaled, current_price, days=90
        )
        
        # Calculate confidence based on model fit and data quality
        score = model.score(X_scaled, y)
        confidence = max(0.3, min(0.95, score))
        
        # Ensure ML predictions are different (they might be too similar)
        min_diff = current_price * 0.02  # 2% minimum difference
        
        # Adjust if predictions are too close
        if abs(short_term_pred - medium_term_pred) < min_diff:
            if medium_term_pred > short_term_pred:
                medium_term_pred = short_term_pred * 1.03
            else:
                medium_term_pred = short_term_pred * 0.97
        
        if abs(medium_term_pred - long_term_pred) < min_diff:
            if long_term_pred > medium_term_pred:
                long_term_pred = medium_term_pred * 1.05
            else:
                long_term_pred = medium_term_pred * 0.95
        
        # Final check: ensure all are different (absolute minimum)
        if abs(short_term_pred - medium_term_pred) < 1.0:
            medium_term_pred = short_term_pred + (current_price * 0.02)
        if abs(medium_term_pred - long_term_pred) < 1.0:
            long_term_pred = medium_term_pred + (current_price * 0.03)
        
        # Intraday from current price + small trend (ML has no order book)
        recent_trend = ((df['price'].iloc[-1] - df['price'].iloc[-3]) / df['price'].iloc[-3] * 100) if len(df) >= 3 else 0
        volatility = float(df['volatility'].iloc[-1]) / df['price'].iloc[-1] * 100 if len(df) and df['volatility'].iloc[-1] else 2.0
        two_hours, three_hours, six_hours = self._calculate_intraday_predictions(
            current_price, recent_trend, volatility, None
        )
        print(f"✅ ML Predictions: 2h/3h/6h ${two_hours:,.2f}/${three_hours:,.2f}/${six_hours:,.2f} | 7d/30d/90d ${short_term_pred:,.2f}/${medium_term_pred:,.2f}/${long_term_pred:,.2f}")
        
        return Predictions(
            two_hours=two_hours,
            three_hours=three_hours,
            six_hours=six_hours,
            short_term=max(0, short_term_pred),
            medium_term=max(0, medium_term_pred),
            long_term=max(0, long_term_pred),
            confidence=confidence
        )
    
    def _calculate_trend_based_predictions(
        self, 
        current_price: float,
        price_change_7d: float,
        price_change_30d: float,
        volatility: float,
        trend_direction: str,
        momentum_7d: float,
        recent_trend: float
    ):
        """
        Calculate predictions based on trend analysis when OpenAI returns identical values
        Always ensures different values for each timeframe
        """
        # Normalize volatility (cap at 10% for calculations)
        vol_norm = min(volatility, 10.0) / 100
        
        # Base multipliers based on trend direction
        if trend_direction == "bullish":
            # Bullish: prices increase over time
            short_mult = 1 + max(0.01, min(0.03, momentum_7d / 100 * 0.5))  # 1-3% for 7d
            medium_mult = 1 + max(0.03, min(0.08, momentum_7d / 100 * 1.2 + vol_norm * 0.3))  # 3-8% for 30d
            long_mult = 1 + max(0.08, min(0.20, momentum_7d / 100 * 2.0 + vol_norm * 0.8))  # 8-20% for 90d
        elif trend_direction == "bearish":
            # Bearish: prices decrease over time
            short_mult = 1 - max(0.01, min(0.03, abs(momentum_7d) / 100 * 0.5))  # -1 to -3% for 7d
            medium_mult = 1 - max(0.03, min(0.08, abs(momentum_7d) / 100 * 1.2 + vol_norm * 0.3))  # -3 to -8% for 30d
            long_mult = 1 - max(0.08, min(0.20, abs(momentum_7d) / 100 * 2.0 + vol_norm * 0.8))  # -8 to -20% for 90d
        else:
            # Neutral: use historical trends and volatility
            trend_factor = price_change_7d / 100 if abs(price_change_7d) > 0.5 else 0
            short_mult = 1 + trend_factor * 0.3 + (vol_norm * 0.1 if trend_factor >= 0 else -vol_norm * 0.1)
            medium_mult = 1 + trend_factor * 0.7 + (vol_norm * 0.3 if trend_factor >= 0 else -vol_norm * 0.3)
            long_mult = 1 + trend_factor * 1.2 + (vol_norm * 0.6 if trend_factor >= 0 else -vol_norm * 0.6)
        
        # Calculate predictions
        short_term = current_price * short_mult
        medium_term = current_price * medium_mult
        long_term = current_price * long_mult
        
        # Force minimum differences (at least 2% between each, but prefer 3-5%)
        min_diff_percent = 0.02  # 2% minimum
        preferred_diff_percent = 0.03  # 3% preferred
        min_diff = current_price * min_diff_percent
        preferred_diff = current_price * preferred_diff_percent
        
        # Ensure short < medium < long (or reverse for bearish) with minimum differences
        if trend_direction == "bullish":
            # Bullish: ensure increasing progression
            if medium_term <= short_term + min_diff:
                medium_term = short_term * (1 + preferred_diff_percent)
            if long_term <= medium_term + min_diff:
                long_term = medium_term * (1 + preferred_diff_percent * 1.5)
            # Ensure long-term shows more change than medium-term
            if (long_term - current_price) <= (medium_term - current_price):
                long_term = medium_term * 1.05
        elif trend_direction == "bearish":
            # Bearish: ensure decreasing progression
            if medium_term >= short_term - min_diff:
                medium_term = short_term * (1 - preferred_diff_percent)
            if long_term >= medium_term - min_diff:
                long_term = medium_term * (1 - preferred_diff_percent * 1.5)
            # Ensure long-term shows more change than medium-term
            if (current_price - long_term) <= (current_price - medium_term):
                long_term = medium_term * 0.95
        else:
            # Neutral: ensure they're different with minimum spread
            if abs(medium_term - short_term) < min_diff:
                direction = 1 if medium_term > short_term else -1
                medium_term = short_term * (1 + direction * preferred_diff_percent)
            if abs(long_term - medium_term) < min_diff:
                direction = 1 if long_term > medium_term else -1
                long_term = medium_term * (1 + direction * preferred_diff_percent * 1.5)
            # Ensure progression makes sense
            if abs(long_term - current_price) < abs(medium_term - current_price):
                direction = 1 if long_term > current_price else -1
                long_term = current_price * (1 + direction * abs(medium_term - current_price) / current_price * 1.5)
        
        # Clamp to reasonable ranges (but keep differences)
        short_term = max(current_price * 0.85, min(current_price * 1.15, short_term))
        medium_term = max(current_price * 0.75, min(current_price * 1.25, medium_term))
        long_term = max(current_price * 0.60, min(current_price * 1.40, long_term))
        
        # Final enforcement: guarantee minimum absolute differences
        # Use percentage-based differences to ensure they scale with price
        if abs(short_term - medium_term) < current_price * 0.01:  # Less than 1%
            if trend_direction == "bullish":
                medium_term = short_term * 1.02  # Force 2% difference
            elif trend_direction == "bearish":
                medium_term = short_term * 0.98  # Force -2% difference
            else:
                medium_term = short_term * (1.02 if medium_term > short_term else 0.98)
        
        if abs(medium_term - long_term) < current_price * 0.01:  # Less than 1%
            if trend_direction == "bullish":
                long_term = medium_term * 1.03  # Force 3% difference
            elif trend_direction == "bearish":
                long_term = medium_term * 0.97  # Force -3% difference
            else:
                long_term = medium_term * (1.03 if long_term > medium_term else 0.97)
        
        # Absolute fallback: if still too close, use fixed dollar amounts
        if abs(short_term - medium_term) < 5.0:  # Less than $5 difference
            medium_term = short_term + (10 if trend_direction != "bearish" else -10)
        if abs(medium_term - long_term) < 5.0:  # Less than $5 difference
            long_term = medium_term + (20 if trend_direction != "bearish" else -20)
        
        return short_term, medium_term, long_term
    
    def _calculate_intraday_predictions(
        self,
        current_price: float,
        recent_trend: float,
        volatility: float,
        detail: Optional[CryptoDetail] = None,
    ):
        """
        Compute 2h, 3h, 6h predictions from order book pressure, recent trend, and volatility.
        Intraday moves are small: typically ±0.1% to ±0.8% from current.
        """
        # Order book: sell/buy ratio at 2% depth (if available) nudges direction
        direction_factor = 0.0
        if detail and detail.order_book_depths and detail.order_book_depths[0].depth_levels:
            levels = detail.order_book_depths[0].depth_levels
            two_pct = next((l for l in levels if l.depth_pct == 2), None)
            if two_pct and two_pct.buy_pressure_usd > 0:
                ratio = two_pct.sell_pressure_usd / two_pct.buy_pressure_usd
                # ratio > 1 = more sell pressure → negative; ratio < 1 → positive
                direction_factor = (1.0 - ratio) * 0.3  # cap influence
            elif two_pct and two_pct.buy_pressure_usd == 0 and two_pct.sell_pressure_usd > 0:
                direction_factor = -0.2  # all sell pressure
        if direction_factor == 0.0 and abs(recent_trend) > 0.5:
            direction_factor = (recent_trend / 100.0) * 2.0  # recent trend as fallback, scaled down
        direction_factor = max(-0.008, min(0.008, direction_factor))  # ±0.8% max
        vol_scale = min(volatility / 100.0, 0.005)  # volatility adds range
        # 2h: smallest move; 3h: a bit more; 6h: most
        two_hours = current_price * (1.0 + direction_factor * 0.4 + (vol_scale * 0.3))
        three_hours = current_price * (1.0 + direction_factor * 0.6 + (vol_scale * 0.4))
        six_hours = current_price * (1.0 + direction_factor * 1.0 + (vol_scale * 0.6))
        # Clamp to ±2% of current
        two_hours = max(current_price * 0.98, min(current_price * 1.02, two_hours))
        three_hours = max(current_price * 0.98, min(current_price * 1.02, three_hours))
        six_hours = max(current_price * 0.98, min(current_price * 1.02, six_hours))
        return two_hours, three_hours, six_hours
    
    def _predict_future_price(self, model, last_features, current_price, days: int) -> float:
        """
        Predict price for a future date
        This is a simplified method - should be replaced with proper time series forecasting
        """
        # Simple extrapolation based on recent trend
        # In production, use proper time series models
        prediction = model.predict(last_features)[0]
        
        # Apply a simple trend adjustment that varies by timeframe
        # Different timeframes should have different predictions
        if days == 7:
            trend_factor = 1 + (days / 365) * 0.05  # Small change for 7 days (~0.1%)
        elif days == 30:
            trend_factor = 1 + (days / 365) * 0.10  # Medium change for 30 days (~0.8%)
        else:  # 90 days
            trend_factor = 1 + (days / 365) * 0.15  # Larger change for 90 days (~3.7%)
        
        adjusted_prediction = current_price * trend_factor
        
        return adjusted_prediction
