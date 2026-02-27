# NewsAPI Response Format Documentation

This document shows the actual response format from the NewsAPI and how it's parsed in our system.

## NewsAPI Endpoint

**Base URL:** `https://newsapi.org/v2`

**Endpoint:** `/everything`

**Documentation:** https://newsapi.org/docs

---

## Request Example

```bash
GET https://newsapi.org/v2/everything?q=cryptocurrency%20OR%20bitcoin&language=en&sortBy=publishedAt&pageSize=5&from=2024-01-15&apiKey=YOUR_API_KEY
```

**Parameters:**
- `q`: Search query (keywords, phrases, boolean operators)
- `language`: Language code (e.g., `en`, `jp`)
- `sortBy`: `publishedAt`, `relevancy`, or `popularity`
- `pageSize`: Number of articles (1-100, default: 20)
- `from`: Start date (YYYY-MM-DD format)
- `to`: End date (YYYY-MM-DD format)
- `apiKey`: Your NewsAPI key

---

## Response Format

### Successful Response (200 OK)

```json
{
  "status": "ok",
  "totalResults": 1234,
  "articles": [
    {
      "source": {
        "id": "techcrunch",
        "name": "TechCrunch"
      },
      "author": "John Doe",
      "title": "Bitcoin Surges Past $90,000 as Institutional Adoption Grows",
      "description": "Bitcoin reached new heights today as major institutions announced increased crypto holdings...",
      "url": "https://techcrunch.com/2024/01/20/bitcoin-surges",
      "urlToImage": "https://techcrunch.com/wp-content/uploads/2024/01/bitcoin.jpg",
      "publishedAt": "2024-01-20T10:30:00Z",
      "content": "Bitcoin reached new heights today as major institutions announced increased crypto holdings. The cryptocurrency market saw significant gains across the board..."
    },
    {
      "source": {
        "id": "reuters",
        "name": "Reuters"
      },
      "author": "Jane Smith",
      "title": "Federal Reserve Holds Interest Rates Steady",
      "description": "The Federal Reserve announced it will maintain current interest rates at 5.5%...",
      "url": "https://reuters.com/2024/01/20/fed-rates",
      "urlToImage": "https://reuters.com/wp-content/uploads/2024/01/fed.jpg",
      "publishedAt": "2024-01-20T09:15:00Z",
      "content": "The Federal Reserve announced it will maintain current interest rates at 5.5%, citing stable economic conditions..."
    }
  ]
}
```

### Key Response Fields

- **`status`**: Response status (`"ok"` for success)
- **`totalResults`**: Total number of articles matching the query
- **`articles`**: Array of article objects
  - **`source`**: Object with `id` and `name`
  - **`title`**: Article headline
  - **`description`**: Article summary/description
  - **`url`**: Full article URL
  - **`publishedAt`**: ISO 8601 date string (e.g., `"2024-01-20T10:30:00Z"`)
  - **`author`**: Author name (may be null)
  - **`content`**: Full article content (may be truncated)

---

## Example: Cryptocurrency News Query

### Request

```bash
GET https://newsapi.org/v2/everything?q=cryptocurrency%20OR%20bitcoin%20OR%20ethereum&language=en&sortBy=publishedAt&pageSize=5&from=2024-01-15&apiKey=YOUR_KEY
```

### Response

