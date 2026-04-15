# Writing Custom Experiments

This guide shows how to create and iterate on portfolio allocation strategies using the framework.

## Quick Start

```bash
uv run python main.py create my_strategy
```

This creates `src/experiments/my_strategy.py` with a template. Edit it to implement your logic.

## Anatomy of an Experiment

```python
from src.experiments.base import Experiment, Portfolio
from src.data_sources.cala import CALADataSource
from src.portfolio import PortfolioValidator
from src.config import TOTAL_BUDGET, MIN_PER_STOCK, MIN_STOCKS

class MyStrategy(Experiment):
    name = "my_strategy"
    version = "0.1"

    def __init__(self):
        # Initialize data sources
        self.cala = CALADataSource()
        self.data_sources = [self.cala]

    def run(self) -> Portfolio:
        # 1. Research companies
        # 2. Score/rank them
        # 3. Allocate budget
        # 4. Normalize to constraints
        # 5. Return Portfolio
        pass
```

## Step-by-Step Example

### 1. Research Companies

Use CALA's APIs to discover and research companies:

```python
# Knowledge query (typed)
companies = self.cala.knowledge_query(
    "companies.exchange=nasdaq.industry=ai.founded_year>=2020"
)

# Knowledge search (natural language)
result = self.cala.knowledge_search(
    "What are the most funded AI startups?"
)

# Entity search (fuzzy lookup)
entities = self.cala.entity_search("Tesla")

# Retrieve full entity details
entity = self.cala.retrieve_entity(entity_id)
```

### 2. Score Companies

Score companies based on fundamentals. Example using Claude:

```python
from anthropic import Anthropic

def score_companies(self, tickers: list[str]) -> dict[str, float]:
    client = Anthropic()
    
    # Build research prompt
    prompt = f"""
    Score these companies on growth potential (0.0 to 1.0):
    {', '.join(tickers)}
    
    Return JSON: {{"TICK": 0.75, ...}}
    """
    
    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}]
    )
    
    return json.loads(message.content[0].text)
```

### 3. Allocate Budget

Allocate portfolio proportional to scores or other metrics:

```python
total_score = sum(scores.values())
allocations = {}

for ticker, score in scores.items():
    weight = score / total_score
    amount = weight * TOTAL_BUDGET
    allocations[ticker] = max(amount, MIN_PER_STOCK)
```

### 4. Normalize

Always normalize before returning to enforce exact constraints:

```python
allocations = PortfolioValidator.normalize(allocations)
is_valid, error = PortfolioValidator.validate(allocations)
if not is_valid:
    raise ValueError(f"Portfolio invalid: {error}")
```

### 5. Return Portfolio

```python
return Portfolio(
    allocations=allocations,
    total=sum(allocations.values()),
    num_stocks=len(allocations),
    metadata={
        "strategy": self.name,
        "version": self.version,
        "scores": scores,  # Include any useful metadata
    }
)
```

## Full Example: Growth Score Strategy

