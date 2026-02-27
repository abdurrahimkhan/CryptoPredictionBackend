import httpx
from typing import List, Optional
from datetime import datetime

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))

from services.sources.base_source import BaseSource
from models.crypto import Crypto, CryptoDetail, HistoricalData


class CoinGeckoSource(BaseSource):
    """
    CoinGecko API data source
    """
    
    BASE_URL = "https://api.coingecko.com/api/v3"
    
    async def fetch_cryptos(self) -> List[Crypto]:
        """
        Fetch top cryptocurrencies from CoinGecko
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.BASE_URL}/coins/markets",
                    params={
                        "vs_currency": "usd",
                        "order": "market_cap_desc",
                        "per_page": 50,
                        "page": 1,
                        "sparkline": False
                    },
                    timeout=10.0
                )
                
                # Check for rate limiting
                if response.status_code == 429:
                    print("⚠️  CoinGecko rate limit hit (429). Using Binance data only.")
                    return []
                
                response.raise_for_status()
                data = response.json()
                
                if not isinstance(data, list):
                    print(f"⚠️  CoinGecko returned unexpected data format: {type(data)}")
                    return []
                
                cryptos = []
                for item in data:
                    try:
                        cryptos.append(Crypto(
                            id=f"coingecko_{item['id']}",
                            name=item['name'],
                            symbol=item['symbol'].upper(),
                            current_price=item.get('current_price'),
                            market_cap=item.get('market_cap'),
                            total_volume=item.get('total_volume'),
                            price_change_24h=item.get('price_change_24h'),
                            price_change_percentage_24h=item.get('price_change_percentage_24h')
                        ))
                    except Exception as e:
                        print(f"Error parsing CoinGecko item: {e}")
                        continue
                
                return cryptos
        except httpx.HTTPStatusError as e:
            print(f"❌ CoinGecko HTTP error: {e.response.status_code} - {e.response.text[:200]}")
            return []
        except httpx.TimeoutException:
            print("⏱️  CoinGecko request timed out")
            return []
        except Exception as e:
            print(f"❌ Error fetching from CoinGecko: {type(e).__name__}: {e}")
            return []
    
    async def fetch_crypto_detail(self, crypto_id: str) -> Optional[CryptoDetail]:
        """
        Fetch detailed information about a specific cryptocurrency
        """
        # Extract id from crypto_id (assuming format: coingecko_bitcoin)
        gecko_id = crypto_id.replace('coingecko_', '')
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.BASE_URL}/coins/{gecko_id}",
                    params={
                        "localization": False,
                        "tickers": False,
                        "market_data": True,
                        "community_data": False,
                        "developer_data": False,
                        "sparkline": False
                    },
                    timeout=10.0
                )
                response.raise_for_status()
                data = response.json()
                
                market_data = data.get('market_data', {})
                
                return CryptoDetail(
                    id=crypto_id,
                    name=data['name'],
                    symbol=data['symbol'].upper(),
                    current_price=market_data.get('current_price', {}).get('usd'),
                    market_cap=market_data.get('market_cap', {}).get('usd'),
                    total_volume=market_data.get('total_volume', {}).get('usd'),
                    price_change_24h=market_data.get('price_change_24h'),
                    price_change_percentage_24h=market_data.get('price_change_percentage_24h')
                )
        except Exception as e:
            print(f"Error fetching crypto detail from CoinGecko: {e}")
            return None
    
    async def fetch_historical_data(self, crypto_id: str, days: int) -> List[HistoricalData]:
        """
        Fetch historical price data from CoinGecko
        """
        gecko_id = crypto_id.replace('coingecko_', '')
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.BASE_URL}/coins/{gecko_id}/market_chart",
                    params={
                        "vs_currency": "usd",
                        "days": days,
                        "interval": "daily" if days <= 90 else "daily"
                    },
                    timeout=10.0
                )
                response.raise_for_status()
                data = response.json()
                
                historical_data = []
                prices = data.get('prices', [])
                volumes = data.get('total_volumes', [])
                
                for i, price_point in enumerate(prices):
                    historical_data.append(HistoricalData(
                        date=datetime.fromtimestamp(price_point[0] / 1000).isoformat(),
                        price=price_point[1],
                        volume=volumes[i][1] if i < len(volumes) else 0
                    ))
                
                return historical_data
        except Exception as e:
            print(f"Error fetching historical data from CoinGecko: {e}")
            return []