```json
{
  "status": "ok",
  "totalResults": 856,
  "articles": [
    {
      "source": {
        "id": "coindesk",
        "name": "CoinDesk"
      },
      "author": "CoinDesk Staff",
      "title": "Bitcoin ETF Approval Boosts Institutional Interest",
      "description": "The recent approval of Bitcoin ETFs has led to increased institutional investment in cryptocurrency markets.",
      "url": "https://www.coindesk.com/bitcoin-etf-approval",
      "urlToImage": "https://www.coindesk.com/image.jpg",
      "publishedAt": "2024-01-20T08:00:00Z",
      "content": "The recent approval of Bitcoin ETFs has led to increased institutional investment in cryptocurrency markets. Major financial institutions are now offering Bitcoin exposure to their clients..."
    },
    {
      "source": {
        "id": "reuters",
        "name": "Reuters"
      },
      "author": "Reuters Staff",
      "title": "Ethereum Price Drops Amid Regulatory Concerns",
      "description": "Ethereum prices fell today as regulators hinted at potential new cryptocurrency regulations.",
      "url": "https://www.reuters.com/ethereum-drop",
      "urlToImage": "https://www.reuters.com/image.jpg",
      "publishedAt": "2024-01-20T07:30:00Z",
      "content": "Ethereum prices fell today as regulators hinted at potential new cryptocurrency regulations. The decline comes amid broader market uncertainty..."
    }
  ]
}
```

### Parsed Result

**Article 1:**
- Title: "Bitcoin ETF Approval Boosts Institutional Interest"
- Source: "CoinDesk"
- Published: "2024-01-20T08:00:00Z"
- Sentiment: "positive" (keywords: "approval", "boosts")
- Relevance: "high" (contains "bitcoin")

**Article 2:**
- Title: "Ethereum Price Drops Amid Regulatory Concerns"
- Source: "Reuters"
- Published: "2024-01-20T07:30:00Z"
- Sentiment: "negative" (keywords: "drops", "concerns")
- Relevance: "high" (contains "ethereum")

---

## Example: Federal Reserve News Query

### Request

```bash
GET https://newsapi.org/v2/everything?q=federal%20reserve%20OR%20interest%20rates&language=en&sortBy=publishedAt&pageSize=5&from=2024-01-15&apiKey=YOUR_KEY
```

### Response

```json
{
  "status": "ok",
  "totalResults": 234,
  "articles": [
    {
      "source": {
        "id": "bloomberg",
        "name": "Bloomberg"
      },
      "author": "Bloomberg News",
      "title": "Fed Holds Rates Steady at 5.5%",
      "description": "The Federal Reserve kept interest rates unchanged at 5.5% in its latest meeting.",
      "url": "https://www.bloomberg.com/fed-rates",
      "publishedAt": "2024-01-19T14:00:00Z",
      "content": "The Federal Reserve kept interest rates unchanged at 5.5% in its latest meeting, signaling confidence in current economic conditions..."
    }
  ]
}
```

---

## Error Responses

### 401 Unauthorized (Invalid API Key)

```json
{
  "status": "error",
  "code": "apiKeyInvalid",
  "message": "Your API key is invalid or incorrect. Check your key, or go to https://newsapi.org to create a free API key."
}
```

### 429 Too Many Requests

```json
{
  "status": "error",
  "code": "rateLimited",
  "message": "You have made too many requests recently. Developer accounts are limited to 100 requests over a 24 hour period (50 requests available every 12 hours). Please upgrade to a paid plan if you need more requests."
}
```

### 400 Bad Request

```json
{
  "status": "error",
  "code": "parametersMissing",
  "message": "Required parameters are missing, the scope of your search is too broad. Please set any of the following required parameters and try again: sources, domains, qInTitle, q."
}
```

---

## Data Parsing Logic

### Step 1: Extract Articles

```python
data = response.json()
articles = data.get('articles', [])
```

### Step 2: Filter Valid Articles

```python
# Skip articles without title or removed articles
if not article.get('title') or article.get('title') == '[Removed]':
    continue
```

### Step 3: Sentiment Analysis

```python
title_lower = article.get('title', '').lower()
description_lower = article.get('description', '').lower()
combined_text = f"{title_lower} {description_lower}"

sentiment = "neutral"
positive_words = ['surge', 'rally', 'gain', 'bull', 'up', 'rise', 'soar', 'boost']
negative_words = ['crash', 'drop', 'fall', 'bear', 'down', 'loss', 'plunge', 'decline']

if any(word in combined_text for word in positive_words):
    sentiment = "positive"
elif any(word in combined_text for word in negative_words):
    sentiment = "negative"
```

