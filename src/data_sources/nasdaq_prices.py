import re
import time
from typing import TypedDict, Optional, Dict, Any, List
from datetime import datetime
from src.data_sources.cala import CALADataSource
from src.cache import PriceCache
from src.config import RESULTS_DIR


class PriceRecord(TypedDict):
    """Data contract for a cached stock price record."""
    ticker: str
    date: str
    price: Optional[float]
    fetched_at: str
    source: str
    raw_response: str
    error: Optional[str]


def _extract_price(text: str) -> Optional[float]:
    """Extract numeric price from CALA LLM response text.

    Prefers $-prefixed matches. Falls back to any numeric pattern.

    Args:
        text: LLM response text

    Returns:
        Extracted price or None if not found
    """
    if not text:
        return None

    # Try dollar-sign-prefixed match first (most reliable)
    match = re.search(r'\$\s*(\d{1,6}(?:\.\d{1,4})?)', text)
    if match:
        try:
            return float(match.group(1))
        except ValueError:
            pass

    # Fallback: any price-like number pattern
    # Look for patterns like "123.45" or "123"
    matches = re.findall(r'\b(\d{1,6}(?:\.\d{1,4})?)\b', text)
    if matches:
        try:
            # Return the first match (often closest to ticker mention)
            return float(matches[0])
        except ValueError:
            pass

    return None


def _extract_tickers(text: str) -> List[str]:
    """Extract ticker symbols from text.

    Matches 1-5 uppercase letters as ticker symbols.

    Args:
        text: Text to search

    Returns:
        List of unique ticker symbols
    """
    matches = re.findall(r'\b([A-Z]{1,5})\b', text)
    # Filter out common words (the, for, and, etc.)
    common_words = {'THE', 'FOR', 'AND', 'BUT', 'ARE', 'WAS', 'HAS', 'HER', 'HIS', 'ONE', 'TWO'}
    tickers = [m for m in matches if m not in common_words and len(m) >= 1]
    return list(set(tickers))  # Unique


class NASDAQDiscovery:
    """Discover NASDAQ-listed companies via CALA API."""

    def __init__(self):
        self.cala = CALADataSource()

    def discover(self) -> List[str]:
        """Fetch list of all NASDAQ ticker symbols.

        Uses two strategies:
        1. Natural language search
        2. Structured query on exchange field

        Union of both for maximum coverage.

        Returns:
            List of unique ticker symbols
        """
        tickers = set()

        # Strategy 1: Natural language search
        try:
            result = self.cala.knowledge_search(
                "List all NASDAQ stock ticker symbols"
            )
            answer = result.get("answer", "") or result.get("response", "")
            discovered = _extract_tickers(answer)
            tickers.update(discovered)
            print(f"[Discovery] Found {len(discovered)} tickers via knowledge_search")
        except Exception as e:
            print(f"[Discovery] knowledge_search failed: {e}")

        # Strategy 2: Structured query on exchange
        try:
            result = self.cala.knowledge_query("companies.exchange=NASDAQ")
            if isinstance(result.get("results"), list):
                for entity in result["results"]:
                    if isinstance(entity, dict) and "ticker" in entity:
                        tickers.add(entity["ticker"])
            print(f"[Discovery] Found {len([t for t in tickers if t not in tickers or True])} tickers via knowledge_query")
        except Exception as e:
            print(f"[Discovery] knowledge_query failed: {e}")

        return sorted(list(tickers))


class PriceFetcher:
    """Fetch stock prices from CALA API with caching."""

    def __init__(self, rate_limit_ms: float = 100):
        self.cala = CALADataSource()
        self.rate_limit_ms = rate_limit_ms
        self.last_api_call = 0

    def fetch(self, ticker: str, date: str) -> PriceRecord:
        """Fetch stock price for a ticker on a specific date.

        Checks cache first; on miss, queries CALA and caches the result.

        Args:
            ticker: Stock ticker symbol
            date: Date in YYYY-MM-DD format

        Returns:
            PriceRecord with price (or None on error)
        """
        # Check cache first
        cached = PriceCache.get(ticker, date)
        if cached:
            return cached

        # Apply rate limit
        elapsed = (time.time() - self.last_api_call) * 1000
        if elapsed < self.rate_limit_ms:
            time.sleep((self.rate_limit_ms - elapsed) / 1000)
        self.last_api_call = time.time()

        # Query CALA
        query = f"What was the closing stock price of {ticker} on {date}?"
        try:
            result = self.cala.knowledge_search(query)
            answer = result.get("answer", "") or result.get("response", "")
            price = _extract_price(answer)
            error = None if price is not None else "no_price_found"
        except Exception as e:
            answer = str(e)
            price = None
            error = str(e)

        # Build record
        record: PriceRecord = {
            "ticker": ticker,
            "date": date,
            "price": price,
            "fetched_at": datetime.utcnow().isoformat(),
            "source": "cala_knowledge_search",
            "raw_response": answer,
            "error": error
        }

        # Save to cache
        PriceCache.save(record)

        return record


