import httpx
import asyncio
from typing import List, Optional
from datetime import datetime, timedelta
import os

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from models.crypto import Crypto, CryptoDetail, HistoricalData
from services.sources.binance import BinanceSource
from services.sources.coingecko import CoinGeckoSource
# Add more sources as needed
# from services.sources.coinbase import CoinbaseSource
# from services.sources.kraken import KrakenSource


class DataFetcher:
    """
    Aggregates data from multiple cryptocurrency data sources
    """
    
    def __init__(self):
        self.sources = [
            BinanceSource(),
            CoinGeckoSource(),
            # Add more sources here
        ]
    
    async def fetch_all_cryptos(self) -> List[Crypto]:
        """
        Fetch cryptocurrency list from all sources and aggregate
        Uses symbol as the primary key to unify data from different sources
        
        Note: CoinGecko free tier has rate limits (30-50 calls/minute).
        If you see only a few cryptos, you may have hit the rate limit.
        """
        tasks = [source.fetch_cryptos() for source in self.sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Aggregate results from all sources using symbol as key
        # This allows us to merge BTC from Binance with Bitcoin from CoinGecko
        crypto_map = {}
        
        for i, result in enumerate(results):
            source_name = self.sources[i].__class__.__name__
            if isinstance(result, Exception):
                error_msg = str(result)
                print(f"Error fetching from {source_name}: {error_msg}")
                # Check if it's a rate limit error
                if '429' in error_msg or 'rate limit' in error_msg.lower():
                    print(f"⚠️  Rate limit hit for {source_name}. Consider adding delays or using API keys.")
                continue
            
            if not result:
                print(f"No data returned from {source_name}")
                continue
            
            print(f"✅ Fetched {len(result)} cryptos from {source_name}")
            
            for crypto in result:
                # Skip invalid cryptos
                if not crypto.symbol or not crypto.current_price or crypto.current_price <= 0:
                    continue
                
                # Use uppercase symbol as the key for unification
                symbol_key = crypto.symbol.upper()
                
                if symbol_key not in crypto_map:
                    # Create a unified ID based on symbol
                    unified_id = f"crypto_{crypto.symbol.lower()}"
                    crypto.id = unified_id
                    crypto_map[symbol_key] = crypto
                else:
                    # Merge data from multiple sources, prefer CoinGecko data
                    existing = crypto_map[symbol_key]
                    
                    # Prefer CoinGecko data (has market cap, better naming)
                    if 'coingecko' in crypto.id.lower() or (existing.market_cap is None and crypto.market_cap):
                        if crypto.market_cap:
                            existing.market_cap = crypto.market_cap
                        if crypto.name and len(crypto.name) > len(existing.name):
                            existing.name = crypto.name
                    
                    # Fill in missing data
                    if not existing.current_price and crypto.current_price:
                        existing.current_price = crypto.current_price
                    if not existing.total_volume and crypto.total_volume:
                        existing.total_volume = crypto.total_volume
                    if existing.price_change_percentage_24h is None and crypto.price_change_percentage_24h is not None:
                        existing.price_change_percentage_24h = crypto.price_change_percentage_24h
                        existing.price_change_24h = crypto.price_change_24h
        
        # Sort by market cap (descending) if available, otherwise by volume
        # Cryptos with market_cap will be sorted first, then by volume
        sorted_cryptos = sorted(
            crypto_map.values(),
            key=lambda x: (
                x.market_cap if x.market_cap else 0,  # Market cap first
                x.total_volume if x.total_volume else 0,  # Then volume
                x.current_price if x.current_price else 0  # Then price as tiebreaker
            ),
            reverse=True
        )
        
        print(f"📊 Total unique cryptocurrencies: {len(sorted_cryptos)}")
        
        # Debug: Show first 10 symbols with their sources
        if sorted_cryptos:
            symbols_info = []
            for c in sorted_cryptos[:10]:
                source = "CG" if c.market_cap else "BN"
                symbols_info.append(f"{c.symbol}({source})")
            print(f"   Top 10: {', '.join(symbols_info)}")
        
        if len(sorted_cryptos) < 10:
            print("⚠️  Warning: Few cryptos returned. This might be due to:")
            print("   1. Rate limiting (CoinGecko free tier: 30-50 calls/min)")
            print("   2. API errors - check console for details")
            print("   3. Network issues")
            print("   4. Data validation filtering out invalid entries")
            print(f"   Current crypto_map has {len(crypto_map)} entries")
        
        # Ensure we return at least some cryptos - if we have any, return them
        if not sorted_cryptos:
            print("❌ No cryptos to return! Check API connections.")
        
        return sorted_cryptos
    
    async def fetch_crypto_detail(self, crypto_id: str) -> Optional[CryptoDetail]:
        """
        Fetch detailed information about a specific cryptocurrency
        Supports both unified IDs (crypto_btc) and source-specific IDs
        """
        # Extract symbol from unified ID format (crypto_btc -> btc)
        symbol = None
        if crypto_id.startswith('crypto_'):
            symbol = crypto_id.replace('crypto_', '').upper()
        
        # Map common symbols to CoinGecko IDs
        symbol_to_gecko_id = {
            'BTC': 'bitcoin',
            'ETH': 'ethereum',
            'BNB': 'binancecoin',
            'SOL': 'solana',
            'ADA': 'cardano',
            'XRP': 'ripple',
            'DOT': 'polkadot',
            'DOGE': 'dogecoin',
            'MATIC': 'matic-network',
            'AVAX': 'avalanche-2',
        }
        
        # Try CoinGecko first (better data quality)
        coingecko_source = None
        for source in self.sources:
            if isinstance(source, CoinGeckoSource):
                coingecko_source = source
                break
        
        if coingecko_source and symbol:
            # Try CoinGecko with mapped ID
            gecko_id = symbol_to_gecko_id.get(symbol, symbol.lower())
            try:
                result = await coingecko_source.fetch_crypto_detail(f"coingecko_{gecko_id}")
                if result:
                    result.id = f"crypto_{symbol.lower()}"
                    history = await self.fetch_historical_data(result.id, days=30)
                    result.historical_data = history
                    await self._attach_order_book_and_liquidation(result)
                    return result
            except Exception as e:
                print(f"Error fetching from CoinGecko: {e}")
        
        # Fallback to Binance
        binance_source = None
        for source in self.sources:
            if isinstance(source, BinanceSource):
                binance_source = source
                break
        
        if binance_source and symbol:
            try:
                result = await binance_source.fetch_crypto_detail(f"binance_{symbol.lower()}")
                if result:
                    result.id = f"crypto_{symbol.lower()}"
                    history = await self.fetch_historical_data(result.id, days=30)
                    result.historical_data = history
                    await self._attach_order_book_and_liquidation(result)
                    return result
            except Exception as e:
                print(f"Error fetching from Binance: {e}")
        
        # Last resort: try all sources with original ID
        tasks = [source.fetch_crypto_detail(crypto_id) for source in self.sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, Exception):
                continue
            if result:
                if not result.id.startswith('crypto_'):
                    result.id = f"crypto_{result.symbol.lower()}"
                history = await self.fetch_historical_data(result.id, days=30)
                result.historical_data = history
                await self._attach_order_book_and_liquidation(result)
                return result
        
        return None

    async def _attach_order_book_and_liquidation(self, detail: CryptoDetail) -> None:
        """
        Attach order book depth (buy/sell pressure) and liquidation data from major exchanges.
        """
        symbol = getattr(detail, "symbol", None) or (detail.id.replace("crypto_", "").upper() if detail.id else None)
        current_price = detail.current_price
        if not symbol or not current_price or current_price <= 0:
            return
        depths = []
        binance_source = None
        for source in self.sources:
            if isinstance(source, BinanceSource):
                binance_source = source
                break
        if binance_source:
            ob = await binance_source.fetch_order_book_depth(symbol, current_price)
            if ob:
                depths.append(ob)
                print(f"   Order book depth: Binance {symbol} — 2% buy ${ob.depth_levels[1].buy_pressure_usd:,.0f}, sell ${ob.depth_levels[1].sell_pressure_usd:,.0f}")
        if depths:
            detail.order_book_depths = depths
        # Liquidation: placeholder; can be wired to Binance Futures / Coinglass later
        # detail.liquidation_data = await self._fetch_liquidation_data(symbol, current_price)
    
    async def fetch_historical_data(self, crypto_id: str, days: int = 30) -> List[HistoricalData]:
        """
        Fetch historical price data for a cryptocurrency
        Tries multiple sources and ID formats
        """
        # Extract symbol from unified ID
        symbol = None
        if crypto_id.startswith('crypto_'):
            symbol = crypto_id.replace('crypto_', '').upper()
        
        # Map common symbols to CoinGecko IDs
        symbol_to_gecko_id = {
            'BTC': 'bitcoin',
            'ETH': 'ethereum',
            'BNB': 'binancecoin',
            'SOL': 'solana',
            'ADA': 'cardano',
            'XRP': 'ripple',
            'DOT': 'polkadot',
            'DOGE': 'dogecoin',
            'MATIC': 'matic-network',
            'AVAX': 'avalanche-2',
        }
        
        # Try CoinGecko first (better historical data)
        coingecko_source = None
        for source in self.sources:
            if isinstance(source, CoinGeckoSource):
                coingecko_source = source
                break
        
        if coingecko_source and symbol:
            gecko_id = symbol_to_gecko_id.get(symbol, symbol.lower())
            try:
                history = await coingecko_source.fetch_historical_data(f"coingecko_{gecko_id}", days)
                if history:
                    return history
            except Exception as e:
                print(f"Error fetching history from CoinGecko: {e}")
        
        # Fallback to Binance
        binance_source = None
        for source in self.sources:
            if isinstance(source, BinanceSource):
                binance_source = source
                break
        
        if binance_source and symbol:
            try:
                history = await binance_source.fetch_historical_data(f"binance_{symbol.lower()}", days)
                if history:
                    return history
            except Exception as e:
                print(f"Error fetching history from Binance: {e}")
        
        # Return empty list if no source provides data
        return []
