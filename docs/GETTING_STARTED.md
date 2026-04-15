# Getting Started

Complete walkthrough to get your first portfolio submitted.

## Step 1: Get API Keys

You need three API keys:

1. **CALA API Key**
   - Register at https://console.cala.ai/api-keys
   - Generate an API key
   - Add to `.env` as `CALA_API_KEY=...`

2. **Anthropic (Claude) API Key**
   - Visit https://console.anthropic.com/
   - Create or use existing API key
   - Add to `.env` as `ANTHROPIC_API_KEY=...`

3. **Team Slug**
   - Register your team at https://cala-leaderboard.apps.rebolt.ai/
   - Get your team slug (e.g., `my-team-name`)
   - Add to `.env` as `TEAM_SLUG=my-team-name`

## Step 2: Setup .env

```bash
# Copy the example
cp .env.example .env

# Edit .env with your keys
nano .env  # or your favorite editor
```

Your `.env` should look like:
```
CALA_API_KEY=sk_live_abc123...
ANTHROPIC_API_KEY=sk-ant-xyz789...
TEAM_SLUG=your-team-slug
LEADERBOARD_URL=https://cala-leaderboard.apps.rebolt.ai
```

**Important**: `.env` is gitignored — it's safe to commit your code.

## Step 3: Verify Setup

```bash
# Check that the framework is working
uv run python main.py list-experiments
```

You should see:
```
Found 3 experiment(s):

  experiment_001_cala_fundamentals
    Version: 0.1

  experiment_demo_simple
    Version: 0.1
    ...
```

## Step 4: Create Your Strategy

```bash
uv run python main.py create my_first_strategy
```

This creates `src/experiments/my_first_strategy.py`. Edit this file to implement your portfolio allocation logic.

### Simple Template

If you want to start minimal:

```python
from src.experiments.base import Experiment, Portfolio
from src.data_sources.cala import CALADataSource
from src.portfolio import PortfolioValidator
from src.config import TOTAL_BUDGET, MIN_PER_STOCK, MIN_STOCKS

class MyFirstStrategy(Experiment):
    name = "my_first_strategy"
    version = "0.1"

    def __init__(self):
        self.cala = CALADataSource()
        self.data_sources = [self.cala]

    def run(self) -> Portfolio:
        # TODO: Implement your strategy
        # For now, equal-weight across 50 random tickers
        
        tickers = ["AAPL", "MSFT", "GOOGL", ...]  # Add 50 tickers
        allocations = {t: TOTAL_BUDGET / len(tickers) for t in tickers}
        allocations = PortfolioValidator.normalize(allocations)
        
        return Portfolio(
            allocations=allocations,
            total=sum(allocations.values()),
            num_stocks=len(allocations),
            metadata={"strategy": self.name}
        )
```

## Step 5: Test Your Strategy

Test your strategy 5 times. Results are cached, so iteration is fast:

```bash
# Test once (fast, uses cache)
uv run python main.py test my_first_strategy

# Test 3 times instead of 5
uv run python main.py test my_first_strategy --runs 3

# Force re-run even if cached
uv run python main.py test my_first_strategy --force
```

Expected output:
```
Running my_first_strategy v0.1...
  Cached runs: []
  Runs to execute: [0, 1, 2, 3, 4]
  Run 1/5: executing...
  Run 2/5: executing...
  ...

Test Results for my_first_strategy:
  Runs completed: 5
  mean_num_stocks: 50
  mean_total_invested: 1000000.00
  mean_top_10_concentration_pct: 20.00
  ...

Results saved to results/my_first_strategy_test_results.json
```

View detailed results:
```bash
cat results/my_first_strategy_test_results.json
```

## Step 6: Iterate

Now improve your strategy:

1. Edit `src/experiments/my_first_strategy.py`
   - Add CALA API calls to research companies
   - Use Claude to score them
   - Allocate based on scores

2. Re-test:
   ```bash
   # Use cache (fast) or force re-run
   uv run python main.py test my_first_strategy --force
   ```

