# CALA Hackathon: "The Lobster of Wall Street: AI Version"

A Python CLI framework for developing and testing AI-driven stock portfolio allocation strategies using CALA's verified knowledge API.

## Challenge

Build an AI agent that allocates a virtual **$1,000,000** across **at least 50 NASDAQ stocks** (minimum $5,000 per stock), using only fundamental company data from CALA. The portfolio is evaluated against real market data (prices locked at April 15, 2025) and must beat the S&P 500 baseline.

## Quick Start

### 1. Setup

```bash
# Create .env file with your API keys
cp .env.example .env
# Edit .env and add:
# CALA_API_KEY=<your-key>
# ANTHROPIC_API_KEY=<your-key>
# TEAM_SLUG=<your-team-slug>
```

### 2. Create an Experiment

```bash
uv run python main.py create my_strategy
```

This scaffolds a new experiment file at `src/experiments/my_strategy.py`. Edit it to implement your portfolio allocation strategy.

### 3. Test Your Strategy

```bash
# Run 5 times, cache results, compute mean performance
uv run python main.py test my_strategy

# Re-run even if cached
uv run python main.py test my_strategy --force

# Run with different number of iterations
uv run python main.py test my_strategy --runs 10
```

Results are cached in `cache/` and summarized in `results/my_strategy_test_results.json`.

### 4. Submit to Leaderboard

```bash
# Submit the first cached run
uv run python main.py submit my_strategy --agent AlphaTrader --run 0
```

### 5. View Status

```bash
# List all experiments and their cached results
uv run python main.py list-experiments
```

## Project Structure

```
src/
├── cli.py                    # CLI: create, test, submit, list commands
├── config.py                 # Configuration & constants
├── portfolio.py              # Portfolio allocation constraints
├── cache.py                  # Experiment run caching
├── backtester.py             # Run N times, aggregate metrics
├── submission.py             # Leaderboard submission API
├── data_sources/
│   ├── base.py               # DataSource interface
│   └── cala.py               # CALA API wrapper (knowledge_query, knowledge_search, entity_search)
└── experiments/
    ├── base.py               # Experiment interface
    ├── experiment_001_cala_fundamentals.py  # Working example
    └── my_strategy.py        # Your experiments here

cache/                         # Cached experiment runs (gitignored)
results/                       # Test reports
```

## Constraints

- **Total budget**: $1,000,000 (exact)
- **Minimum stocks**: 50
- **Minimum per stock**: $5,000
- **Maximum per stock**: Flexible (≤ total budget after minimums)
- **Data sources**: CALA API only (no other market data after April 15, 2025)

## Writing an Experiment

```python
from src.experiments.base import Experiment, Portfolio
from src.data_sources.cala import CALADataSource
from src.portfolio import PortfolioValidator

class MyStrategy(Experiment):
    name = "my_strategy"
    version = "0.1"

    def __init__(self):
        self.cala = CALADataSource()
        self.data_sources = [self.cala]

    def run(self) -> Portfolio:
        # 1. Research companies using CALA
        companies = self.cala.knowledge_search("high-growth tech startups")
        
        # 2. Score them
        scores = {...}  # Your scoring logic
        
        # 3. Allocate proportionally
        allocations = {...}  # Your allocation logic
        
        # 4. Normalize to exact constraints
        allocations = PortfolioValidator.normalize(allocations)
        
        return Portfolio(
            allocations=allocations,
            total=sum(allocations.values()),
            num_stocks=len(allocations),
            metadata={"strategy": self.name}
        )
```

## CALA API Quick Reference

### Knowledge Query (Typed)
```python
cala.knowledge_query("companies.exchange=nasdaq.industry=ai.founded_year>=2020")
```

### Knowledge Search (Natural Language)
```python
cala.knowledge_search("What are the fastest-growing AI companies?")
```

### Entity Search (Fuzzy lookup)
```python
cala.entity_search("Apple")
```

### Retrieve Entity
```python
cala.retrieve_entity("<entity-id>")
```

## Caching & Testing

Experiments are **non-deterministic** (due to LLM randomness). The `test` command runs your experiment **5 times by default**:

- Each run is cached separately
- Cached runs are reused (use `--force` to skip cache)
- Metrics are aggregated: mean ± stddev
- Results saved to `results/<experiment>_test_results.json`

## Next Steps

1. Get API keys from CALA and Anthropic
2. Set `.env` with your credentials
3. Run `uv run python main.py list-experiments` to verify setup
4. Create your first strategy: `uv run python main.py create my_first_strategy`
5. Implement your portfolio allocation logic
6. Test: `uv run python main.py test my_first_strategy`
7. Submit: `uv run python main.py submit my_first_strategy`
8. Check leaderboard: https://cala-leaderboard.apps.rebolt.ai

## Troubleshooting

**"CALA_API_KEY not set"**
- Create `.env` with your API key: `cp .env.example .env` and edit

**"No experiment matching 'name'"**
- List available experiments: `uv run python main.py list-experiments`
- Create one: `uv run python main.py create my_strategy`

**"No cached run found"**
- Run `test` first: `uv run python main.py test my_strategy`
- Then `submit`: `uv run python main.py submit my_strategy`

## Tips

- **Start simple**: Begin with a basic equal-weight or score-based allocation
- **Iterate**: Test different strategies, use caching to avoid re-running expensive operations
- **Use CALA**: The API is your competitive advantage — research deeply
- **Validate constraints**: `PortfolioValidator.validate()` before submitting
- **Monitor performance**: Check test results and leaderboard regularly
