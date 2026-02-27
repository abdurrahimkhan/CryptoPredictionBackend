# OpenAI API Interaction Documentation

This document provides a complete example of the prompt sent to OpenAI and the expected response format for cryptocurrency price predictions.

---

## API Configuration

**Model:** `gpt-4o-mini`  
**Temperature:** `0.7` (for variation in predictions)  
**Max Tokens:** `800`  
**Endpoint:** `https://api.openai.com/v1/chat/completions`

---

## Request Structure

### System Message

```json
{
  "role": "system",
  "content": "You are a financial analyst specializing in cryptocurrency price predictions. You MUST provide THREE DIFFERENT price predictions for 7-day, 30-day, and 90-day timeframes. These predictions should show realistic progression over time, not identical values. Always respond with valid JSON only."
}
```

### User Message (Full Prompt)

The user message contains a comprehensive prompt with cryptocurrency data, historical prices, multi-source exchange data, and macroeconomic context.

---

## Complete Example: Bitcoin (BTC) Prediction

### Example Input Data

**Cryptocurrency:** Bitcoin (BTC)  
**Current Price:** $89,574.88  
**Historical Data:** Last 30 days  
**Multi-Source Data:** Binance, CoinGecko  
**Macro Context:** Interest rates, economic indicators, financial news

---

### Full Prompt Sent to OpenAI