### Step 4: Determine Relevance

```python
relevance = "medium"
crypto_keywords = ['crypto', 'bitcoin', 'ethereum', 'blockchain', 'btc', 'eth']
if any(keyword in combined_text for keyword in crypto_keywords):
    relevance = "high"
```

### Step 5: Create FinancialNews Object

```python
FinancialNews(
    title=article.get('title', 'No title'),
    source=article.get('source', {}).get('name', 'Unknown'),
    published_at=article.get('publishedAt', datetime.utcnow().isoformat()),
    relevance=relevance,
    sentiment=sentiment,
    summary=article.get('description', '')[:200]
)
```

---

## Multiple Query Strategy

The service fetches news from multiple queries in parallel:

1. **Cryptocurrency News**: `"cryptocurrency OR bitcoin OR ethereum"`
2. **Crypto Market**: `"crypto market OR blockchain"`
3. **Federal Reserve**: `"federal reserve OR interest rates"`
4. **Economic Policy**: `"inflation OR economic policy"`

This ensures comprehensive coverage of relevant financial news.

---

## Sentiment Analysis Keywords

### Positive Sentiment
- surge, rally, gain, bull, up, rise, soar, boost
- approval, adoption, growth, profit
- success, milestone, breakthrough

### Negative Sentiment
- crash, drop, fall, bear, down, loss
- plunge, decline, ban, regulation
- warning, risk, concern, uncertainty

### Neutral Sentiment
- Default when no positive/negative keywords found

---

## Relevance Scoring

### High Relevance
Articles containing:
- `crypto`, `bitcoin`, `ethereum`, `blockchain`
- `btc`, `eth`, `digital currency`
- `cryptocurrency`, `crypto market`

### Medium Relevance
All other financial/economic news

---

## Rate Limits

### Free Tier
- **100 requests per day**
- **50 requests every 12 hours**
- Limited to development use

### Business Tier
- **250 requests per day**
- Commercial use allowed
- More reliable service

**Note:** The service makes 4 parallel queries per prediction request, so each prediction uses 4 API calls.

---

## Validation Checklist

When testing NewsAPI integration, verify:

- [ ] API key is correctly loaded from `.env`
- [ ] Response status is `"ok"`
- [ ] `articles` array exists and is not empty
- [ ] Articles have valid `title` and `publishedAt` fields
- [ ] Sentiment analysis works correctly
- [ ] Relevance scoring works correctly
- [ ] Duplicate articles are removed
- [ ] Error handling works for 401, 429 status codes

---

## Debugging

The service includes comprehensive logging:

```
📰 NewsAPI Response:
   Response keys: ['status', 'totalResults', 'articles']
   Total results: 856
   First article: Bitcoin ETF Approval Boosts Institutional Interest...
📰 Fetched 15 unique news articles from NewsAPI
✅ Fetched 10 financial news items
```

If you see errors, check:
1. API key is valid and in `.env` file
2. Rate limits not exceeded
3. Network connectivity
4. Query parameters are valid

---

## Example Usage in Prompt

The fetched news is included in the OpenAI prompt like this:

```
=== MACROECONOMIC CONTEXT ===

Recent Financial News (Top 5):
  📈 Bitcoin ETF approval boosts institutional interest (CoinDesk)
  ➡️ Global inflation concerns ease slightly (Financial Times)
  📈 Tech stocks rally, signaling risk-on sentiment (Bloomberg)
  📉 Regulatory uncertainty looms over crypto market (Reuters)
  📉 Central banks hint at prolonged high interest rates (Wall Street Journal)
```

---

## References

- NewsAPI Documentation: https://newsapi.org/docs
- Get API Key: https://newsapi.org/register
- API Endpoints: https://newsapi.org/docs/endpoints
- Search Parameters: https://newsapi.org/docs/endpoints/everything
