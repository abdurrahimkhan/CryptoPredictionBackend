import httpx
import asyncio
from typing import List, Optional
from datetime import datetime, timedelta
import os
import json

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from models.macro import MacroEconomicContext, InterestRate, EconomicIndicator, FinancialNews


class MacroDataService:
    """
    Service to fetch macroeconomic data, interest rates, and financial news
    that can affect cryptocurrency prices
    """
    
    def __init__(self):
        self.news_api_key = os.getenv('NEWS_API_KEY')
        self.alpha_vantage_key = os.getenv('ALPHA_VANTAGE_API_KEY')
        self.fred_api_key = os.getenv('FRED_API_KEY')
        self.fred_base_url = "https://api.stlouisfed.org/fred"
    
    async def get_macro_context(self) -> MacroEconomicContext:
        """
        Fetch comprehensive macroeconomic context
        """
        # Fetch all data in parallel
        interest_rates_task = self._fetch_interest_rates()
        economic_indicators_task = self._fetch_economic_indicators()
        financial_news_task = self._fetch_financial_news()
        
        interest_rates, indicators, news = await asyncio.gather(
            interest_rates_task,
            economic_indicators_task,
            financial_news_task,
            return_exceptions=True
        )
        
        # Handle exceptions
        if isinstance(interest_rates, Exception):
            print(f"⚠️  Error fetching interest rates: {interest_rates}")
            interest_rates = []
        if isinstance(indicators, Exception):
            print(f"⚠️  Error fetching economic indicators: {indicators}")
            indicators = []
        if isinstance(news, Exception):
            print(f"⚠️  Error fetching financial news: {news}")
            news = []
        
        # Determine market sentiment based on data
        market_sentiment = self._determine_market_sentiment(interest_rates, indicators, news)
        risk_level = self._determine_risk_level(interest_rates, indicators)
        
        return MacroEconomicContext(
            interest_rates=interest_rates if isinstance(interest_rates, list) else [],
            economic_indicators=indicators if isinstance(indicators, list) else [],
            financial_news=news if isinstance(news, list) else [],
            market_sentiment=market_sentiment,
            risk_level=risk_level,
            last_updated=datetime.utcnow().isoformat()
        )
    
    async def _fetch_interest_rates(self) -> List[InterestRate]:
        """
        Fetch current interest rates from major central banks using FRED API
        FRED API Documentation: https://fred.stlouisfed.org/docs/api/fred/
        """
        rates = []
        
        try:
            # US Federal Reserve - Federal Funds Rate (FEDFUNDS)
            if self.fred_api_key:
                try:
                    fed_rate = await self._fetch_fred_series("FEDFUNDS", "Federal Funds Rate")
                    if fed_rate:
                        rates.append(fed_rate)
                        print(f"✅ Fetched Federal Funds Rate from FRED: {fed_rate.rate}%")
                except Exception as e:
                    print(f"⚠️  Error fetching Federal Funds Rate from FRED: {e}")
                    # Fallback to approximate value
                    rates.append(InterestRate(
                        country="US",
                        central_bank="Federal Reserve",
                        rate=5.50,
                        rate_type="Federal Funds Rate",
                        last_updated=datetime.utcnow().isoformat(),
                        change=0.0,
                        trend="stable"
                    ))
            else:
                print("⚠️  FRED_API_KEY not found, using approximate values")
                rates.append(InterestRate(
                    country="US",
                    central_bank="Federal Reserve",
                    rate=5.50,
                    rate_type="Federal Funds Rate",
                    last_updated=datetime.utcnow().isoformat(),
                    change=0.0,
                    trend="stable"
                ))
            
            # European Central Bank - Main Refinancing Rate
            # Note: FRED doesn't have ECB rates, using approximate value
            # In production, you could use ECB's API or other sources
            rates.append(InterestRate(
                country="EU",
                central_bank="European Central Bank",
                rate=4.50,
                rate_type="Main Refinancing Rate",
                last_updated=datetime.utcnow().isoformat(),
                change=0.0,
                trend="stable"
            ))
            
            # Bank of England - Bank Rate
            # Note: FRED doesn't have BoE rates, using approximate value
            rates.append(InterestRate(
                country="UK",
                central_bank="Bank of England",
                rate=5.25,
                rate_type="Bank Rate",
                last_updated=datetime.utcnow().isoformat(),
                change=0.0,
                trend="stable"
            ))
            
            print(f"✅ Fetched {len(rates)} interest rates")
            
        except Exception as e:
            print(f"Error fetching interest rates: {e}")
        
        return rates
    
    async def _fetch_fred_series(self, series_id: str, rate_type: str) -> Optional[InterestRate]:
        """
        Fetch a series from FRED API and return as InterestRate
        FRED API: https://api.stlouisfed.org/fred/series/observations
        """
        if not self.fred_api_key:
            return None
        
        try:
            async with httpx.AsyncClient() as client:
                # Get the latest observation
                response = await client.get(
                    f"{self.fred_base_url}/series/observations",
                    params={
                        "series_id": series_id,
                        "api_key": self.fred_api_key,
                        "file_type": "json",
                        "limit": 2,  # Get last 2 observations to calculate change
                        "sort_order": "desc"  # Most recent first
                    },
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Debug: Log response structure
                    print(f"📊 FRED API Response for {series_id}:")
                    print(f"   Response keys: {list(data.keys())}")
                    
                    observations = data.get('observations', [])
                    
                    if len(observations) >= 1:
                        latest = observations[0]
                        latest_value_str = latest.get('value', '')
                        observation_date = latest.get('date', datetime.utcnow().isoformat())
                        
                        # FRED API returns "." for missing values
                        if not latest_value_str or latest_value_str == '.':
                            print(f"⚠️  No data available for {series_id} on {observation_date}")
                            return None
                        
                        try:
                            current_rate = float(latest_value_str)
                            print(f"   Latest value: {current_rate} (date: {observation_date})")
                        except (ValueError, TypeError) as e:
                            print(f"⚠️  Error parsing value '{latest_value_str}': {e}")
                            return None
                        
                        # Calculate change and trend from previous observation
                        change = 0.0
                        trend = "stable"
                        
                        if len(observations) >= 2:
                            previous = observations[1]
                            previous_value_str = previous.get('value', '')
                            
                            if previous_value_str and previous_value_str != '.':
                                try:
                                    previous_rate = float(previous_value_str)
                                    change = current_rate - previous_rate
                                    
                                    if abs(change) < 0.01:  # Less than 0.01% change
                                        trend = "stable"
                                    elif change > 0:
                                        trend = "increasing"
                                    else:
                                        trend = "decreasing"
                                    
                                    print(f"   Previous value: {previous_rate} (change: {change:.3f}, trend: {trend})")
                                except (ValueError, TypeError) as e:
                                    print(f"⚠️  Error parsing previous value '{previous_value_str}': {e}")
                        
                        return InterestRate(
                            country="US",
                            central_bank="Federal Reserve",
                            rate=current_rate,
                            rate_type=rate_type,
                            last_updated=observation_date,
                            change=change,
                            trend=trend
                        )
                    else:
                        print(f"⚠️  No observations returned for {series_id}")
                        return None
                elif response.status_code == 400:
                    try:
                        error_data = response.json()
                        error_msg = error_data.get('error_message', 'Bad request')
                        print(f"⚠️  FRED API error (400): {error_msg}")
                        print(f"   Full error: {error_data}")
                    except:
                        print(f"⚠️  FRED API error (400): {response.text[:200]}")
                elif response.status_code == 403:
                    print(f"⚠️  FRED API error (403): Forbidden - Check API key")
                elif response.status_code == 429:
                    print(f"⚠️  FRED API error (429): Rate limit exceeded")
                else:
                    print(f"⚠️  FRED API returned status {response.status_code}")
                    print(f"   Response: {response.text[:200]}")
                    
        except httpx.TimeoutException:
            print(f"⏱️  FRED API request timed out for series {series_id}")
        except Exception as e:
            print(f"⚠️  Error fetching FRED series {series_id}: {e}")
        
        return None
    
    async def _fetch_economic_indicators(self) -> List[EconomicIndicator]:
        """
        Fetch key economic indicators from FRED API
        Series IDs:
        - GDP: GDP (nominal) or GDPC1 (real GDP, chained 2017 dollars)
        - CPI: CPIAUCSL (Consumer Price Index for All Urban Consumers)
        - Unemployment: UNRATE (Unemployment Rate)
        """
        indicators = []
        
        try:
            if self.fred_api_key:
                # Fetch GDP Growth (using real GDP - GDPC1)
                gdp_indicator = await self._fetch_fred_indicator(
                    "GDPC1", 
                    "GDP Growth (Real)",
                    "US",
                    "%",
                    calculate_growth=True
                )
                if gdp_indicator:
                    indicators.append(gdp_indicator)
                
                # Fetch CPI (Inflation Rate)
                cpi_indicator = await self._fetch_fred_indicator(
                    "CPIAUCSL",
                    "Inflation Rate (CPI)",
                    "US",
                    "%",
                    calculate_yoy=True
                )
                if cpi_indicator:
                    indicators.append(cpi_indicator)
                
                # Fetch Unemployment Rate
                unemployment_indicator = await self._fetch_fred_indicator(
                    "UNRATE",
                    "Unemployment Rate",
                    "US",
                    "%"
                )
                if unemployment_indicator:
                    indicators.append(unemployment_indicator)
            else:
                print("⚠️  FRED_API_KEY not found, using approximate values")
                # Fallback to approximate values
                indicators.append(EconomicIndicator(
                    name="GDP Growth",
                    country="US",
                    value=2.5,
                    unit="%",
                    period="Q4 2024",
                    trend="stable"
                ))
                indicators.append(EconomicIndicator(
                    name="Inflation Rate (CPI)",
                    country="US",
                    value=3.2,
                    unit="%",
                    period="December 2024",
                    trend="decreasing"
                ))
                indicators.append(EconomicIndicator(
                    name="Unemployment Rate",
                    country="US",
                    value=3.7,
                    unit="%",
                    period="December 2024",
                    trend="stable"
                ))
            
            print(f"✅ Fetched {len(indicators)} economic indicators")
            
        except Exception as e:
            print(f"Error fetching economic indicators: {e}")
        
        return indicators
    
    async def _fetch_fred_indicator(
        self, 
        series_id: str, 
        name: str, 
        country: str,
        unit: str,
        calculate_growth: bool = False,
        calculate_yoy: bool = False
    ) -> Optional[EconomicIndicator]:
        """
        Fetch an economic indicator from FRED API
        """
        if not self.fred_api_key:
            return None
        
        try:
            async with httpx.AsyncClient() as client:
                # Get observations - need more data for growth calculations
                limit = 13 if calculate_yoy else 5 if calculate_growth else 2
                
                response = await client.get(
                    f"{self.fred_base_url}/series/observations",
                    params={
                        "series_id": series_id,
                        "api_key": self.fred_api_key,
                        "file_type": "json",
                        "limit": limit,
                        "sort_order": "desc"
                    },
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Debug: Log response structure
                    print(f"📊 FRED API Response for {series_id} ({name}):")
                    print(f"   Response keys: {list(data.keys())}")
                    
                    observations = data.get('observations', [])
                    
                    if len(observations) >= 1:
                        latest = observations[0]
                        latest_value_str = latest.get('value', '')
                        observation_date = latest.get('date', datetime.utcnow().isoformat())
                        
                        # FRED API returns "." for missing values
                        if not latest_value_str or latest_value_str == '.':
                            print(f"⚠️  No data available for {series_id} on {observation_date}")
                            return None
                        
                        try:
                            current_value = float(latest_value_str)
                            print(f"   Latest value: {current_value} (date: {observation_date})")
                        except (ValueError, TypeError) as e:
                            print(f"⚠️  Error parsing value '{latest_value_str}': {e}")
                            return None
                        
                        # Calculate value based on type
                        value = current_value
                        trend = "stable"
                        period = observation_date
                        
                        if calculate_yoy and len(observations) >= 13:
                            # Calculate year-over-year inflation rate
                            current_str = observations[0].get('value', '')
                            year_ago_str = observations[12].get('value', '')
                            
                            if current_str and current_str != '.' and year_ago_str and year_ago_str != '.':
                                try:
                                    current = float(current_str)
                                    year_ago = float(year_ago_str)
                                    if year_ago > 0:
                                        value = ((current - year_ago) / year_ago) * 100
                                        print(f"   Calculated YoY: {value:.2f}%")
                                        
                                        # Compare with previous year's YoY
                                        if len(observations) >= 14:
                                            prev_current_str = observations[1].get('value', '')
                                            prev_year_ago_str = observations[13].get('value', '')
                                            if prev_current_str and prev_current_str != '.' and prev_year_ago_str and prev_year_ago_str != '.':
                                                try:
                                                    prev_current = float(prev_current_str)
                                                    prev_year_ago = float(prev_year_ago_str)
                                                    if prev_year_ago > 0:
                                                        prev_yoy = ((prev_current - prev_year_ago) / prev_year_ago) * 100
                                                        if value < prev_yoy - 0.1:
                                                            trend = "decreasing"
                                                        elif value > prev_yoy + 0.1:
                                                            trend = "increasing"
                                                except (ValueError, TypeError):
                                                    pass
                                except (ValueError, TypeError) as e:
                                    print(f"⚠️  Error calculating YoY: {e}")
                                    return None
                            else:
                                print(f"⚠️  Missing data for YoY calculation")
                                return None
                                
                        elif calculate_growth and len(observations) >= 2:
                            # Calculate quarter-over-quarter growth (annualized)
                            current_str = observations[0].get('value', '')
                            previous_str = observations[1].get('value', '')
                            
                            if current_str and current_str != '.' and previous_str and previous_str != '.':
                                try:
                                    current = float(current_str)
                                    previous = float(previous_str)
                                    if previous > 0:
                                        qoq_growth = ((current - previous) / previous) * 100
                                        value = qoq_growth * 4  # Annualized
                                        print(f"   Calculated QoQ growth (annualized): {value:.2f}%")
                                        
                                        # Compare with previous quarter
                                        if len(observations) >= 3:
                                            prev_previous_str = observations[2].get('value', '')
                                            if prev_previous_str and prev_previous_str != '.':
                                                try:
                                                    prev_previous = float(prev_previous_str)
                                                    if prev_previous > 0:
                                                        prev_qoq = ((previous - prev_previous) / prev_previous) * 100
                                                        prev_annualized = prev_qoq * 4
                                                        if value < prev_annualized - 0.5:
                                                            trend = "decreasing"
                                                        elif value > prev_annualized + 0.5:
                                                            trend = "increasing"
                                                except (ValueError, TypeError):
                                                    pass
                                except (ValueError, TypeError) as e:
                                    print(f"⚠️  Error calculating growth: {e}")
                                    return None
                            else:
                                print(f"⚠️  Missing data for growth calculation")
                                return None
                        else:
                            # Simple comparison with previous value
                            if len(observations) >= 2:
                                previous_value_str = observations[1].get('value', '')
                                if previous_value_str and previous_value_str != '.':
                                    try:
                                        previous_value = float(previous_value_str)
                                        change = current_value - previous_value
                                        if abs(change) < 0.01:
                                            trend = "stable"
                                        elif change > 0:
                                            trend = "up"
                                        else:
                                            trend = "down"
                                    except (ValueError, TypeError):
                                        pass
                        
                        # Format period
                        if len(observation_date) >= 7:
                            year_month = observation_date[:7]  # YYYY-MM
                            period = f"{year_month}"
                        
                        print(f"   Final indicator: {name} = {value:.2f} {unit} (trend: {trend})")
                        
                        return EconomicIndicator(
                            name=name,
                            country=country,
                            value=round(value, 2),
                            unit=unit,
                            period=period,
                            trend=trend
                        )
                    else:
                        print(f"⚠️  No observations returned for {series_id}")
                        return None
                elif response.status_code == 400:
                    try:
                        error_data = response.json()
                        error_msg = error_data.get('error_message', 'Bad request')
                        print(f"⚠️  FRED API error (400) for {series_id}: {error_msg}")
                        print(f"   Full error: {error_data}")
                    except:
                        print(f"⚠️  FRED API error (400) for {series_id}: {response.text[:200]}")
                elif response.status_code == 403:
                    print(f"⚠️  FRED API error (403) for {series_id}: Forbidden - Check API key")
                elif response.status_code == 429:
                    print(f"⚠️  FRED API error (429) for {series_id}: Rate limit exceeded")
                else:
                    print(f"⚠️  FRED API returned status {response.status_code} for {series_id}")
                    print(f"   Response: {response.text[:200]}")
                    
        except httpx.TimeoutException:
            print(f"⏱️  FRED API request timed out for series {series_id}")
        except Exception as e:
            print(f"⚠️  Error fetching FRED indicator {series_id}: {e}")
        
        return None
    
    async def _fetch_financial_news(self) -> List[FinancialNews]:
        """
        Fetch recent financial news relevant to crypto markets using NewsAPI
        NewsAPI Documentation: https://newsapi.org/docs
        """
        news = []
        
        try:
            # Use NewsAPI if API key is available
            if self.news_api_key:
                news.extend(await self._fetch_from_newsapi())
            else:
                print("⚠️  NEWS_API_KEY not found, using fallback news sources")
                # Option 2: Use free alternatives or RSS feeds
                news.extend(await self._fetch_from_free_sources())
            
            # Limit to most relevant recent news (top 10)
            news = sorted(news, key=lambda x: x.published_at, reverse=True)[:10]
            
            print(f"✅ Fetched {len(news)} financial news items")
            
        except Exception as e:
            print(f"Error fetching financial news: {e}")
            import traceback
            traceback.print_exc()
        
        return news
    
    async def _fetch_from_newsapi(self) -> List[FinancialNews]:
        """
        Fetch news from NewsAPI
        NewsAPI Documentation: https://newsapi.org/docs
        """
        news = []
        
        try:
            async with httpx.AsyncClient() as client:
                # Fetch multiple queries in parallel for comprehensive coverage
                queries = [
                    "cryptocurrency OR bitcoin OR ethereum",
                    "crypto market OR blockchain",
                    "federal reserve OR interest rates",
                    "inflation OR economic policy"
                ]
                
                tasks = []
                for query in queries:
                    tasks.append(
                        client.get(
                            "https://newsapi.org/v2/everything",
                            params={
                                "q": query,
                                "language": "en",
                                "sortBy": "publishedAt",
                                "pageSize": 5,  # 5 articles per query = 20 total
                                "from": (datetime.utcnow() - timedelta(days=7)).strftime("%Y-%m-%d"),  # Last 7 days
                                "apiKey": self.news_api_key
                            },
                            timeout=10.0
                        )
                    )
                
                responses = await asyncio.gather(*tasks, return_exceptions=True)
                
                for i, response in enumerate(responses):
                    if isinstance(response, Exception):
                        print(f"⚠️  NewsAPI query {i+1} failed: {response}")
                        continue
                    
                    if response.status_code == 200:
                        data = response.json()
                        
                        # Debug: Log response structure
                        if i == 0:  # Only log once
                            print(f"📰 NewsAPI Response:")
                            print(f"   Response keys: {list(data.keys())}")
                            print(f"   Total results: {data.get('totalResults', 0)}")
                        
                        articles = data.get('articles', [])
                        
                        for article in articles:
                            # Skip articles without title
                            if not article.get('title') or article.get('title') == '[Removed]':
                                continue
                            
                            # Simple sentiment analysis based on title and description
                            title_lower = (article.get('title') or '').lower()
                            description = article.get('description') or ''
                            description_lower = description.lower() if description else ''
                            combined_text = f"{title_lower} {description_lower}"
                            
                            sentiment = "neutral"
                            positive_words = ['surge', 'rally', 'gain', 'bull', 'up', 'rise', 'soar', 'boost', 'approval', 'adoption', 'growth', 'profit']
                            negative_words = ['crash', 'drop', 'fall', 'bear', 'down', 'loss', 'plunge', 'decline', 'ban', 'regulation', 'warning', 'risk']
                            
                            if any(word in combined_text for word in positive_words):
                                sentiment = "positive"
                            elif any(word in combined_text for word in negative_words):
                                sentiment = "negative"
                            
                            # Determine relevance
                            relevance = "medium"
                            crypto_keywords = ['crypto', 'bitcoin', 'ethereum', 'blockchain', 'btc', 'eth', 'digital currency']
                            if any(keyword in combined_text for keyword in crypto_keywords):
                                relevance = "high"
                            
                            # Format published date
                            published_at = article.get('publishedAt', '')
                            if published_at:
                                # Convert to ISO format if needed
                                try:
                                    # NewsAPI returns ISO format, but ensure it's valid
                                    datetime.fromisoformat(published_at.replace('Z', '+00:00'))
                                except:
                                    published_at = datetime.utcnow().isoformat()
                            else:
                                published_at = datetime.utcnow().isoformat()
                            
                            news.append(FinancialNews(
                                title=article.get('title', 'No title'),
                                source=article.get('source', {}).get('name', 'Unknown'),
                                published_at=published_at,
                                relevance=relevance,
                                sentiment=sentiment,
                                summary=article.get('description', '')[:200] if article.get('description') else None
                            ))
                        
                        if i == 0 and articles:
                            print(f"   First article: {articles[0].get('title', 'N/A')[:50]}...")
                            
                    elif response.status_code == 401:
                        print(f"⚠️  NewsAPI error (401): Unauthorized - Check API key")
                        break  # Don't retry other queries if auth fails
                    elif response.status_code == 429:
                        print(f"⚠️  NewsAPI error (429): Rate limit exceeded")
                        break
                    else:
                        try:
                            error_data = response.json()
                            error_msg = error_data.get('message', f'Status {response.status_code}')
                            print(f"⚠️  NewsAPI error ({response.status_code}): {error_msg}")
                        except:
                            print(f"⚠️  NewsAPI error ({response.status_code}): {response.text[:200]}")
                            
        except httpx.TimeoutException:
            print("⏱️  NewsAPI request timed out")
        except Exception as e:
            print(f"⚠️  Error fetching from NewsAPI: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
        
        # Remove duplicates based on title
        seen_titles = set()
        unique_news = []
        for item in news:
            title_lower = item.title.lower()
            if title_lower not in seen_titles:
                seen_titles.add(title_lower)
                unique_news.append(item)
        
        print(f"📰 Fetched {len(unique_news)} unique news articles from NewsAPI")
        
        return unique_news
    
    async def _fetch_from_free_sources(self) -> List[FinancialNews]:
        """
        Fetch news from free sources (RSS feeds, public APIs)
        """
        news = []
        
        try:
            # Use a free crypto news aggregator or RSS feed
            # For now, we'll create sample news items based on common patterns
            # In production, you'd parse RSS feeds from:
            # - CoinDesk RSS
            # - CoinTelegraph RSS
            # - CryptoSlate RSS
            # - Financial news sites
            
            # This is a placeholder - in production, implement RSS parsing
            news.append(FinancialNews(
                title="Cryptocurrency Market Analysis: Current Trends",
                source="Market Analysis",
                published_at=datetime.utcnow().isoformat(),
                relevance="high",
                sentiment="neutral",
                summary="Market analysis of current cryptocurrency trends and movements"
            ))
            
        except Exception as e:
            print(f"Error fetching from free sources: {e}")
        
        return news
    
    def _determine_market_sentiment(self, rates: List[InterestRate], 
                                   indicators: List[EconomicIndicator],
                                   news: List[FinancialNews]) -> str:
        """
        Determine overall market sentiment based on macroeconomic data
        """
        sentiment_score = 0
        
        # Interest rates: Lower rates = bullish for crypto
        for rate in rates:
            if rate.trend == "decreasing":
                sentiment_score += 1
            elif rate.trend == "increasing":
                sentiment_score -= 1
        
        # Economic indicators
        for indicator in indicators:
            if indicator.name == "Inflation Rate (CPI)":
                if indicator.trend == "decreasing":
                    sentiment_score += 1
                elif indicator.trend == "increasing":
                    sentiment_score -= 1
        
        # News sentiment
        for item in news:
            if item.sentiment == "positive":
                sentiment_score += 0.5
            elif item.sentiment == "negative":
                sentiment_score -= 0.5
        
        # Determine overall sentiment
        if sentiment_score > 2:
            return "bullish"
        elif sentiment_score < -2:
            return "bearish"
        else:
            return "neutral"
    
    def _determine_risk_level(self, rates: List[InterestRate],
                             indicators: List[EconomicIndicator]) -> str:
        """
        Determine risk level based on economic conditions
        """
        risk_factors = 0
        
        # High interest rates = higher risk
        for rate in rates:
            if rate.rate and rate.rate > 5.0:
                risk_factors += 1
        
        # High inflation = higher risk
        for indicator in indicators:
            if indicator.name == "Inflation Rate (CPI)":
                if indicator.value and indicator.value > 4.0:
                    risk_factors += 1
        
        if risk_factors >= 2:
            return "high"
        elif risk_factors == 1:
            return "medium"
        else:
            return "low"
