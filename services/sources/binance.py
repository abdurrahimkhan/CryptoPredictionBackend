import httpx
from typing import List, Optional
from datetime import datetime, timedelta

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))

from services.sources.base_source import BaseSource
from models.crypto import Crypto, CryptoDetail, HistoricalData, OrderBookDepth, DepthLevel


class BinanceSource(BaseSource):
    """
    Binance API data source
    """
    
    BASE_URL = "https://api.binance.com/api/v3"
    
    async def fetch_cryptos(self) -> List[Crypto]:
        """
        Fetch top cryptocurrencies from Binance
        """
        try:
            async with httpx.AsyncClient() as client:
                # Get 24hr ticker statistics
                response = await client.get(f"{self.BASE_URL}/ticker/24hr", timeout=10.0)
                response.raise_for_status()
                tickers = response.json()
                
                if not isinstance(tickers, list):
                    print(f"⚠️  Binance returned unexpected data format: {type(tickers)}")
                    return []
                
                # Filter and convert to Crypto objects
                cryptos = []
                # Sort by volume to get top cryptos
                sorted_tickers = sorted(
                    [t for t in tickers if t.get('symbol', '').endswith('USDT')],
                    key=lambda x: float(x.get('quoteVolume', 0)),
                    reverse=True
                )[:50]  # Top 50 by volume
                
                for ticker in sorted_tickers:
                    try:
                        symbol = ticker['symbol']
                        if symbol.endswith('USDT'):
                            base_symbol = symbol.replace('USDT', '')
                            price = float(ticker.get('lastPrice', 0))
                            if price > 0:  # Only include valid prices
                                cryptos.append(Crypto(
                                    id=f"binance_{base_symbol.lower()}",
                                    name=base_symbol,
                                    symbol=base_symbol,
                                    current_price=price,
                                    market_cap=None,  # Binance doesn't provide market cap in ticker
                                    total_volume=float(ticker.get('quoteVolume', 0)),
                                    price_change_24h=float(ticker.get('priceChangePercent', 0)),
                                    price_change_percentage_24h=float(ticker.get('priceChangePercent', 0))
                                ))
                    except Exception as e:
                        print(f"Error parsing Binance ticker: {e}")
                        continue
                
                return cryptos
        except httpx.HTTPStatusError as e:
            print(f"❌ Binance HTTP error: {e.response.status_code} - {e.response.text[:200]}")
            return []
        except httpx.TimeoutException:
            print("⏱️  Binance request timed out")
            return []
        except Exception as e:
            print(f"❌ Error fetching from Binance: {type(e).__name__}: {e}")
            return []
    
    async def fetch_crypto_detail(self, crypto_id: str) -> Optional[CryptoDetail]:
        """
        Fetch detailed information about a specific cryptocurrency
        """
        # Extract symbol from crypto_id (assuming format: binance_btc)
        symbol = crypto_id.replace('binance_', '').upper() + 'USDT'
        
        try:
            async with httpx.AsyncClient() as client:
                # Get ticker
                response = await client.get(f"{self.BASE_URL}/ticker/24hr", params={"symbol": symbol})
                response.raise_for_status()
                ticker = response.json()
                
                return CryptoDetail(
                    id=crypto_id,
                    name=symbol.replace('USDT', ''),
                    symbol=symbol.replace('USDT', ''),
                    current_price=float(ticker.get('lastPrice', 0)),
                    market_cap=None,
                    total_volume=float(ticker.get('quoteVolume', 0)),
                    price_change_24h=float(ticker.get('priceChangePercent', 0)),
                    price_change_percentage_24h=float(ticker.get('priceChangePercent', 0))
                )
        except Exception as e:
            print(f"Error fetching crypto detail from Binance: {e}")
            return None
    
    async def fetch_historical_data(self, crypto_id: str, days: int) -> List[HistoricalData]:
        """
        Fetch historical price data from Binance
        """
        symbol = crypto_id.replace('binance_', '').upper() + 'USDT'
        
        try:
            async with httpx.AsyncClient() as client:
                # Calculate interval based on days
                interval = "1d" if days <= 30 else "1w"
                limit = min(days, 1000)
                
                response = await client.get(
                    f"{self.BASE_URL}/klines",
                    params={
                        "symbol": symbol,
                        "interval": interval,
                        "limit": limit
                    }
                )
                response.raise_for_status()
                klines = response.json()
                
                historical_data = []
                for kline in klines:
                    historical_data.append(HistoricalData(
                        date=datetime.fromtimestamp(kline[0] / 1000).isoformat(),
                        price=float(kline[4]),  # Close price
                        volume=float(kline[5])  # Volume
                    ))
                
                return historical_data
        except Exception as e:
            print(f"Error fetching historical data from Binance: {e}")
            return []

    async def fetch_order_book_depth(self, symbol: str, current_price: float) -> Optional[OrderBookDepth]:
        """
        Fetch order book and compute buy/sell pressure at 1%–10% depth.
        - Buy pressure (bids): $ value of orders within p% below current price.
        - Sell pressure (asks): $ value of orders within p% above current price.
        Used for short-term prediction: when sell pressure dominates, price tends to turn down.
        """
        if not symbol.upper().endswith("USDT"):
            symbol = symbol.upper() + "USDT"
        try:
            async with httpx.AsyncClient() as client:
                # Limit 500 for enough depth; weight 25
                response = await client.get(
                    f"{self.BASE_URL}/depth",
                    params={"symbol": symbol, "limit": 500},
                    timeout=10.0
                )
                response.raise_for_status()
                data = response.json()
            bids = [[float(p), float(q)] for p, q in data.get("bids", [])]
            asks = [[float(p), float(q)] for p, q in data.get("asks", [])]
            depth_levels = []
            for pct in range(1, 11):
                low = current_price * (1 - pct / 100.0)
                high = current_price * (1 + pct / 100.0)
                buy_usd = sum(price * qty for price, qty in bids if low <= price <= current_price)
                sell_usd = sum(price * qty for price, qty in asks if current_price <= price <= high)
                depth_levels.append(DepthLevel(
                    depth_pct=pct,
                    buy_pressure_usd=round(buy_usd, 2),
                    sell_pressure_usd=round(sell_usd, 2),
                ))
            return OrderBookDepth(
                exchange="Binance",
                symbol=symbol.replace("USDT", ""),
                current_price=current_price,
                depth_levels=depth_levels,
            )
        except Exception as e:
            print(f"Error fetching order book depth from Binance: {e}")
            return None