```
You are a senior cryptocurrency market analyst with expertise in macroeconomic factors, financial markets, and blockchain technology. Analyze the following comprehensive data for BTC and provide realistic price predictions.

=== CRYPTOCURRENCY DATA ===
Current Price: $89,574.88
Price Change (7 days): -1.36%
Price Change (30 days): 5.23%
Average Volume (30 days): $25,000,000,000
Volatility: 3.45%

Recent Price History (last 10 days):
  Day 1: $90,234.50
  Day 2: $91,120.00
  Day 3: $90,890.00
  Day 4: $89,450.00
  Day 5: $88,900.00
  Day 6: $89,200.00
  Day 7: $90,100.00
  Day 8: $89,800.00
  Day 9: $89,350.00
  Day 10: $89,574.88

=== MULTI-EXCHANGE CURRENT DATA ===
Current prices across different exchanges:
  CoinGecko: $89,574.88 (-1.36%)
  Binance: $89,580.00 (-1.37%)
  Average: $89,577.44 (Range: $89,574.88 - $89,580.00)

=== MACROECONOMIC CONTEXT ===

Central Bank Interest Rates:
  US Federal Reserve (USA): 5.5% (Federal Funds Rate) - Trend: stable
  European Central Bank (EU): 4.5% (Main Refinancing Operations Rate) - Trend: stable
  Bank of England (UK): 5.25% (Bank Rate) - Trend: stable

Note: Lower interest rates typically favor risk assets like cryptocurrency.

Key Economic Indicators:
  GDP Growth (USA): 2.5 % - Trend: stable
  Inflation (CPI) (USA): 3.2 % - Trend: decreasing
  Unemployment Rate (USA): 3.8 % - Trend: stable

Recent Financial News (Top 5):
  📈 Bitcoin ETF approval boosts institutional interest (CryptoNews)
  ➡️ Global inflation concerns ease slightly (Financial Times)
  📈 Tech stocks rally, signaling risk-on sentiment (Bloomberg)
  📉 Regulatory uncertainty looms over crypto market (Reuters)
  📉 Central banks hint at prolonged high interest rates (Wall Street Journal)

Overall Market Sentiment: 🐂 BULLISH
Risk Level: 🟡 MEDIUM

=== PREDICTION REQUIREMENTS ===
Based on ALL the above data, provide REALISTIC and DIFFERENT price predictions for THREE distinct time horizons:

1. SHORT-TERM (7 days): 
   - Reflects immediate market reactions, news impact, and short-term volatility
   - Typically shows smaller changes (usually ±2-5% from current price)
   - Influenced by: breaking news, daily trading patterns, technical support/resistance
   - Example: If current is $90,000 and trend is bullish, might predict $92,000-$94,000

2. MEDIUM-TERM (30 days):
   - Reflects monthly trends, economic policy changes, and market cycles
   - Shows more significant changes (usually ±5-15% from current price)
   - Influenced by: monthly economic data releases, interest rate decisions, quarterly trends
   - Example: If macro conditions improve, might predict $95,000-$105,000

3. LONG-TERM (90 days):
   - Reflects fundamental shifts, seasonal patterns, and major economic events
   - Shows substantial changes (usually ±10-30% from current price, sometimes more)
   - Influenced by: quarterly economic reports, major regulatory decisions, institutional adoption
   - Example: If bullish macro environment, might predict $100,000-$120,000

CRITICAL: The three predictions MUST be DIFFERENT values showing a realistic progression over time. Do NOT return the same value for all three timeframes.

Current Trend Analysis:
- Recent 3-day trend: -0.25%
- 7-day momentum: -1.36%
- Moving Average trend: NEUTRAL
- Volatility: 3.45% (higher volatility = wider prediction ranges)

CRITICAL FACTORS TO CONSIDER:
- Historical price patterns and volatility (3.45% volatility suggests moderate price ranges)
- Current multi-exchange price consensus
- Central bank interest rate policies and trends
- Economic indicators (inflation, GDP, unemployment)
- Recent financial news and market sentiment
- Risk level of current economic environment
- Correlation between traditional markets and crypto
- Regulatory environment and institutional adoption
- Market cycles and technical analysis patterns
- Time decay and compounding effects over longer periods

PREDICTION GUIDELINES:
- Short-term (7d): Focus on immediate momentum and news impact. If recent trend is NEUTRAL, project continuation with volatility adjustments.
- Medium-term (30d): Consider monthly patterns, economic calendar events, and trend acceleration/deceleration.
- Long-term (90d): Factor in fundamental shifts, macro policy changes, and potential major market events. Apply compound growth/decline patterns.

IMPORTANT MACROECONOMIC IMPACTS:
- Higher interest rates typically reduce crypto demand (risk-off environment) → more bearish long-term
- Lower interest rates typically increase crypto demand (risk-on environment) → more bullish long-term
- High inflation may drive crypto adoption as hedge → bullish medium/long-term
- Negative economic news may cause flight to safety (away from crypto) → bearish short-term
- Positive regulatory news may boost prices → bullish across all timeframes
- Market sentiment significantly impacts short-term movements → adjust short-term more than long-term

Respond ONLY with a valid JSON object in this exact format:
{
  "short_term": <predicted_price_as_number_different_from_others>,
  "medium_term": <predicted_price_as_number_different_from_others>,
  "long_term": <predicted_price_as_number_different_from_others>,
  "confidence": <confidence_0_to_1>,
  "reasoning": "<brief_explanation_explaining_why_each_timeframe_is_different>"
}

CRITICAL: Ensure short_term, medium_term, and long_term are ALL DIFFERENT values reflecting realistic price progression over time.

Do not include any text before or after the JSON. Only return the JSON object.
```

---

## API Request (cURL Example)

```bash
curl https://api.openai.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -d '{
    "model": "gpt-4o-mini",
    "messages": [
      {
        "role": "system",
        "content": "You are a financial analyst specializing in cryptocurrency price predictions. You MUST provide THREE DIFFERENT price predictions for 7-day, 30-day, and 90-day timeframes. These predictions should show realistic progression over time, not identical values. Always respond with valid JSON only."
      },
      {
        "role": "user",
        "content": "[Full prompt as shown above]"
      }
    ],
    "temperature": 0.7,
    "max_tokens": 800
  }'
```

---

## Example Response from OpenAI

### Successful Response

```json
{
  "id": "chatcmpl-abc123",
  "object": "chat.completion",
  "created": 1705747200,
  "model": "gpt-4o-mini",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "{\n  \"short_term\": 91500.00,\n  \"medium_term\": 94500.00,\n  \"long_term\": 98500.00,\n  \"confidence\": 0.72,\n  \"reasoning\": \"Short-term (7d): Current price shows slight bearish momentum (-1.36% over 7 days) but bullish market sentiment and positive ETF news suggest a quick recovery. Moderate volatility (3.45%) allows for a 2% upward adjustment to $91,500. Medium-term (30d): With decreasing inflation, stable GDP growth, and institutional interest from ETF approval, we expect a 5.5% increase to $94,500 as market confidence builds. Long-term (90d): Despite high interest rates, the combination of decreasing inflation, positive regulatory developments, and institutional adoption should drive a 10% increase to $98,500. The widening confidence interval reflects increased uncertainty over longer timeframes.\"\n}"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 650,
    "completion_tokens": 180,
    "total_tokens": 830
  }
}
```

