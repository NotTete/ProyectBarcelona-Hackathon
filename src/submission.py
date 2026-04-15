import requests
from typing import Dict, Any
from src.config import LEADERBOARD_URL, TEAM_SLUG
from src.experiments.base import Portfolio


class PortfolioSubmitter:
    """Submit portfolios to the leaderboard."""

    def __init__(self, leaderboard_url: str = LEADERBOARD_URL, team_slug: str = TEAM_SLUG):
        self.leaderboard_url = leaderboard_url
        self.team_slug = team_slug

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
        """
        # Convert allocations to transactions format
        transactions = [
            {"nasdaq_code": ticker, "amount": amount}
            for ticker, amount in portfolio.allocations.items()
        ]

        # Build submission payload
        payload = {
            "model_agent_name": agent_name,
            "model_agent_version": agent_version,
            "team_id": self.team_slug,
            "transactions": transactions,
        }

        # Try to find the submission endpoint
        submission_url = f"{self.leaderboard_url}/api/submit"

        print(f"Submitting portfolio to {submission_url}...")
        print(f"  Agent: {agent_name} v{agent_version}")
        print(f"  Team ID: {self.team_slug}")
        print(f"  Stocks: {len(portfolio.allocations)}")
        print(f"  Total: ${portfolio.total:,.2f}")

        try:
            response = requests.post(submission_url, json=payload)
            response.raise_for_status()
            result = response.json()
            print("Submission successful!")
            return result
        except requests.exceptions.RequestException as e:
            # Fallback: try /api/v1/submissions
            print(f"Primary endpoint failed ({e}). Trying alternative endpoint...")
            submission_url = f"{self.leaderboard_url}/api/v1/submissions"
            response = requests.post(submission_url, json=payload)
            response.raise_for_status()
            result = response.json()
            print("Submission successful!")
            return result
