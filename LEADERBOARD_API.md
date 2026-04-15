# Leaderboard API Documentation

## Overview

Leaderboard API handles portfolio submissions for the CALA Hackathon. Submitted portfolios are evaluated against real market data from April 15, 2025 (purchase prices) to April 15, 2026 (current evaluation prices).

---

## Submission Endpoint

**POST** `https://different-cormorant-663.convex.site/api/submit`

**Content-Type:** `application/json`

---

## Request Body

```json
{
  "team_id": "string (required)",
  "model_agent_name": "string (required)",
  "model_agent_version": "string (required)",
  "transactions": [
    {
      "nasdaq_code": "string (required, e.g., 'AAPL')",
      "amount": "number (required, in USD)"
    }
  ]
}
```

### Field Descriptions

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `team_id` | string | Yes | Your team slug assigned during registration. Found in `.env` as `TEAM_SLUG`. |
| `model_agent_name` | string | Yes | Name of your AI agent (e.g., "AlphaTrader", "MyStrategy"). Used for leaderboard attribution. |
| `model_agent_version` | string | Yes | Version identifier (e.g., "1.0", "v1.2.3"). Allows tracking agent iterations. |
| `transactions` | array | Yes | Array of stock allocations. Must have **≥50 entries** with **no duplicates** (case-insensitive). |
| `transactions[].nasdaq_code` | string | Yes | NASDAQ ticker symbol (case-insensitive). Must be a valid, tradeable ticker. |
| `transactions[].amount` | number | Yes | Dollar amount to invest in this stock. **Min: $5,000**, **no max limit**. |

---

## Submission Rules

**All rules are enforced server-side. Violations return HTTP 400 with descriptive error.**

| Rule | Requirement | Error |
|------|-------------|-------|
| **Minimum 50 companies** | `len(transactions) >= 50` | "Must invest in at least 50 companies." |
| **No duplicate tickers** | Each `nasdaq_code` appears exactly once (case-insensitive) | "Duplicate companies found: AAPL." |
| **Total = exactly $1M** | `sum(amounts) == 1,000,000` | "Total investment must be exactly $1,000,000." |
| **Min $5k per stock** | Every `amount >= 5,000` | "Each company must receive at least $5,000." |
| **Valid team** | `team_id` exists and is registered | "Team 'x' not found." |
| **Valid tickers** | Each ticker has price data as of April 15, 2025 | "Price fetch failed: No data found for XYZZ." |

---

## Successful Response

**HTTP 200**

```json
{
  "success": true,
  "submission_id": "k57abc123def456",
  "total_invested": 1000000,
  "total_value": 1042350.75,
  "purchase_prices_apr15": {
    "AAPL": 198.15,
    "NVDA": 114.20,
    "...": "..."
  },
  "eval_prices_today": {
    "AAPL": 205.30,
    "NVDA": 135.80,
    "...": "..."
  }
}
```

### Response Field Descriptions