### Parsed Response Content

The `content` field contains:

```json
{
  "short_term": 91500.00,
  "medium_term": 94500.00,
  "long_term": 98500.00,
  "confidence": 0.72,
  "reasoning": "Short-term (7d): Current price shows slight bearish momentum (-1.36% over 7 days) but bullish market sentiment and positive ETF news suggest a quick recovery. Moderate volatility (3.45%) allows for a 2% upward adjustment to $91,500. Medium-term (30d): With decreasing inflation, stable GDP growth, and institutional interest from ETF approval, we expect a 5.5% increase to $94,500 as market confidence builds. Long-term (90d): Despite high interest rates, the combination of decreasing inflation, positive regulatory developments, and institutional adoption should drive a 10% increase to $98,500. The widening confidence interval reflects increased uncertainty over longer timeframes."
}
```

---

## Example 2: Ethereum (ETH) Prediction

### Input Data

**Cryptocurrency:** Ethereum (ETH)  
**Current Price:** $2,949.17  
**Price Change (7 days):** -2.85%  
**Price Change (30 days):** 8.12%  
**Volatility:** 4.2%  
**Trend:** Bearish (short-term), Bullish (long-term)

### Prompt Excerpt (Key Sections)

```
=== CRYPTOCURRENCY DATA ===
Current Price: $2,949.17
Price Change (7 days): -2.85%
Price Change (30 days): 8.12%
Average Volume (30 days): $12,000,000,000
Volatility: 4.20%

Recent Price History (last 10 days):
  Day 1: $3,045.00
  Day 2: $3,120.00
  Day 3: $3,080.00
  Day 4: $3,000.00
  Day 5: $2,980.00
  Day 6: $2,950.00
  Day 7: $2,920.00
  Day 8: $2,940.00
  Day 9: $2,955.00
  Day 10: $2,949.17

=== MULTI-EXCHANGE CURRENT DATA ===
Current prices across different exchanges:
  CoinGecko: $2,949.17 (-2.85%)
  Binance: $2,950.00 (-2.84%)
  Average: $2,949.59 (Range: $2,949.17 - $2,950.00)

Current Trend Analysis:
- Recent 3-day trend: -0.15%
- 7-day momentum: -2.85%
- Moving Average trend: BEARISH
- Volatility: 4.20% (higher volatility = wider prediction ranges)
```

### Example Response

```json
{
  "short_term": 3020.00,
  "medium_term": 3150.00,
  "long_term": 3320.00,
  "confidence": 0.68,
  "reasoning": "Short-term (7d): Recent bearish momentum (-2.85%) suggests continued downward pressure, but technical support around $3,000 and positive market sentiment indicate a potential bounce to $3,020. Medium-term (30d): With improving macro conditions and decreasing inflation, we expect recovery to $3,150 as risk-on sentiment returns. Long-term (90d): Strong fundamentals, institutional adoption, and positive regulatory environment should drive ETH to $3,320, representing a 12.5% increase from current levels."
}
```

---

## Example 3: Dogecoin (DOGE) Prediction

### Input Data

**Cryptocurrency:** Dogecoin (DOGE)  
**Current Price:** $0.11  
**Price Change (7 days):** -5.23%  
**Price Change (30 days):** -12.45%  
**Volatility:** 8.5% (high volatility)  
**Trend:** Bearish

### Prompt Excerpt

```
=== CRYPTOCURRENCY DATA ===
Current Price: $0.11
Price Change (7 days): -5.23%
Price Change (30 days): -12.45%
Average Volume (30 days): $500,000,000
Volatility: 8.50%

Current Trend Analysis:
- Recent 3-day trend: -2.10%
- 7-day momentum: -5.23%
- Moving Average trend: BEARISH
- Volatility: 8.50% (higher volatility = wider prediction ranges)
```

### Example Response

