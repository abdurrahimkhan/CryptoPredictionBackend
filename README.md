# Crypto Prediction Backend

Python FastAPI backend for cryptocurrency price predictions.

## Setup

1. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create a `.env` file:
```env
# OpenAI API Key (required for AI predictions)
OPENAI_API_KEY=your_openai_api_key_here

# Optional: Enhanced macroeconomic data (improves prediction accuracy)
NEWS_API_KEY=your_newsapi_key  # Get from https://newsapi.org
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_key  # Get from https://www.alphavantage.co

# Optional: Other API keys
API_KEY_BINANCE=your_binance_api_key
API_KEY_COINGECKO=your_coingecko_api_key
```

**Important**: 
- Add your OpenAI API key to enable AI-powered predictions. Without it, the system will fall back to a basic ML model.
- Add NewsAPI key for real-time financial news (optional but recommended)
- The system works without these keys but predictions will be less accurate

4. Run the server:
```bash
python main.py
```

Or with uvicorn:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## API Endpoints

- `GET /` - API information
- `GET /health` - Health check
- `GET /api/cryptos` - Get list of cryptocurrencies
- `GET /api/cryptos/{id}` - Get cryptocurrency details
- `GET /api/cryptos/{id}/history?days=30` - Get historical data
- `GET /api/cryptos/{id}/predict` - Get AI predictions

## Adding New Data Sources

1. Create a new file in `services/sources/` (e.g., `coinbase.py`)
2. Inherit from `BaseSource` class
3. Implement the required methods
4. Add the source to `DataFetcher.__init__()`

## AI Predictions with OpenAI

The prediction service uses **OpenAI's GPT-4o-mini** model for intelligent price predictions with **comprehensive macroeconomic context**. The system:

1. **Fetches multi-source data**: Aggregates current prices from all exchanges (Binance, CoinGecko, etc.)
2. **Gathers macroeconomic context**: 
   - Central bank interest rates (US Fed, ECB, BoE)
   - Economic indicators (GDP, inflation, unemployment)
   - Financial news and market sentiment
   - Risk level assessment
3. **Analyzes historical data**: Sends price history, volume, volatility, and trends to OpenAI
4. **Generates predictions**: Gets AI-powered forecasts for 7, 30, and 90 days considering:
   - Technical analysis (price patterns, volatility)
   - Multi-exchange price consensus
   - Interest rate policies and trends
   - Economic indicators and their impact
   - Financial news sentiment
   - Market risk environment
5. **Falls back to ML**: If OpenAI is unavailable, uses a linear regression model

### Setting up OpenAI

1. Get your API key from [OpenAI](https://platform.openai.com/api-keys)
2. Add it to your `.env` file:
   ```env
   OPENAI_API_KEY=sk-your-key-here
   ```
3. Restart the backend server

### Prediction Features

- **Short-term (7 days)**: Near-term price forecast
- **Medium-term (30 days)**: Monthly outlook
- **Long-term (90 days)**: Quarterly projection
- **Confidence score**: AI's confidence in the predictions (0-1)

Predictions are displayed on the chart as green dashed lines, showing future price points.

## Macroeconomic Context Integration

The prediction system now considers **real-world financial factors** that affect cryptocurrency prices:

### Interest Rates
- **US Federal Reserve Rate**: Lower rates → bullish for crypto (risk-on)
- **European Central Bank Rate**: EU monetary policy impact
- **Bank of England Rate**: UK economic conditions

### Economic Indicators
- **GDP Growth**: Economic health indicator
- **Inflation Rate (CPI)**: High inflation may drive crypto adoption
- **Unemployment Rate**: Labor market conditions
- **Economic Policy Uncertainty**: Global risk assessment

### Financial News
- Recent cryptocurrency and financial market news
- Sentiment analysis (positive/negative/neutral)
- Relevance scoring for crypto markets

### Market Sentiment & Risk
- Overall market sentiment (bullish/bearish/neutral)
- Risk level assessment (low/medium/high)

**How it works**: When you request a prediction, the system:
1. Fetches current macroeconomic data
2. Analyzes how these factors historically correlate with crypto prices
3. Includes this context in the OpenAI prompt
4. Gets predictions that account for real-world financial conditions

## Improving Predictions

The system currently uses OpenAI GPT-4o-mini with comprehensive macroeconomic context. To improve further:

1. **Switch to GPT-4**: Change model in `prediction_service.py` for more accurate predictions
2. **Add real-time data sources**:
   - FRED API for actual Federal Reserve interest rates
   - World Bank API for economic indicators
   - RSS feeds from financial news sites
3. **Enhance sentiment analysis**: Use NLP models for better news sentiment
4. **Add more indicators**: 
   - Stock market indices (S&P 500 correlation)
   - Gold prices (safe haven correlation)
   - Dollar strength (DXY index)
   - Regulatory news tracking
5. **Fine-tune the prompt**: Adjust weights for different factors
6. **Use time series models**: LSTM, ARIMA, Prophet as additional fallback