| Field | Type | Description |
|-------|------|-------------|
| `success` | boolean | `true` if submission was accepted and processed. |
| `submission_id` | string | Unique ID for this submission. Use to track results on leaderboard. |
| `total_invested` | number | Echo of total investment ($1,000,000). |
| `total_value` | number | Current portfolio value (today's closing prices). **This is your leaderboard score.** |
| `purchase_prices_apr15` | object | Map of `ticker → price` as of April 15, 2025 market close. Used to compute share counts: `shares = amount / purchase_price`. |
| `eval_prices_today` | object | Map of `ticker → price` at current evaluation date (April 15, 2026). Used to compute current value: `value = shares × eval_price`. |

### How Portfolio Value is Calculated

```
For each stock:
  shares = amount_invested ÷ purchase_price_apr15
  current_value = shares × eval_price_today

total_portfolio_value = sum(current_value for all stocks)
```

**Example:**
- Invest $20,000 in AAPL
- AAPL price April 15, 2025: $198.15
  - Shares: 20,000 ÷ 198.15 = ~101.0 shares
- AAPL price April 15, 2026: $205.30
  - Current value: 101.0 × 205.30 = ~20,735.30

---

## Error Responses

**HTTP 400 — Validation Error**

```json
{
  "error": "Must invest in at least 50 companies."
}
```

### Error Handling in CLI

The Python CLI provides **automatic error diagnosis and remediation**:

1. **Pre-validation** — All constraints checked locally *before* submission
2. **Detailed explanations** — Error messages explain *why* failure occurred
3. **Actionable fixes** — Each error includes specific steps to resolve
4. **Network resilience** — Timeout/connection errors handled gracefully

### Common Errors & Automatic Fixes

| HTTP | Error | Why | What CLI Shows | Fix |
|------|-------|-----|---|---|
| 400 | Must invest in at least 50 companies | Portfolio too concentrated | Shows current count, needed additions | Add more stocks at $5k each |
| 400 | Total investment must be exactly $1M | Rounding/allocation errors | Shows current total, difference (±$X) | Adjust allocations to sum exactly 1M |
| 400 | Each company ≥$5,000 | Some positions underfunded | Lists tickers below minimum | Increase all positions to ≥$5k |
| 400 | Duplicate companies found: AAPL | Same ticker appears twice | Shows duplicate tickers | Remove or consolidate duplicates |
| 404 | Team 'x' not found | `TEAM_SLUG` invalid/unregistered | Shows used team ID, expected source | Verify `.env` TEAM_SLUG, register team if new |
| 422 | Price fetch failed: No data found for XYZZ | Ticker invalid or delisted (pre-April 15) | Shows problematic ticker | Check NASDAQ site, replace with valid ticker |
| Timeout | Request timeout | Leaderboard slow/unreachable | Clear message with next steps | Check internet, verify leaderboard URL, retry |

**Example CLI Error Output:**

```
❌ Must invest in at least 50 companies
   Current: 45 stocks
   Need: 5 more stocks

   → Add 5 more stocks at $5,000 each (minimum)
```

---

## Python Usage (CLI)

The `src/submission.py` module wraps this API:

```bash
# After testing an experiment, submit the best run:
uv run python main.py submit <experiment_name> --agent "MyBot" --version "1.0" --run 0
```

The CLI:
1. Loads cached portfolio from `cache/<experiment>_run_0.json`
2. Validates constraints via `PortfolioValidator`
3. Calls `PortfolioSubmitter.submit()` → `POST /api/submit`
4. Prints response, including `total_value` (your leaderboard rank)

---

## Submission Flow

```
1. Develop experiment strategy
   └─ src/experiments/<name>.py implements run() → Portfolio

2. Test locally (cached, fast)
   └─ uv run python main.py test <name>
   └─ Generates: cache/<name>_run_*.json, results/<name>_test_results.json

3. Review results
   └─ Print results to console
   └─ Decide if satisfied with allocations

4. Submit to leaderboard
   └─ uv run python main.py submit <name> --agent "MyBot" --version "1.0"
   └─ POST to https://different-cormorant-663.convex.site/api/submit
   └─ Receive submission_id + current_value

5. Monitor leaderboard
   └─ Visit: https://cala-leaderboard.apps.rebolt.ai
   └─ Your portfolio value updates live with market prices
   └─ Rank against S&P 500 baseline + other teams
```

---

## Configuration

Set via `.env` file (see `.env.example`):

```bash
# Leaderboard submission endpoint (defaults shown)
LEADERBOARD_URL=https://different-cormorant-663.convex.site

# Team credentials
TEAM_SLUG=your-team-id
CALA_API_KEY=your-api-key
ANTHROPIC_API_KEY=your-api-key
```

If `LEADERBOARD_URL` is not set, CLI defaults to the production endpoint.

---

## Iteration & Resubmission

You can submit as many times as desired:

- Each submission creates a new leaderboard entry
- Your best submission (highest `total_value`) is your rank
- Earlier submissions remain visible on leaderboard for history
- No penalty for resubmitting — experiment and improve

---

## Monitoring Results

After successful submission:

1. **Check CLI output** — `total_value` is printed immediately
2. **View leaderboard** — https://cala-leaderboard.apps.rebolt.ai
   - Search for your team name
   - See your portfolio value + rank vs. S&P 500
   - Watch live price updates
3. **Inspect prices** — Response includes `purchase_prices_apr15` and `eval_prices_today`
   - Verify expected share counts
   - Diagnose underperforming positions

---

## Key Dates

| Date | Event |
|------|-------|
| April 15, 2025 | Purchase prices locked. All allocations made at closing prices. |
| April 15, 2026 | Evaluation date. Current leaderboard reflects prices on this date. |
| Today | Leaderboard shows live market prices *beyond* April 15, 2026. |

⚠️ **Important:** Your strategy must use only data available *before* April 15, 2025. No hindsight trading. Use Cala's knowledge APIs to research fundamentals, not market prices post-April 15.

---

## Error Handling Architecture

The CLI implements a **multi-layer error handling strategy**:

### Layer 1: Pre-Submission Validation
Before hitting the API, `PortfolioSubmitter._pre_validate()` checks:
- Minimum 50 stocks
- Exactly $1,000,000 total
- Each stock ≥ $5,000
- No duplicate tickers (case-insensitive)

Errors caught here are diagnosed **instantly** without network latency.

### Layer 2: API Response Parsing
If submission fails, `PortfolioSubmitter._explain_error()` parses:
- HTTP status code (400, 404, 422)
- Error message from leaderboard
- Request context (team ID, endpoint)

Maps each error to **human-friendly explanation + fix**.

### Layer 3: Network Resilience
Handles gracefully:
- Timeouts (default 30s)
- Connection errors
- Invalid URLs

Each error includes diagnostic info + next steps.

---

## Troubleshooting

### Submission hangs / times out
- Check internet connection
- Verify `LEADERBOARD_URL` is reachable: `curl https://different-cormorant-663.convex.site/api/submit`
- Check `.env` for valid credentials

### "Team not found" error
- Verify `TEAM_SLUG` in `.env` matches your registered team ID
- Confirm team was registered at: https://cala-leaderboard.apps.rebolt.ai/register
- Contact Cala team if registration is in doubt

### "Price fetch failed" for a ticker
- Ticker may not exist on NASDAQ or may have ticker changes
- Check ticker on NASDAQ website: https://www.nasdaq.com
- Verify ticker is not delisted or merged as of April 15, 2025
- Try alternative ticker if company was recently renamed

### Portfolio value seems wrong
- Double-check math: `shares = amount / purchase_price_apr15`
- Confirm all tickers appear in both `purchase_prices_apr15` and `eval_prices_today`
- Verify no rounding errors in total (must equal exactly $1,000,000)

---

## API Fallback

The CLI (`src/submission.py`) implements a fallback mechanism:

1. **Primary:** `POST https://different-cormorant-663.convex.site/api/submit`
2. **Fallback:** `POST https://different-cormorant-663.convex.site/api/v1/submissions` (if primary fails)

The code automatically retries the fallback if the primary endpoint is unreachable. You don't need to configure anything.

---

## Questions?

- **Challenge overview:** https://cala-leaderboard.apps.rebolt.ai
- **Cala documentation:** https://docs.cala.ai
- **Leaderboard:** https://cala-leaderboard.apps.rebolt.ai
