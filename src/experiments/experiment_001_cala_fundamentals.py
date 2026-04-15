"""Example experiment: CALA fundamentals-based portfolio allocation.

This is a working example that demonstrates:
1. Using the CALA data source to research companies
2. Scoring companies based on fundamentals
3. Allocating portfolio according to scores
"""

from src.experiments.base import Experiment, Portfolio
from src.data_sources.cala import CALADataSource
from src.portfolio import PortfolioValidator
from src.config import TOTAL_BUDGET, MIN_PER_STOCK, MIN_STOCKS
from anthropic import Anthropic
import json


class CALAFundamentalsExperiment(Experiment):
    """
    Research NASDAQ companies using CALA's verified entity graph.
    Score by fundamentals and allocate portfolio proportionally.
    """

    name = "experiment_001_cala_fundamentals"
    version = "0.1"

    def __init__(self):
        self.cala = CALADataSource()
        self.data_sources = [self.cala]
        self.client = Anthropic()

    def _get_nasdaq_companies(self) -> list[str]:
        """Get a sample of NASDAQ companies to research.

        In a real scenario, you'd query CALA for NASDAQ-listed companies.
        For now, return a sample list.
        """
        # TODO: Query CALA for NASDAQ-listed companies
        # sample: "companies.exchange=nasdaq.founded_year>=2010"
        return [
            "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA",
            "TSLA", "META", "NFLX", "ADBE", "CSCO",
            "INTC", "AMD", "IBM", "CRM", "ORACLE",
            "SAP", "QCOM", "MU", "ASML", "LRCX",
            "AVGO", "WDAY", "SPLK", "SNPS", "CDNS",
            "SNOW", "DDOG", "OKTA", "NET", "ZM",
            "UBER", "LYFT", "AIRB", "DASH", "SPOT",
            "SQ", "PYPL", "COIN", "MSTR", "ROKU",
            "TTWO", "EA", "RBLX", "U", "ABNB",
            "PINS", "SNAP", "BYND", "NIO", "XPEV",
            "LI", "TCEHY", "BABA", "PDD", "NTES",
            "BAIDU", "JD", "BKNG", "EXPE", "YEXT",
            "ZS", "PLAN", "WORK", "SLACK", "ZOOM"
        ]

    def _score_companies_with_claude(self, companies: list[str]) -> dict[str, float]:
        """Use Claude to score companies based on CALA research.

        Args:
            companies: List of ticker symbols

        Returns:
            Dict mapping ticker -> score (0.0 to 1.0)
        """
        # Build a prompt asking Claude to score companies
        companies_str = ", ".join(companies[:MIN_STOCKS])  # Research min required stocks
        prompt = f"""
You are a stock research analyst with access to company fundamental data.

Score these {MIN_STOCKS} companies on growth potential (0.0 = lowest, 1.0 = highest).
Consider: revenue growth, profitability, market position, innovation, competitive moat.

Companies: {companies_str}

Return a JSON object like:
{{
  "AAPL": 0.75,
  "MSFT": 0.80,
  ...
}}

IMPORTANT: Return ONLY valid JSON, no other text.
"""

        message = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1024,
            messages=[
                {{"role": "user", "content": prompt}}
            ]
        )

        response_text = message.content[0].text.strip()

        # Parse JSON response
        try:
            scores = json.loads(response_text)
            return scores
        except json.JSONDecodeError:
            print(f"Warning: Failed to parse Claude response: {response_text}")
            # Fall back to equal weights
            return {ticker: 0.5 for ticker in companies[:MIN_STOCKS]}

    def run(self) -> Portfolio:
        """Execute the experiment: research, score, allocate."""
        print(f"Running {self.name} v{self.version}...")

        # Step 1: Get companies to research
        companies = self._get_nasdaq_companies()
        print(f"  Found {len(companies)} companies")

        # Step 2: Score using Claude + (optionally) CALA data
        scores = self._score_companies_with_claude(companies[:MIN_STOCKS])
        print(f"  Scored {len(scores)} companies")

        # Step 3: Allocate portfolio proportionally by score
        total_score = sum(scores.values())
        allocations = {}

        for ticker, score in scores.items():
            if total_score > 0:
                weight = score / total_score
                amount = weight * TOTAL_BUDGET
            else:
                amount = TOTAL_BUDGET / len(scores)

            allocations[ticker] = max(amount, MIN_PER_STOCK)  # Ensure minimum

        # Normalize to exact budget and stock count
        allocations = PortfolioValidator.normalize(allocations)

        print(f"  Allocations: {len(allocations)} stocks")
        print(f"  Total: ${sum(allocations.values()):,.2f}")

        return Portfolio(
            allocations=allocations,
            total=sum(allocations.values()),
            num_stocks=len(allocations),
            metadata={
                "strategy": self.name,
                "scores": scores,
                "version": self.version
            }
        )
