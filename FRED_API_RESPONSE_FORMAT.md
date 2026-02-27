# FRED API Response Format Documentation

This document shows the actual response format from the FRED API and how it's parsed in our system.

## FRED API Endpoint

**Base URL:** `https://api.stlouisfed.org/fred`

**Endpoint:** `/series/observations`

**Documentation:** https://fred.stlouisfed.org/docs/api/fred/

---

## Request Example

```bash
GET https://api.stlouisfed.org/fred/series/observations?series_id=FEDFUNDS&api_key=YOUR_API_KEY&file_type=json&limit=2&sort_order=desc
```

**Parameters:**
- `series_id`: The FRED series ID (e.g., `FEDFUNDS`, `GDPC1`, `CPIAUCSL`, `UNRATE`)
- `api_key`: Your FRED API key
- `file_type`: `json` (default)
- `limit`: Number of observations to return (default: all)
- `sort_order`: `desc` (most recent first) or `asc` (oldest first)

---

## Response Format

### Successful Response (200 OK)

```json
{
  "realtime_start": "2024-01-20",
  "realtime_end": "2024-01-20",
  "observation_start": "1954-07-01",
  "observation_end": "2024-01-20",
  "units": "lin",
  "output_type": 1,
  "file_type": "json",
  "order_by": "observation_date",
  "sort_order": "desc",
  "count": 2,
  "offset": 0,
  "limit": 2,
  "observations": [
    {
      "realtime_start": "2024-01-20",
      "realtime_end": "2024-01-20",
      "date": "2024-01-17",
      "value": "5.33"
    },
    {
      "realtime_start": "2024-01-20",
      "realtime_end": "2024-01-20",
      "date": "2024-01-10",
      "value": "5.33"
    }
  ]
}
```

### Key Response Fields

- **`observations`**: Array of observation objects
- **`date`**: Date in `YYYY-MM-DD` format
- **`value`**: String value (can be a number or "." for missing data)
- **`realtime_start`** / **`realtime_end`**: Real-time period for the data

### Important Notes

1. **Value Format**: The `value` field is always a **string**, not a number
2. **Missing Data**: FRED returns `"."` (period character) for missing values
3. **Date Format**: Dates are in `YYYY-MM-DD` format
4. **Sorting**: With `sort_order=desc`, the most recent observation is first

---

## Example Responses by Series

### 1. Federal Funds Rate (FEDFUNDS)

**Request:**
```
GET /series/observations?series_id=FEDFUNDS&api_key=XXX&limit=2&sort_order=desc
```

**Response:**
```json
{
  "observations": [
    {
      "realtime_start": "2024-01-20",
      "realtime_end": "2024-01-20",
      "date": "2024-01-17",
      "value": "5.33"
    },
    {
      "realtime_start": "2024-01-20",
      "realtime_end": "2024-01-20",
      "date": "2024-01-10",
      "value": "5.33"
    }
  ]
}
```

**Parsed Result:**
- Current Rate: 5.33%
- Previous Rate: 5.33%
- Change: 0.00
- Trend: stable

---

### 2. Real GDP (GDPC1)

**Request:**
```
GET /series/observations?series_id=GDPC1&api_key=XXX&limit=2&sort_order=desc
```

**Response:**
```json
{
  "observations": [
    {
      "realtime_start": "2024-01-20",
      "realtime_end": "2024-01-20",
      "date": "2023-10-01",
      "value": "22677.4"
    },
    {
      "realtime_start": "2024-01-20",
      "realtime_end": "2024-01-20",
      "date": "2023-07-01",
      "value": "22555.0"
    }
  ]
}
```

**Parsed Result:**
- Current GDP: 22677.4 (billions of chained 2017 dollars)
- Previous GDP: 22555.0
- QoQ Growth: ((22677.4 - 22555.0) / 22555.0) * 100 = 0.54%
- Annualized Growth: 0.54% * 4 = 2.16%

---

### 3. Consumer Price Index (CPIAUCSL)

**Request:**
```
GET /series/observations?series_id=CPIAUCSL&api_key=XXX&limit=13&sort_order=desc
```

**Response:**
```json
{
  "observations": [
    {
      "date": "2023-12-01",
      "value": "307.671"
    },
    {
      "date": "2023-11-01",
      "value": "307.051"
    },
    {
      "date": "2022-12-01",
      "value": "296.808"
    }
  ]
}
```

**Parsed Result:**
- Current CPI: 307.671 (December 2023)
- Year Ago CPI: 296.808 (December 2022)
- YoY Inflation: ((307.671 - 296.808) / 296.808) * 100 = 3.66%

---

### 4. Unemployment Rate (UNRATE)

**Request:**
```
GET /series/observations?series_id=UNRATE&api_key=XXX&limit=2&sort_order=desc
```

**Response:**
```json
{
  "observations": [
    {
      "date": "2023-12-01",
      "value": "3.7"
    },
    {
      "date": "2023-11-01",
      "value": "3.7"
    }
  ]
}
```

**Parsed Result:**
- Current Rate: 3.7%
- Previous Rate: 3.7%
- Change: 0.0
- Trend: stable

