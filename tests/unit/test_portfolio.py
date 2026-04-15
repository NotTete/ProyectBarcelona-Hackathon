"""Portfolio validation + normalization tests.

Uses real fixture data captured from experiment_demo_simple via capture_fixtures.py.
These are pure logic tests — no mocks needed.
"""

import pytest
from src.portfolio import PortfolioValidator
from src.config import TOTAL_BUDGET, MIN_STOCKS, MIN_PER_STOCK


class TestValidate:
    def test_valid_portfolio_passes(self, valid_portfolio_data):
        """Real captured portfolio from demo experiment must pass validation."""
        ok, msg = PortfolioValidator.validate(valid_portfolio_data["allocations"])
        assert ok is True, f"Expected valid but got: {msg}"

    def test_too_few_stocks_fails(self, invalid_portfolio_data):
        """Portfolio with < 50 stocks must fail."""
        ok, msg = PortfolioValidator.validate(invalid_portfolio_data["allocations"])
        assert ok is False
        assert "stock" in msg.lower() or str(MIN_STOCKS) in msg

    def test_below_min_per_stock_fails(self, valid_portfolio_data):
        """Any stock below $5,000 must fail (total kept at $1M)."""
        bad = dict(valid_portfolio_data["allocations"])
        tickers = list(bad.keys())
        # Move $15,001 from tickers[0] to tickers[1] so tickers[0] = $4,999 (below min)
        # and total stays exactly $1M
        bad[tickers[0]] = MIN_PER_STOCK - 1  # $4,999
        bad[tickers[1]] = bad[tickers[1]] + 20_000 - (MIN_PER_STOCK - 1)  # compensate
        ok, msg = PortfolioValidator.validate(bad)
        assert ok is False
        assert tickers[0] in msg or str(MIN_PER_STOCK) in msg or "minimum" in msg.lower()

    def test_empty_allocations_fails(self):
        ok, msg = PortfolioValidator.validate({})
        assert ok is False

    def test_zero_value_stock_fails(self, valid_portfolio_data):
        bad = dict(valid_portfolio_data["allocations"])
        first = next(iter(bad))
        bad[first] = 0.0
        ok, msg = PortfolioValidator.validate(bad)
        assert ok is False


class TestNormalize:
    def test_normalizes_to_exact_budget(self, valid_portfolio_data):
        """After normalize(), allocations must sum to exactly TOTAL_BUDGET."""
        allocs = PortfolioValidator.normalize(valid_portfolio_data["allocations"])
        total = sum(allocs.values())
        assert abs(total - TOTAL_BUDGET) < 0.01, f"Total {total} != {TOTAL_BUDGET}"

    def test_preserves_stock_count(self, valid_portfolio_data):
        allocs = PortfolioValidator.normalize(valid_portfolio_data["allocations"])
        assert len(allocs) == valid_portfolio_data["num_stocks"]

    def test_normalize_handles_slight_overage(self):
        """Portfolio slightly over budget gets corrected."""
        allocs = {f"STK{i:02d}": 20_001.0 for i in range(50)}  # 50 * 20001 = 1,000,050
        normalized = PortfolioValidator.normalize(allocs)
        total = sum(normalized.values())
        assert abs(total - TOTAL_BUDGET) < 0.01

    def test_normalize_raises_on_too_few_stocks(self):
        """normalize() must raise if fewer than MIN_STOCKS stocks provided."""
        allocs = {f"STK{i:02d}": 100_000.0 for i in range(5)}
        with pytest.raises((ValueError, Exception)):
            PortfolioValidator.normalize(allocs)

    def test_normalized_all_above_min(self, valid_portfolio_data):
        """After normalization, no stock should drop below MIN_PER_STOCK."""
        allocs = PortfolioValidator.normalize(valid_portfolio_data["allocations"])
        for ticker, amount in allocs.items():
            assert amount >= MIN_PER_STOCK - 0.01, (
                f"{ticker} has ${amount} < MIN_PER_STOCK=${MIN_PER_STOCK}"
            )