class NASDAQPriceFetcher:
    """Orchestrator for fetching all NASDAQ prices and computing scores."""

    BASE_DATE = "2025-04-15"
    TARGET_DATE = "2026-04-14"

    def __init__(self, limit: Optional[int] = None, force: bool = False):
        """
        Args:
            limit: Limit to first N tickers (None = all)
            force: Ignore cache, re-fetch all prices
        """
        self.limit = limit
        self.force = force
        self.discovery = NASDAQDiscovery()
        self.fetcher = PriceFetcher()

    def run(self, dry_run: bool = False) -> None:
        """Fetch prices and compute scores.

        Args:
            dry_run: Discover tickers only, skip price fetching
        """
        print("\n[NASDAQ Price Fetcher]")

        # Discover tickers
        print("Discovering NASDAQ tickers...")
        tickers = self.discovery.discover()
        if self.limit:
            tickers = tickers[:self.limit]
        print(f"Found {len(tickers)} tickers to process")

        if dry_run:
            print(f"[DRY RUN] Skipping price fetch. Sample: {tickers[:5]}")
            return

        # Fetch prices
        scores = {}
        print(f"\nFetching prices for {len(tickers)} tickers on {self.BASE_DATE} and {self.TARGET_DATE}...")

        for i, ticker in enumerate(tickers):
            if (i + 1) % 50 == 0:
                print(f"  [{i + 1}/{len(tickers)}] Processing {ticker}...")

            # Fetch base price
            if self.force or not PriceCache.exists(ticker, self.BASE_DATE):
                base_record = self.fetcher.fetch(ticker, self.BASE_DATE)
            else:
                base_record = PriceCache.get(ticker, self.BASE_DATE)

            # Fetch target price
            if self.force or not PriceCache.exists(ticker, self.TARGET_DATE):
                target_record = self.fetcher.fetch(ticker, self.TARGET_DATE)
            else:
                target_record = PriceCache.get(ticker, self.TARGET_DATE)

            # Compute score
            base_price = base_record.get("price")
            target_price = target_record.get("price")

            score_data: Dict[str, Any] = {
                "price_2025": base_price,
                "price_2026": target_price,
                "score": None,
                "cached_2025": not self.force and PriceCache.exists(ticker, self.BASE_DATE),
                "cached_2026": not self.force and PriceCache.exists(ticker, self.TARGET_DATE),
            }

            if base_price is not None and target_price is not None:
                try:
                    score_data["score"] = target_price / base_price
                except ZeroDivisionError:
                    score_data["score"] = None

            if base_record.get("error"):
                score_data["error"] = base_record["error"]
            if target_record.get("error"):
                if "error" not in score_data:
                    score_data["error"] = target_record["error"]

            scores[ticker] = score_data

        # Write results
        output = {
            "generated_at": datetime.utcnow().isoformat(),
            "base_date": self.BASE_DATE,
            "target_date": self.TARGET_DATE,
            "total_tickers": len(tickers),
            "priced_tickers": sum(1 for s in scores.values() if s["score"] is not None),
            "scores": scores
        }

        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        results_file = RESULTS_DIR / "nasdaq_scores.json"

        import json
        with open(results_file, "w") as f:
            json.dump(output, f, indent=2)

        print(f"\n✓ Results saved to {results_file}")
        print(f"  Total tickers: {len(tickers)}")
        print(f"  Priced tickers: {output['priced_tickers']}")
        print(f"  Success rate: {100 * output['priced_tickers'] / len(tickers):.1f}%")