```json
{
  "short_term": 0.105,
  "medium_term": 0.115,
  "long_term": 0.13,
  "confidence": 0.65,
  "reasoning": "Short-term (7d): Continued bearish momentum suggests a further decline to $0.105, reflecting the current negative trend and high volatility. Medium-term (30d): Despite short-term weakness, improving market sentiment and potential recovery in risk assets should lift DOGE to $0.115. Long-term (90d): With broader crypto market recovery and potential positive developments, DOGE could reach $0.13, representing an 18% increase from current levels, though high volatility means wider confidence intervals."
}
```

---

## Response Processing

### Step 1: Extract JSON

The backend extracts JSON from the response:

```python
content = response.choices[0].message.content.strip()
json_start = content.find('{')
json_end = content.rfind('}') + 1
json_str = content[json_start:json_end]
prediction_data = json.loads(json_str)
```

### Step 2: Validate Predictions

The system validates that predictions are different:

```python
short_term_raw = float(prediction_data.get('short_term', current_price))
medium_term_raw = float(prediction_data.get('medium_term', current_price))
long_term_raw = float(prediction_data.get('long_term', current_price))

# Check if predictions are too similar (within 0.5%)
min_required_diff = current_price * 0.005
all_too_close = (
    abs(short_term_raw - medium_term_raw) < min_required_diff or
    abs(medium_term_raw - long_term_raw) < min_required_diff
)
```

### Step 3: Apply Adjustments (if needed)

If predictions are too similar, the system uses trend-based calculations or adjusts values to ensure minimum differences.

### Step 4: Return Final Predictions

```python
return Predictions(
    short_term=short_term,
    medium_term=medium_term,
    long_term=long_term,
    confidence=min(1.0, max(0.0, float(prediction_data.get('confidence', 0.7))))
)
```

---

## Error Handling

### Case 1: Invalid JSON Response

**Response:**
```
Here's my analysis:
{
  "short_term": 91500,
  "medium_term": 94500,
  ...
}
```

**Handling:** System extracts JSON between `{` and `}`.

### Case 2: Identical Predictions

**Response:**
```json
{
  "short_term": 89574.88,
  "medium_term": 89574.88,
  "long_term": 89574.88,
  "confidence": 0.7
}
```

**Handling:** System detects identical values and uses trend-based calculations instead.

### Case 3: API Error

**Error:**
```json
{
  "error": {
    "message": "Rate limit exceeded",
    "type": "rate_limit_error"
  }
}
```

**Handling:** System falls back to ML model (Linear Regression).

---

## Token Usage

### Typical Request
- **Prompt Tokens:** ~600-700 tokens
- **Completion Tokens:** ~150-200 tokens
- **Total Tokens:** ~750-900 tokens per prediction

### Cost Estimation (gpt-4o-mini)
- Input: $0.15 per 1M tokens
- Output: $0.60 per 1M tokens
- **Cost per prediction:** ~$0.0005 - $0.0007

---

## Best Practices

1. **Always validate predictions are different** - Minimum 0.5% difference required
2. **Handle JSON parsing errors** - Extract JSON even if wrapped in text
3. **Fallback mechanisms** - Use trend-based or ML predictions if OpenAI fails
4. **Rate limiting** - Implement retry logic with exponential backoff
5. **Error logging** - Log all API errors for debugging

---

## Testing

To test the OpenAI integration:

```python
# Example test
predictions = await prediction_service.predict(
    crypto_id="crypto_btc",
    historical_data=historical_data,
    detail=crypto_detail,
    macro_context=macro_context
)

assert predictions.short_term != predictions.medium_term
assert predictions.medium_term != predictions.long_term
assert 0.0 <= predictions.confidence <= 1.0
```

---

## Notes

- The prompt is dynamically generated based on actual cryptocurrency data
- Multi-source data section only appears if data from multiple exchanges is available
- Macroeconomic context section only appears if macro data is fetched
- The system message emphasizes the requirement for different predictions
- Temperature of 0.7 provides variation while maintaining consistency

---

## References

- OpenAI API Documentation: https://platform.openai.com/docs/api-reference
- Model: gpt-4o-mini
- Implementation: `backend/services/prediction_service.py`
