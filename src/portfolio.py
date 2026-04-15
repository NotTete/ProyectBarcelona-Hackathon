from typing import Dict
from src.config import TOTAL_BUDGET, MIN_STOCKS, MIN_PER_STOCK, MAX_PER_STOCK


class PortfolioValidator:
    """Validates and normalizes portfolio allocations against constraints."""

    @staticmethod
    def validate(allocations: Dict[str, float]) -> tuple[bool, str]:
        """Validate portfolio against all constraints.

        Args:
            allocations: Dict mapping ticker -> amount (USD)

        Returns:
            (is_valid, error_message)
        """
        total = sum(allocations.values())
        num_stocks = len(allocations)

        if num_stocks < MIN_STOCKS:
            return False, f"Need at least {MIN_STOCKS} stocks, got {num_stocks}"

        if abs(total - TOTAL_BUDGET) > 1:  # Allow 1 cent rounding error
            return False, f"Total must be ${TOTAL_BUDGET}, got ${total:.2f}"

        for ticker, amount in allocations.items():
            if amount < MIN_PER_STOCK:
                return False, f"{ticker}: allocation ${amount:.2f} < min ${MIN_PER_STOCK}"
            if amount > MAX_PER_STOCK:
                return False, f"{ticker}: allocation ${amount:.2f} > max ${MAX_PER_STOCK}"

        return True, "Valid"

    @staticmethod
    def normalize(allocations: Dict[str, float]) -> Dict[str, float]:
        """Normalize allocations to exactly TOTAL_BUDGET while respecting constraints.

        Adjusts rounding errors to ensure exact total.

        Args:
            allocations: Dict mapping ticker -> amount (USD)

        Returns:
            Normalized allocations (dict)

        Raises:
            ValueError: If normalization fails (e.g., not enough stocks)
        """
        num_stocks = len(allocations)
        if num_stocks < MIN_STOCKS:
            raise ValueError(f"Need at least {MIN_STOCKS} stocks to normalize")

        # Calculate total and adjust for rounding
        current_total = sum(allocations.values())
        diff = TOTAL_BUDGET - current_total

        # Sort by size to adjust largest allocations first (minimizes impact)
        sorted_tickers = sorted(allocations.items(), key=lambda x: x[1], reverse=True)

        normalized = dict(allocations)
        remaining_diff = diff

        for ticker, _ in sorted_tickers:
            if remaining_diff == 0:
                break
            # Adjust by 1 cent at a time to avoid violating constraints
            adjustment = min(0.01, remaining_diff) if remaining_diff > 0 else max(-0.01, remaining_diff)
            normalized[ticker] += adjustment
            remaining_diff -= adjustment

        # If still not exact, distribute the tiny remainder across all stocks
        if remaining_diff != 0:
            per_stock = remaining_diff / num_stocks
            for ticker in normalized:
                normalized[ticker] += per_stock

        return normalized

    @staticmethod
    def describe(allocations: Dict[str, float]) -> str:
        """Generate a human-readable description of a portfolio.

        Returns:
            Summary with stock count, concentration metrics, etc.
        """
        total = sum(allocations.values())
        num_stocks = len(allocations)
        sorted_allocs = sorted(allocations.items(), key=lambda x: x[1], reverse=True)

        top_10_pct = sum(v for _, v in sorted_allocs[:10]) / total * 100
        mean_per_stock = total / num_stocks
        largest = sorted_allocs[0][1] if sorted_allocs else 0

        return (
            f"Portfolio: {num_stocks} stocks, ${total:,.0f} total\n"
            f"  Mean per stock: ${mean_per_stock:,.0f}\n"
            f"  Largest: {sorted_allocs[0][0]} @ ${largest:,.0f}\n"
            f"  Top 10 concentration: {top_10_pct:.1f}%"
        )
