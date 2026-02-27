from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

import sys
from pathlib import Path

# Add current directory to path for imports
sys.path.append(str(Path(__file__).parent))

from models.crypto import Crypto, CryptoDetail, HistoricalData, Predictions
from services.data_fetcher import DataFetcher
from services.prediction_service import PredictionService
from services.macro_data_service import MacroDataService

load_dotenv()

app = FastAPI(title="Crypto Prediction API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001","http://zgg04w88w0gswc40gog0scoc.62.84.179.168.sslip.io"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
data_fetcher = DataFetcher()
prediction_service = PredictionService()
macro_data_service = MacroDataService()


@app.get("/")
async def root():
    return {
        "message": "Crypto Prediction API",
        "version": "1.0.0",
        "endpoints": {
            "cryptos": "/api/cryptos",
            "crypto_detail": "/api/cryptos/{id}",
            "history": "/api/cryptos/{id}/history",
            "predict": "/api/cryptos/{id}/predict"
        }
    }


@app.get("/api/cryptos", response_model=List[Crypto])
async def get_cryptos():
    """
    Get list of cryptocurrencies with current prices and basic info
    """
    try:
        cryptos = await data_fetcher.fetch_all_cryptos()
        print(f"🚀 API: Returning {len(cryptos)} cryptocurrencies")
        if cryptos:
            print(f"   First 5: {[f'{c.symbol} (${c.current_price})' for c in cryptos[:5]]}")
        return cryptos
    except Exception as e:
        print(f"❌ API Error: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching cryptos: {str(e)}")


@app.get("/api/cryptos/{crypto_id}", response_model=CryptoDetail)
async def get_crypto_detail(crypto_id: str):
    """
    Get detailed information about a specific cryptocurrency
    """
    try:
        crypto = await data_fetcher.fetch_crypto_detail(crypto_id)
        if not crypto:
            raise HTTPException(status_code=404, detail="Cryptocurrency not found")
        return crypto
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching crypto detail: {str(e)}")


@app.get("/api/cryptos/{crypto_id}/history", response_model=List[HistoricalData])
async def get_crypto_history(crypto_id: str, days: int = 30):
    """
    Get historical price data for a cryptocurrency
    """
    try:
        history = await data_fetcher.fetch_historical_data(crypto_id, days)
        return history
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching history: {str(e)}")


@app.get("/api/cryptos/{crypto_id}/predict", response_model=Predictions)
async def get_prediction(crypto_id: str):
    """
    Get AI predictions for a cryptocurrency
    Fetches data from all sources, unifies it, and includes macroeconomic context
    """
    try:
        # Fetch unified crypto detail (includes multi-source data)
        detail = await data_fetcher.fetch_crypto_detail(crypto_id)
        if not detail:
            raise HTTPException(status_code=404, detail="Cryptocurrency not found")
        
        # Fetch historical data (use from detail if available, otherwise fetch separately)
        history = detail.historical_data or await data_fetcher.fetch_historical_data(crypto_id, days=90)
        
        if not history or len(history) < 30:
            raise HTTPException(
                status_code=400, 
                detail="Insufficient historical data for prediction"
            )
        
        # Fetch macroeconomic context (interest rates, economic indicators, news)
        print("📊 Fetching macroeconomic context...")
        macro_context = await macro_data_service.get_macro_context()
        
        # Generate predictions with all context
        predictions = await prediction_service.predict(
            crypto_id, 
            history, 
            detail=detail,
            macro_context=macro_context
        )
        
        print(f"✅ Generated predictions for {crypto_id}")
        return predictions
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error generating prediction: {e}")
        raise HTTPException(status_code=500, detail=f"Error generating prediction: {str(e)}")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
