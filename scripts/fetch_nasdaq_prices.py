#!/usr/bin/env python3
"""
Standalone script to fetch NASDAQ prices and compute return scores.

Usage:
    python scripts/fetch_nasdaq_prices.py                 # Fetch all
    python scripts/fetch_nasdaq_prices.py --limit 5       # Test with 5 tickers
    python scripts/fetch_nasdaq_prices.py --force          # Re-fetch (ignore cache)
    python scripts/fetch_nasdaq_prices.py --dry-run        # Discover only
"""

import sys
from pathlib import Path

# Add project root to path for src imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import argparse
from src.data_sources.nasdaq_prices import NASDAQPriceFetcher


def main():
    parser = argparse.ArgumentParser(
        description="Fetch NASDAQ stock prices for Apr 15 2025 and Apr 14 2026"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Limit to N tickers (0 = all, default: 0)"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Ignore cache, re-fetch all prices"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Discover tickers only, don't fetch prices"
    )

    args = parser.parse_args()

    fetcher = NASDAQPriceFetcher(limit=args.limit or None, force=args.force)
    fetcher.run(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
