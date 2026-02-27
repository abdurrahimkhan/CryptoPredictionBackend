from abc import ABC, abstractmethod
from typing import List, Optional
from models.crypto import Crypto, CryptoDetail, HistoricalData


class BaseSource(ABC):
    """
    Base class for all cryptocurrency data sources
    """
    
    @abstractmethod
    async def fetch_cryptos(self) -> List[Crypto]:
        """
        Fetch list of cryptocurrencies
        """
        pass
    
    @abstractmethod
    async def fetch_crypto_detail(self, crypto_id: str) -> Optional[CryptoDetail]:
        """
        Fetch detailed information about a specific cryptocurrency
        """
        pass
    
    @abstractmethod
    async def fetch_historical_data(self, crypto_id: str, days: int) -> List[HistoricalData]:
        """
        Fetch historical price data
        """
        pass