3. Check results:
   ```bash
   cat results/my_first_strategy_test_results.json
   ```

4. Repeat until satisfied

### Example: Score-Based Allocation

```python
from anthropic import Anthropic
import json

def run(self) -> Portfolio:
    client = Anthropic()
    
    # List of tickers to research
    tickers = ["AAPL", "MSFT", "GOOGL", ...]  # 50+ tickers
    
    # Ask Claude to score them
    prompt = f"""
    Score these companies on growth potential (0.0 to 1.0):
    {', '.join(tickers[:50])}
    
    Return JSON: {{"AAPL": 0.8, "MSFT": 0.75, ...}}
    """
    
    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}]
    )
    
    scores = json.loads(message.content[0].text)
    
    # Allocate proportional to scores
    total_score = sum(scores.values())
    allocations = {}
    for ticker, score in scores.items():
        allocations[ticker] = (score / total_score) * TOTAL_BUDGET
    
    # Normalize
    allocations = PortfolioValidator.normalize(allocations)
    
    return Portfolio(
        allocations=allocations,
        total=sum(allocations.values()),
        num_stocks=len(allocations),
        metadata={"scores": scores}
    )
```

## Step 7: Submit to Leaderboard

When you're happy with your strategy:

```bash
# Submit the first cached run (run 0)
uv run python main.py submit my_first_strategy

# Or specify agent name and version
uv run python main.py submit my_first_strategy \
  --agent MyBot \
  --version 1.0
```

You'll see:
```
Submitting portfolio to https://cala-leaderboard.apps.rebolt.ai/api/submit...
  Agent: MyBot v1.0
  Team: your-team-slug
  Stocks: 50
  Total: $1,000,000.00
Submission successful!
```

## Step 8: Check Leaderboard

Visit https://cala-leaderboard.apps.rebolt.ai/ and search for your team.

You'll see:
- Your portfolio value (today's market price)
- Return vs. S&P 500 baseline
- Your position on the leaderboard

## Iteration Workflow

```
1. Edit strategy:     vim src/experiments/my_first_strategy.py
2. Test:              uv run python main.py test my_first_strategy --force
3. Check results:     cat results/my_first_strategy_test_results.json
4. Repeat steps 1-3 until happy
5. Submit best run:   uv run python main.py submit my_first_strategy --run 0
6. Watch leaderboard: https://cala-leaderboard.apps.rebolt.ai/
```

Each `test` command with `--force` skips cache, so iteration is immediate.

## Common Issues

**Issue**: `CALA_API_KEY not set in .env`
```bash
# Ensure .env exists and has your key
grep CALA_API_KEY .env
```

**Issue**: `No experiment matching 'name'`
```bash
# List all experiments
uv run python main.py list-experiments

# Create the experiment first
uv run python main.py create my_first_strategy
```

**Issue**: `No cached run found`
```bash
# Run test first before submitting
uv run python main.py test my_first_strategy
```

**Issue**: Portfolio has < 50 stocks
```bash
# Fix in your code:
allocations = {ticker: amount for ticker in range(50)}  # exactly 50
```

## Next: Advanced Strategies

See `WRITING_EXPERIMENTS.md` for:
- Using CALA's knowledge queries to research companies
- Writing custom scoring algorithms
- Implementing multi-source strategies
- Advanced portfolio optimization

See `ARCHITECTURE.md` for:
- How the framework works internally
- Extending with new data sources
- Implementing new CLI commands

## Tips

1. **Start simple**: Equal-weight across 50 tickers is a valid baseline
2. **Use CALA**: That's your competitive advantage
3. **Cache = fast iteration**: Test frequently with `--force`
4. **Validate locally**: Use `test` before `submit`
5. **Monitor live**: Check leaderboard after submitting
6. **Iterate**: Re-submit multiple times as you improve

## Support

- **Quick ref**: `uv run python main.py --help`
- **Leaderboard**: https://cala-leaderboard.apps.rebolt.ai/
- **CALA docs**: https://docs.cala.ai/
- **Anthropic docs**: https://docs.anthropic.com/