```python
from src.experiments.base import Experiment, Portfolio
from src.data_sources.cala import CALADataSource
from src.portfolio import PortfolioValidator
from src.config import TOTAL_BUDGET, MIN_PER_STOCK, MIN_STOCKS
from anthropic import Anthropic
import json

class GrowthScoreStrategy(Experiment):
    name = "growth_score_strategy"
    version = "0.1"

    def __init__(self):
        self.cala = CALADataSource()
        self.data_sources = [self.cala]
        self.client = Anthropic()

    def _get_nasdaq_companies(self) -> list[str]:
        """Get initial list of companies to research."""
        # Could query CALA, but for now return hardcoded list
        return [
            "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA",
            # ... add 45 more
        ]

    def _research_company(self, ticker: str) -> dict:
        """Get fundamentals for a company using CALA."""
        try:
            # Try to get company data from CALA
            entities = self.cala.entity_search(ticker)
            if entities:
                return entities[0]
        except:
            pass
        return {"ticker": ticker}

    def _score_companies(self, companies: list[str]) -> dict[str, float]:
        """Score companies using Claude + CALA research."""
        # Gather research data
        research_data = []
        for ticker in companies[:MIN_STOCKS]:
            data = self._research_company(ticker)
            research_data.append(f"{ticker}: {data}")

        # Ask Claude to score
        prompt = f"""
        Score these companies on growth potential (0.0 = low, 1.0 = high).
        Consider: revenue growth, market size, competitive position.
        
        Data:
        {chr(10).join(research_data)}
        
        Return JSON: {{"AAPL": 0.75, ...}}
        """

        message = self.client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}]
        )

        try:
            return json.loads(message.content[0].text)
        except:
            # Fallback to equal weights
            return {t: 0.5 for t in companies[:MIN_STOCKS]}

    def run(self) -> Portfolio:
        print(f"Running {self.name} v{self.version}...")
        
        companies = self._get_nasdaq_companies()
        print(f"  Researching {len(companies)} companies...")
        
        scores = self._score_companies(companies)
        print(f"  Scored {len(scores)} companies")
        
        # Allocate proportionally
        total_score = sum(scores.values())
        allocations = {}
        
        for ticker, score in scores.items():
            weight = score / total_score if total_score > 0 else 1 / len(scores)
            allocations[ticker] = weight * TOTAL_BUDGET
        
        # Normalize
        allocations = PortfolioValidator.normalize(allocations)
        
        return Portfolio(
            allocations=allocations,
            total=sum(allocations.values()),
            num_stocks=len(allocations),
            metadata={"scores": scores}
        )
```

## Testing Your Strategy

```bash
# Test once (single run)
uv run python main.py test my_strategy --runs 1

# Test 5 times (default) - caches results
uv run python main.py test my_strategy

# Force re-run even if cached
uv run python main.py test my_strategy --force

# Test 10 times with summary
uv run python main.py test my_strategy --runs 10
```

View results in `results/my_strategy_test_results.json` or check the printed summary.

## Iterating on Strategies

1. **Create**: `uv run python main.py create my_idea`
2. **Implement**: Edit `src/experiments/my_idea.py`
3. **Test**: `uv run python main.py test my_idea` (fast with caching)
4. **Analyze**: Check `results/my_idea_test_results.json`
5. **Refine**: Tweak and re-run `test` with `--force` to skip cache
6. **Submit**: `uv run python main.py submit my_idea`

## Portfolio Constraints

Your run() method must return a Portfolio where:
- **allocations**: dict mapping ticker → amount (USD)
- **total**: sum of all allocations = exactly $1,000,000
- **num_stocks**: number of stocks = exactly 50 (or more)
- Each allocation ≥ $5,000

Use `PortfolioValidator.normalize()` to adjust for rounding errors automatically.

## Tips

- **Start simple**: Equal-weight allocation is a valid baseline
- **Use CALA**: It's your competitive advantage — invest in research
- **Test frequently**: Caching makes iteration fast
- **Handle errors**: Fallback gracefully if APIs fail
- **Add metadata**: Include reasoning in Portfolio.metadata for later analysis

## Advanced: Multiple Data Sources

The framework supports pluggable data sources. To add a new source:

1. Create `src/data_sources/mysource.py`:
   ```python
   from src.data_sources.base import DataSource
   
   class MySource(DataSource):
       name = "mysource"
       
       def query(self, *args, **kwargs):
           # Your logic
           return {...}
   ```

2. Use it in your experiment:
   ```python
   def __init__(self):
       self.my_source = MySource()
       self.data_sources = [self.my_source]
   ```

## Troubleshooting

**"API Key not set"**
- Ensure `.env` has CALA_API_KEY and ANTHROPIC_API_KEY

**"Portfolio invalid: Need at least 50 stocks"**
- Allocate exactly 50 stocks, no more, no less

**"Total must be $1,000,000"**
- Use `PortfolioValidator.normalize()` to fix rounding

**"Experiment not discovered"**
- File must be in `src/experiments/`
- Class must inherit from `Experiment` and have `name` and `run()`
