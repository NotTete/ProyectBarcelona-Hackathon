import requests
from typing import Dict, Any
from collections import Counter
from src.config import LEADERBOARD_URL, TEAM_SLUG, TOTAL_BUDGET, MIN_STOCKS, MIN_PER_STOCK
from src.experiments.base import Portfolio


class SubmissionError(Exception):
    """Base exception for submission errors with diagnostics."""
    pass


class PortfolioSubmitter:
    """Submit portfolios to the leaderboard with comprehensive error handling."""

    def __init__(self, leaderboard_url: str = LEADERBOARD_URL, team_slug: str = TEAM_SLUG):
        self.leaderboard_url = leaderboard_url
        self.team_slug = team_slug

    def _pre_validate(self, portfolio: Portfolio, transactions: list) -> None:
        """Pre-submission validation with detailed diagnostics.

        Args:
            portfolio: Portfolio to validate
            transactions: Transaction list to check

        Raises:
            SubmissionError: With diagnostic information
        """
        num_stocks = len(transactions)
        total = sum(t["amount"] for t in transactions)
        tickers = [t["nasdaq_code"] for t in transactions]

        # Check minimum stocks
        if num_stocks < MIN_STOCKS:
            raise SubmissionError(
                f"❌ Must invest in at least {MIN_STOCKS} companies\n"
                f"   Current: {num_stocks} stocks\n"
                f"   Need: {MIN_STOCKS - num_stocks} more stocks\n"
                f"\n   → Add {MIN_STOCKS - num_stocks} more stocks at $5,000 each (minimum)"
            )

        # Check duplicates
        ticker_counts = Counter(t.upper() for t in tickers)
        duplicates = [t for t, count in ticker_counts.items() if count > 1]
        if duplicates:
            dup_str = ", ".join(duplicates)
            raise SubmissionError(
                f"❌ Duplicate companies found: {dup_str}\n"
                f"   Each ticker must appear exactly once (case-insensitive)\n"
                f"\n   → Remove or consolidate duplicate entries"
            )

        # Check total
        if abs(total - TOTAL_BUDGET) > 0.01:  # Allow $0.01 rounding
            diff = TOTAL_BUDGET - total
            raise SubmissionError(
                f"❌ Total investment must be exactly ${TOTAL_BUDGET:,.0f}\n"
                f"   Current: ${total:,.2f}\n"
                f"   Difference: ${diff:+,.2f}\n"
                f"\n   → Adjust allocations to sum to exactly ${TOTAL_BUDGET:,.0f}"
            )

        # Check minimum per stock
        below_min = [t for t in transactions if t["amount"] < MIN_PER_STOCK]
        if below_min:
            examples = ", ".join([f'{t["nasdaq_code"]}:${t["amount"]:,.0f}' for t in below_min[:3]])
            raise SubmissionError(
                f"❌ Each company must receive at least ${MIN_PER_STOCK:,.0f}\n"
                f"   Below minimum: {examples}{'...' if len(below_min) > 3 else ''}\n"
                f"   Total below min: {len(below_min)} stocks\n"
                f"\n   → Increase all allocations to ≥${MIN_PER_STOCK:,.0f}"
            )

    def _explain_error(self, status_code: int, error_msg: str) -> str:
        """Generate human-friendly error explanation with fixes.

        Args:
            status_code: HTTP status code
            error_msg: Error message from API

        Returns:
            Formatted error explanation
        """
        msg_lower = error_msg.lower()

        if status_code == 400:
            # Validation errors
            if "least 50" in error_msg or "minimum" in msg_lower and "companies" in msg_lower:
                return (
                    "❌ Insufficient companies\n"
                    "   The portfolio has fewer than 50 stocks.\n"
                    "\n   → Add more stocks at $5,000 each to reach ≥50 total"
                )
            elif "exactly" in msg_lower and "1,000,000" in error_msg:
                return (
                    "❌ Portfolio total incorrect\n"
                    "   Allocations must sum to exactly $1,000,000.\n"
                    "\n   → Check for rounding errors and adjust amounts"
                )
            elif "$5,000" in error_msg or "at least" in msg_lower:
                return (
                    "❌ Allocation below minimum\n"
                    "   Some stocks have <$5,000 allocated.\n"
                    "\n   → Every stock needs ≥$5,000. Increase small positions"
                )
            elif "duplicate" in msg_lower:
                ticker = None
                for word in error_msg.split():
                    if word.isupper() and len(word) <= 5:
                        ticker = word
                        break
                return (
                    f"❌ Duplicate ticker{'s' if not ticker else ''}\n"
                    f"   Each ticker can only appear once (case-insensitive).\n"
                    f"{'   Found: ' + ticker + '\n' if ticker else ''}"
                    f"\n   → Remove or consolidate duplicate entries"
                )
            else:
                return f"❌ Validation error: {error_msg}"

        elif status_code == 404:
            if "team" in msg_lower or "not found" in msg_lower:
                return (
                    f"❌ Team not found: {error_msg}\n"
                    f"   Team ID '{self.team_slug}' is not registered.\n"
                    f"\n   → Verify TEAM_SLUG in .env matches your registration\n"
                    f"   → If new team, register at: https://cala-leaderboard.apps.rebolt.ai/register"
                )
            else:
                return f"❌ Not found: {error_msg}"

        elif status_code == 422:
            if "price fetch failed" in msg_lower or "no data found" in msg_lower:
                ticker = None
                for word in error_msg.split():
                    if word.isupper() and len(word) <= 5:
                        ticker = word
                        break
                return (
                    f"❌ Invalid or unlisted ticker\n"
                    f"   {error_msg}\n"
                    f"\n   → Check ticker on NASDAQ: https://www.nasdaq.com\n"
                    f"   → Verify ticker wasn't delisted before April 15, 2025\n"
                    f"   → Replace with valid NASDAQ symbol"
                )
            else:
                return f"❌ Processing error: {error_msg}"

        else:
            return f"❌ Error {status_code}: {error_msg}"

    def submit(
        self,
        portfolio: Portfolio,
        agent_name: str,
        agent_version: str = "1.0"
    ) -> Dict[str, Any]:
        """Submit a portfolio to the leaderboard.

        Args:
            portfolio: Portfolio allocation
            agent_name: Name of the AI agent (e.g., "AlphaTrader")
            agent_version: Version of the agent

        Returns:
            Response from leaderboard API

        Raises:
            SubmissionError: On validation or submission failure
        """
        # Convert allocations to transactions format
        transactions = [
            {"nasdaq_code": ticker, "amount": amount}
            for ticker, amount in portfolio.allocations.items()
        ]

        # Pre-validate locally
        try:
            self._pre_validate(portfolio, transactions)
        except SubmissionError as e:
            print(f"\n{e}\n")
            raise

        # Build submission payload
        payload = {
            "model_agent_name": agent_name,
            "model_agent_version": agent_version,
            "team_id": self.team_slug,
            "transactions": transactions,
        }

        submission_url = f"{self.leaderboard_url}/api/submit"

        print(f"📤 Submitting portfolio...")
        print(f"   Agent: {agent_name} v{agent_version}")
        print(f"   Team: {self.team_slug}")
        print(f"   Stocks: {len(transactions)}")
        print(f"   Total: ${portfolio.total:,.2f}")
        print(f"   URL: {submission_url}\n")

        try:
            response = requests.post(submission_url, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()

            # Success!
            print("✅ Submission successful!")
            print(f"   Submission ID: {result.get('submission_id', '?')}")
            print(f"   Portfolio value: ${result.get('total_value', 0):,.2f}")
            return result

        except requests.exceptions.Timeout:
            raise SubmissionError(
                "❌ Request timeout\n"
                "   Leaderboard API took too long to respond.\n"
                "\n   → Check your internet connection\n"
                f"   → Verify {self.leaderboard_url} is reachable\n"
                "   → Try again in a moment"
            )
        except requests.exceptions.ConnectionError:
            raise SubmissionError(
                "❌ Connection failed\n"
                f"   Cannot reach {self.leaderboard_url}\n"
                "\n   → Check your internet connection\n"
                "   → Verify the leaderboard URL is correct in .env"
            )
        except requests.exceptions.HTTPError as e:
            response = e.response
            try:
                error_body = response.json()
                error_msg = error_body.get("error", response.text)
            except:
                error_msg = response.text or f"HTTP {response.status_code}"

            explanation = self._explain_error(response.status_code, error_msg)
            raise SubmissionError(f"\n{explanation}\n")
        except requests.exceptions.RequestException as e:
            raise SubmissionError(
                f"❌ Request failed\n"
                f"   {str(e)}\n"
                "\n   → Check your connection and try again"
            )