---

## Error Responses

### 400 Bad Request

```json
{
  "error_code": 400,
  "error_message": "Bad Request.  The value for variable 'series_id' is missing."
}
```

### 403 Forbidden (Invalid API Key)

```json
{
  "error_code": 403,
  "error_message": "Forbidden.  Invalid API Key."
}
```

### 429 Too Many Requests

```json
{
  "error_code": 429,
  "error_message": "Too Many Requests.  Rate limit exceeded."
}
```

---

## Data Parsing Logic

### Step 1: Check for Missing Data

```python
latest_value_str = latest.get('value', '')

# FRED returns "." for missing values
if not latest_value_str or latest_value_str == '.':
    return None  # Skip this observation
```

### Step 2: Convert to Float

```python
try:
    current_value = float(latest_value_str)
except (ValueError, TypeError):
    return None  # Invalid value
```

### Step 3: Calculate Trends

```python
# For interest rates: Compare current vs previous
if len(observations) >= 2:
    previous_value = float(observations[1].get('value'))
    change = current_value - previous_value
    
    if abs(change) < 0.01:
        trend = "stable"
    elif change > 0:
        trend = "increasing"
    else:
        trend = "decreasing"
```

### Step 4: Calculate Growth Rates

**Year-over-Year (YoY) Inflation:**
```python
current = float(observations[0].get('value'))
year_ago = float(observations[12].get('value'))  # 12 months ago
yoy_rate = ((current - year_ago) / year_ago) * 100
```

**Quarter-over-Quarter (QoQ) GDP Growth:**
```python
current = float(observations[0].get('value'))
previous = float(observations[1].get('value'))
qoq_growth = ((current - previous) / previous) * 100
annualized = qoq_growth * 4
```

---

## Validation Checklist

When testing FRED API integration, verify:

- [ ] API key is correctly loaded from `.env`
- [ ] Response status is 200
- [ ] `observations` array exists and is not empty
- [ ] `value` field is not `"."` (missing data)
- [ ] `value` can be converted to float
- [ ] `date` field is in correct format (YYYY-MM-DD)
- [ ] Trend calculation works correctly
- [ ] Growth calculations (YoY, QoQ) work correctly
- [ ] Error handling works for 400, 403, 429 status codes

---

## Debugging

The service now includes comprehensive logging:

```
📊 FRED API Response for FEDFUNDS:
   Response keys: ['realtime_start', 'realtime_end', 'observations', ...]
   Latest value: 5.33 (date: 2024-01-17)
   Previous value: 5.33 (change: 0.000, trend: stable)
✅ Fetched Federal Funds Rate from FRED: 5.33%
```

If you see errors, check:
1. API key is valid and in `.env` file
2. Network connectivity
3. FRED API status (check their status page)
4. Rate limits (free tier has limits)

---

## Series IDs Reference

| Indicator | Series ID | Description |
|-----------|-----------|-------------|
| Federal Funds Rate | `FEDFUNDS` | Effective Federal Funds Rate |
| Real GDP | `GDPC1` | Real Gross Domestic Product (chained 2017 dollars) |
| CPI (Inflation) | `CPIAUCSL` | Consumer Price Index for All Urban Consumers |
| Unemployment | `UNRATE` | Unemployment Rate |
| GDP (Nominal) | `GDP` | Gross Domestic Product (nominal) |

---

## Testing

To test the FRED API integration:

1. **Check API Key:**
   ```bash
   # In backend directory
   python -c "from dotenv import load_dotenv; import os; load_dotenv(); print('Key found' if os.getenv('FRED_API_KEY') else 'Key missing')"
   ```

2. **Test API Call:**
   ```bash
   curl "https://api.stlouisfed.org/fred/series/observations?series_id=FEDFUNDS&api_key=YOUR_KEY&file_type=json&limit=2&sort_order=desc"
   ```

3. **Check Backend Logs:**
   When you request predictions, you should see:
   ```
   📊 FRED API Response for FEDFUNDS:
      Response keys: [...]
      Latest value: 5.33 (date: 2024-01-17)
   ✅ Fetched Federal Funds Rate from FRED: 5.33%
   ```

---

## Common Issues

### Issue 1: "Value is '.' (no data)"

**Cause:** The latest observation date might not have data yet (e.g., future dates, data not yet published)

**Solution:** The code handles this by returning `None` and falling back to approximate values

### Issue 2: "Error parsing value"

**Cause:** Unexpected value format or type

**Solution:** Added try-catch blocks to handle parsing errors gracefully

### Issue 3: "403 Forbidden"

**Cause:** Invalid or missing API key

**Solution:** Verify `FRED_API_KEY` is set correctly in `.env` file

### Issue 4: "429 Rate Limit"

**Cause:** Too many requests to FRED API

**Solution:** Implement rate limiting or caching

---

## References

- FRED API Documentation: https://fred.stlouisfed.org/docs/api/fred/
- Series Search: https://fred.stlouisfed.org/docs/api/fred/series_search.html
- Get API Key: https://fred.stlouisfed.org/docs/api/api_key.html
