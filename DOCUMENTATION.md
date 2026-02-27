# Backend Documentation - Crypto Prediction API

## Table of Contents
1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Technology Stack](#technology-stack)
4. [Project Structure](#project-structure)
5. [API Endpoints](#api-endpoints)
6. [Data Sources](#data-sources)
7. [Prediction System](#prediction-system)
8. [Data Models](#data-models)
9. [External APIs Used](#external-apis-used)
10. [Setup & Configuration](#setup--configuration)
11. [Error Handling](#error-handling)
12. [Rate Limiting & Best Practices](#rate-limiting--best-practices)

---

## Overview

The backend is a **FastAPI-based REST API** that aggregates cryptocurrency data from multiple sources (Binance, CoinGecko), unifies it into a consistent format, and generates AI-powered price predictions using OpenAI's GPT-4o-mini model. The system also incorporates macroeconomic context (interest rates, economic indicators, financial news) to enhance prediction accuracy.

### Key Features
- **Multi-source data aggregation**: Fetches data from Binance and CoinGecko simultaneously
- **Data unification**: Merges data from different sources using cryptocurrency symbols
- **AI-powered predictions**: Uses OpenAI GPT-4o-mini for intelligent price forecasting
- **Macroeconomic integration**: Considers interest rates, economic indicators, and financial news
- **Fallback mechanisms**: ML-based predictions when OpenAI is unavailable
- **Robust validation**: Ensures predictions are distinct and realistic

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      FastAPI Application                      │
│                      (main.py)                                │
└───────────────────────┬───────────────────────────────────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
┌───────▼──────┐ ┌──────▼──────┐ ┌──────▼──────┐
│ DataFetcher  │ │ Prediction  │ │ MacroData   │
│   Service    │ │   Service    │ │  Service    │
└───────┬──────┘ └──────┬──────┘ └──────┬──────┘
        │               │               │
        │       ┌───────▼───────┐       │
        │       │   OpenAI API  │       │
        │       │  (GPT-4o-mini)│       │
        │       └───────────────┘       │
        │                               │
┌───────▼───────────┐         ┌─────────▼──────────┐
│  Data Sources     │         │  Macro Data APIs    │
│  - Binance        │         │  - Interest Rates   │
│  - CoinGecko      │         │  - Economic Data    │
│  - (Extensible)   │         │  - Financial News   │
└───────────────────┘         └─────────────────────┘
```

### Request Flow

1. **Client Request** → FastAPI endpoint
2. **DataFetcher** → Fetches from multiple sources in parallel
3. **Data Unification** → Merges data by symbol (BTC, ETH, etc.)
4. **Prediction Service** → 
   - Fetches historical data
   - Gathers macroeconomic context
   - Calls OpenAI API with comprehensive prompt
   - Validates and adjusts predictions
   - Falls back to ML model if needed
5. **Response** → Returns unified data with predictions

---

## Technology Stack

### Core Framework
- **FastAPI** (v0.104.1+): Modern, fast web framework for building APIs
- **Python 3.13**: Latest Python version
- **Uvicorn**: ASGI server for running FastAPI

### Data Processing
- **Pandas** (v2.2.2+): Data manipulation and analysis
- **NumPy** (v1.26.4+): Numerical computing
- **httpx**: Async HTTP client for API calls

### Machine Learning
- **scikit-learn** (v1.4.0+): ML models (Linear Regression fallback)
- **OpenAI** (v1.10.0+): GPT-4o-mini for AI predictions

### Data Validation
- **Pydantic** (v2.5.0+): Data validation using Python type annotations

### Environment Management
- **python-dotenv**: Environment variable management

---

## Project Structure

```
backend/
├── main.py                      # FastAPI application entry point
├── requirements.txt             # Python dependencies
├── .env                         # Environment variables (not in git)
│
├── models/                      # Pydantic data models
│   ├── crypto.py               # Crypto-related models
│   └── macro.py                 # Macroeconomic models
│
└── services/                    # Business logic services
    ├── data_fetcher.py          # Multi-source data aggregation
    ├── prediction_service.py   # AI/ML prediction engine
    ├── macro_data_service.py    # Macroeconomic data fetching
    │
    └── sources/                 # Data source implementations
        ├── base_source.py       # Abstract base class
        ├── binance.py           # Binance API integration
        └── coingecko.py         # CoinGecko API integration
```

---

## API Endpoints

### Base URL
```
http://localhost:8000
```

### 1. Root Endpoint
**GET** `/`

Returns API information and available endpoints.

**Response:**
```json
{
  "message": "Crypto Prediction API",
  "version": "1.0.0",
  "endpoints": {
    "cryptos": "/api/cryptos",
    "crypto_detail": "/api/cryptos/{id}",
    "history": "/api/cryptos/{id}/history",
    "predict": "/api/cryptos/{id}/predict"
  }
}
```

---

### 2. Get All Cryptocurrencies
**GET** `/api/cryptos`

Fetches a list of all cryptocurrencies from multiple sources, unified by symbol.

**Response Model:** `List[Crypto]`

**Example Response:**
```json
[
  {
    "id": "crypto_btc",
    "name": "Bitcoin",
    "symbol": "BTC",
    "current_price": 89574.88,
    "market_cap": 1760000000000,
    "total_volume": 25000000000,
    "price_change_24h": -1234.56,
    "price_change_percentage_24h": -1.36,
    "prediction": null
  },
  {
    "id": "crypto_eth",
    "name": "Ethereum",
    "symbol": "ETH",
    "current_price": 2949.17,
    "market_cap": 354000000000,
    "total_volume": 12000000000,
    "price_change_24h": -85.23,
    "price_change_percentage_24h": -2.85,
    "prediction": null
  }
]
```

**How it works:**
1. Fetches data from all sources (Binance, CoinGecko) in parallel using `asyncio.gather()`
2. Unifies data by symbol (e.g., BTC from Binance + Bitcoin from CoinGecko → `crypto_btc`)
3. Merges data, preferring CoinGecko for market cap and names
4. Sorts by market cap (descending), then by volume
5. Returns unified list

---

### 3. Get Cryptocurrency Detail
**GET** `/api/cryptos/{crypto_id}`

Fetches detailed information about a specific cryptocurrency, including historical data.

**Parameters:**
- `crypto_id` (path): Unified ID format `crypto_btc`, `crypto_eth`, etc.

**Response Model:** `CryptoDetail`

**Example Request:**
```
GET /api/cryptos/crypto_btc
```

**Example Response:**
```json
{
  "id": "crypto_btc",
  "name": "Bitcoin",
  "symbol": "BTC",
  "current_price": 89574.88,
  "market_cap": 1760000000000,
  "total_volume": 25000000000,
  "price_change_24h": -1234.56,
  "price_change_percentage_24h": -1.36,
  "prediction": null,
  "historical_data": [
    {
      "date": "2024-01-15T00:00:00",
      "price": 87500.00,
      "volume": 22000000000
    },
    {
      "date": "2024-01-16T00:00:00",
      "price": 88200.00,
      "volume": 23500000000
    }
  ],
  "predictions": null,
  "sources": [
    {
      "source": "CoinGecko",
      "symbol": "BTC",
      "current_price": 89574.88,
      "market_cap": 1760000000000,
      "total_volume": 25000000000,
      "price_change_24h": -1234.56,
      "price_change_percentage_24h": -1.36
    },
    {
      "source": "Binance",
      "symbol": "BTC",
      "current_price": 89580.00,
      "market_cap": null,
      "total_volume": 24800000000,
      "price_change_24h": -1240.00,
      "price_change_percentage_24h": -1.37
    }
  ]
}
```

**How it works:**
1. Extracts symbol from `crypto_id` (e.g., `crypto_btc` → `BTC`)
2. Maps symbol to CoinGecko ID (e.g., `BTC` → `bitcoin`)
3. Tries CoinGecko first (better data quality)
4. Falls back to Binance if CoinGecko fails
5. Fetches 30 days of historical data
6. Returns unified `CryptoDetail` with multi-source snapshots

---

### 4. Get Historical Data
**GET** `/api/cryptos/{crypto_id}/history?days=30`

Fetches historical price and volume data for a cryptocurrency.

**Parameters:**
- `crypto_id` (path): Unified ID format
- `days` (query, optional): Number of days (default: 30)

**Response Model:** `List[HistoricalData]`

**Example Request:**
```
GET /api/cryptos/crypto_btc/history?days=90
```

**Example Response:**
```json
[
  {
    "date": "2024-01-15T00:00:00",
    "price": 87500.00,
    "volume": 22000000000
  },
  {
    "date": "2024-01-16T00:00:00",
    "price": 88200.00,
    "volume": 23500000000
  },
  {
    "date": "2024-01-17T00:00:00",
    "price": 89000.00,
    "volume": 24500000000
  }
]
```

---

### 5. Get AI Predictions
**GET** `/api/cryptos/{crypto_id}/predict`

Generates AI-powered price predictions for 7, 30, and 90 days using OpenAI GPT-4o-mini.

**Parameters:**
- `crypto_id` (path): Unified ID format

**Response Model:** `Predictions`

**Example Request:**
```
GET /api/cryptos/crypto_btc/predict
```

**Example Response:**
```json
{
  "short_term": 92000.00,
  "medium_term": 95000.00,
  "long_term": 98000.00,
  "confidence": 0.75
}
```

**How it works:**
1. Fetches unified crypto detail (includes multi-source data)
2. Fetches 90 days of historical data
3. Fetches macroeconomic context (interest rates, indicators, news)
4. Calls `PredictionService.predict()` which:
   - Tries OpenAI API first
   - Validates predictions are distinct
   - Falls back to trend-based calculations if OpenAI returns identical values
   - Falls back to ML model if OpenAI fails
5. Returns validated predictions

**Prediction Validation:**
- Ensures 7d, 30d, and 90d predictions are different (minimum 0.5% difference)
- If OpenAI returns identical values, uses trend-based calculations
- Multiple validation layers ensure realistic price progression

---

### 6. Health Check
**GET** `/health`

Returns API health status.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-20T10:30:00.000000"
}
```

---

## Data Sources

### 1. Binance API

**Base URL:** `https://api.binance.com/api/v3`

**Endpoints Used:**
- `GET /ticker/24hr` - 24-hour ticker statistics
- `GET /klines` - Historical candlestick data

**Example Binance Response (24hr Ticker):**
```json
[
  {
    "symbol": "BTCUSDT",
    "lastPrice": "89580.00",
    "priceChangePercent": "-1.37",
    "quoteVolume": "24800000000",
    "volume": "276.5"
  },
  {
    "symbol": "ETHUSDT",
    "lastPrice": "2949.50",
    "priceChangePercent": "-2.85",
    "quoteVolume": "12000000000",
    "volume": "4068.2"
  }
]
```

**Rate Limits:**
- Weight-based system
- 1200 requests per minute (IP-based)
- No API key required for public endpoints

**Implementation:** `services/sources/binance.py`

---

### 2. CoinGecko API

**Base URL:** `https://api.coingecko.com/api/v3`

**Endpoints Used:**
- `GET /coins/markets` - Market data for multiple coins
- `GET /coins/{id}` - Detailed coin information
- `GET /coins/{id}/market_chart` - Historical market data

**Example CoinGecko Response (Markets):**
```json
[
  {
    "id": "bitcoin",
    "symbol": "btc",
    "name": "Bitcoin",
    "image": "https://assets.coingecko.com/coins/images/1/large/bitcoin.png",
    "current_price": 89574.88,
    "market_cap": 1760000000000,
    "market_cap_rank": 1,
    "fully_diluted_valuation": 1880000000000,
    "total_volume": 25000000000,
    "high_24h": 91000.00,
    "low_24h": 88000.00,
    "price_change_24h": -1234.56,
    "price_change_percentage_24h": -1.36,
    "market_cap_change_24h": -24000000000,
    "market_cap_change_percentage_24h": -1.35,
    "circulating_supply": 19650000,
    "total_supply": 19650000,
    "max_supply": 21000000,
    "ath": 69045.00,
    "ath_change_percentage": 29.7,
    "ath_date": "2021-11-10T14:24:11.849Z",
    "atl": 67.81,
    "atl_change_percentage": 132000.0,
    "atl_date": "2013-07-06T00:00:00.000Z",
    "last_updated": "2024-01-20T10:30:00.000Z"
  }
]
```

**Rate Limits:**
- Free tier: 30-50 calls/minute
- Pro tier: Higher limits with API key
- 429 status code when rate limited

**Implementation:** `services/sources/coingecko.py`

---

## Prediction System

### Architecture

The prediction system uses a **multi-layered approach**:

1. **Primary**: OpenAI GPT-4o-mini with comprehensive context
2. **Fallback 1**: Trend-based calculations (when OpenAI returns identical values)
3. **Fallback 2**: ML model (Linear Regression) when OpenAI is unavailable

### OpenAI Prediction Flow

```
1. Gather Data
   ├── Historical prices (last 30 days)
   ├── Volume data
   ├── Multi-source current prices
   └── Macroeconomic context

2. Calculate Statistics
   ├── Price changes (7d, 30d)
   ├── Volatility
   ├── Moving averages (7d, 14d)
   ├── Trend direction (bullish/bearish/neutral)
   └── Momentum indicators

3. Build Comprehensive Prompt
   ├── Current price and statistics
   ├── Recent price history
   ├── Multi-exchange price consensus
   ├── Interest rates (Fed, ECB, BoE)
   ├── Economic indicators (GDP, inflation, unemployment)
   ├── Financial news with sentiment
   └── Market sentiment and risk level

4. Call OpenAI API
   ├── Model: gpt-4o-mini
   ├── Temperature: 0.7 (for variation)
   └── Max tokens: 800

5. Parse & Validate Response
   ├── Extract JSON from response
   ├── Check for identical predictions
   ├── Validate minimum differences (0.5%)
   ├── Adjust if too similar
   └── Final enforcement (1% minimum)

6. Return Predictions
   └── short_term (7d), medium_term (30d), long_term (90d)
```

### Prediction Validation

The system includes **multiple validation layers** to ensure predictions are realistic:

1. **Exact Match Detection**: Detects if all three predictions are identical
2. **Tolerance Check**: Requires minimum 0.5% difference between timeframes
3. **Progressive Validation**: Ensures 2% minimum difference
4. **Final Enforcement**: Guarantees 1% minimum difference before returning
5. **Trend-Based Fallback**: If OpenAI returns identical values, calculates based on:
   - Historical trends
   - Volatility
   - Momentum
   - Moving averages

### Trend-Based Calculations

When OpenAI returns identical predictions, the system calculates predictions using:

```python
# For bullish trends:
short_term = current_price * (1 + 1-3% based on momentum)
medium_term = current_price * (1 + 3-8% based on momentum + volatility)
long_term = current_price * (1 + 8-20% based on momentum + volatility)

# For bearish trends:
short_term = current_price * (1 - 1-3%)
medium_term = current_price * (1 - 3-8%)
long_term = current_price * (1 - 8-20%)
```

### ML Fallback Model

When OpenAI is unavailable, uses **Linear Regression** with features:
- Current price
- Volume
- 7-day moving average
- 30-day moving average
- Volatility (7-day rolling std)

**Implementation:** `services/prediction_service.py`

---

## Data Models

### Crypto
```python
class Crypto(BaseModel):
    id: str                          # Unified ID: "crypto_btc"
    name: str                        # Full name: "Bitcoin"
    symbol: str                      # Symbol: "BTC"
    current_price: Optional[float]   # Current USD price
    market_cap: Optional[float]     # Market capitalization
    total_volume: Optional[float]     # 24h trading volume
    price_change_24h: Optional[float]
    price_change_percentage_24h: Optional[float]
    prediction: Optional[Prediction]  # Legacy field
```

### CryptoDetail
```python
class CryptoDetail(Crypto):
    historical_data: Optional[List[HistoricalData]]
    predictions: Optional[Predictions]
    sources: Optional[List[SourceSnapshot]]  # Multi-source data
```

### HistoricalData
```python
class HistoricalData(BaseModel):
    date: str      # ISO format: "2024-01-15T00:00:00"
    price: float   # Close price
    volume: float  # Trading volume
```

### Predictions
```python
class Predictions(BaseModel):
    short_term: float   # 7-day prediction
    medium_term: float  # 30-day prediction
    long_term: float    # 90-day prediction
    confidence: float    # 0.0 to 1.0
```

### SourceSnapshot
```python
class SourceSnapshot(BaseModel):
    source: str                    # "Binance", "CoinGecko"
    symbol: str
    current_price: Optional[float]
    market_cap: Optional[float]
    total_volume: Optional[float]
    price_change_24h: Optional[float]
    price_change_percentage_24h: Optional[float]
```

**Implementation:** `models/crypto.py`

---

## External APIs Used

### 1. Binance Public API
- **URL**: `https://api.binance.com/api/v3`
- **Authentication**: None (public endpoints)
- **Rate Limit**: 1200 requests/minute
- **Documentation**: https://binance-docs.github.io/apidocs/spot/en/

### 2. CoinGecko API
- **URL**: `https://api.coingecko.com/api/v3`
- **Authentication**: Optional (API key for higher limits)
- **Rate Limit**: 30-50 calls/minute (free tier)
- **Documentation**: https://www.coingecko.com/en/api

### 3. OpenAI API
- **URL**: `https://api.openai.com/v1/chat/completions`
- **Authentication**: API key required
- **Model**: `gpt-4o-mini`
- **Rate Limit**: Based on tier
- **Documentation**: https://platform.openai.com/docs

### 4. NewsAPI (Optional)
- **URL**: `https://newsapi.org/v2`
- **Authentication**: API key required
- **Purpose**: Financial news for macroeconomic context
- **Documentation**: https://newsapi.org/docs

### 5. Alpha Vantage (Optional)
- **URL**: `https://www.alphavantage.co/query`
- **Authentication**: API key required
- **Purpose**: Economic indicators
- **Documentation**: https://www.alphavantage.co/documentation/

---

## Setup & Configuration

### 1. Install Dependencies
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Environment Variables

Create a `.env` file:

```env
# Required for AI predictions
OPENAI_API_KEY=sk-your-openai-api-key-here

# Optional: Enhanced macroeconomic data
NEWS_API_KEY=your-newsapi-key
ALPHA_VANTAGE_API_KEY=your-alpha-vantage-key

# Optional: Higher rate limits
API_KEY_BINANCE=your-binance-api-key
API_KEY_COINGECKO=your-coingecko-api-key
```

### 3. Run the Server

```bash
# Development mode (auto-reload)
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Production mode
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 4. Verify Installation

```bash
# Health check
curl http://localhost:8000/health

# List cryptos
curl http://localhost:8000/api/cryptos
```

---

## Error Handling

### HTTP Status Codes

- **200 OK**: Successful request
- **400 Bad Request**: Invalid parameters or insufficient data
- **404 Not Found**: Cryptocurrency not found
- **500 Internal Server Error**: Server-side error

### Error Response Format

```json
{
  "detail": "Error message describing what went wrong"
}
```

### Common Errors

1. **Rate Limiting (429)**
   - CoinGecko free tier: 30-50 calls/minute
   - Solution: Add delays, use API keys, or implement caching

2. **Insufficient Historical Data (400)**
   - Requires minimum 30 days of data
   - Solution: Use a cryptocurrency with sufficient history

3. **OpenAI API Errors**
   - Invalid API key
   - Rate limiting
   - Network issues
   - Solution: System automatically falls back to ML model

4. **Data Source Failures**
   - Network timeouts
   - API changes
   - Solution: System tries multiple sources and falls back gracefully

---

## Rate Limiting & Best Practices

### Rate Limit Management

1. **Parallel Requests**: Use `asyncio.gather()` for concurrent API calls
2. **Error Handling**: Catch and handle 429 errors gracefully
3. **Fallback Sources**: Try multiple sources if one fails
4. **Caching**: Consider implementing Redis for frequently accessed data

### Best Practices

1. **API Keys**: Use API keys for higher rate limits when available
2. **Error Logging**: Log all errors for debugging
3. **Data Validation**: Validate all external API responses
4. **Timeout Handling**: Set appropriate timeouts (10 seconds default)
5. **Retry Logic**: Implement exponential backoff for failed requests

---

## Adding New Data Sources

### Step 1: Create Source Class

Create a new file in `services/sources/` (e.g., `coinbase.py`):

```python
from services.sources.base_source import BaseSource
from models.crypto import Crypto, CryptoDetail, HistoricalData

class CoinbaseSource(BaseSource):
    BASE_URL = "https://api.coinbase.com/v2"
    
    async def fetch_cryptos(self) -> List[Crypto]:
        # Implementation
        pass
    
    async def fetch_crypto_detail(self, crypto_id: str) -> Optional[CryptoDetail]:
        # Implementation
        pass
    
    async def fetch_historical_data(self, crypto_id: str, days: int) -> List[HistoricalData]:
        # Implementation
        pass
```

### Step 2: Register Source

Add to `services/data_fetcher.py`:

```python
from services.sources.coinbase import CoinbaseSource

class DataFetcher:
    def __init__(self):
        self.sources = [
            BinanceSource(),
            CoinGeckoSource(),
            CoinbaseSource(),  # Add here
        ]
```

---

## Testing

### Manual Testing

```bash
# Test health endpoint
curl http://localhost:8000/health

# Test crypto list
curl http://localhost:8000/api/cryptos | jq

# Test crypto detail
curl http://localhost:8000/api/cryptos/crypto_btc | jq

# Test predictions
curl http://localhost:8000/api/cryptos/crypto_btc/predict | jq
```

### API Documentation

FastAPI automatically generates interactive API documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## Performance Considerations

1. **Async Operations**: All I/O operations are async for better performance
2. **Parallel Fetching**: Multiple sources fetched concurrently
3. **Connection Pooling**: httpx uses connection pooling
4. **Response Caching**: Consider implementing caching for frequently accessed data

---

## Security Considerations

1. **API Keys**: Never commit API keys to version control
2. **CORS**: Configured to allow only specific origins
3. **Input Validation**: All inputs validated using Pydantic
4. **Error Messages**: Don't expose sensitive information in error messages

---

## Future Enhancements

- [ ] Add more data sources (Coinbase, Kraken, etc.)
- [ ] Implement WebSocket for real-time updates
- [ ] Add caching layer (Redis)
- [ ] Implement rate limiting middleware
- [ ] Add authentication and user management
- [ ] Implement prediction accuracy tracking
- [ ] Add more sophisticated ML models (LSTM, Transformer)

---

## Support & Troubleshooting

### Common Issues

1. **"No cryptos returned"**
   - Check rate limits (CoinGecko free tier)
   - Verify network connectivity
   - Check API endpoint URLs

2. **"OpenAI API error"**
   - Verify API key is set correctly
   - Check API key has sufficient credits
   - System will fall back to ML model

3. **"Insufficient historical data"**
   - Use a major cryptocurrency (BTC, ETH)
   - Ensure data source has sufficient history

### Debug Mode

Enable debug logging by setting environment variable:
```bash
export LOG_LEVEL=DEBUG
```

---

## License

MIT License
