# Architecture & Design

Overview of the project structure and how components interact.

## High-Level Flow

```
User CLI
  └─> discover experiments
      ├─> load experiment_001.py
      ├─> load experiment_002.py
      └─> test/submit selected experiment
          └─> Backtester (run N times)
              ├─> execute experiment.run()
              ├─> validate portfolio
              ├─> save to cache
              └─> aggregate results (mean ± stddev)
```

## Module Dependencies

### CLI (`src/cli.py`)

Entry point for all user commands:
- `create <name>` — scaffold new experiment
- `test <name>` — run experiment N times, cache results, print summary
- `submit <name>` — submit cached portfolio to leaderboard
- `list-experiments` — show all experiments and cached results

**Dependencies**: discover_experiments() → imports all `src/experiments/*.py`

### Config (`src/config.py`)

Loads environment variables and defines constants:
- CALA_API_KEY, ANTHROPIC_API_KEY, TEAM_SLUG from `.env`
- TOTAL_BUDGET = $1M, MIN_STOCKS = 50, MIN_PER_STOCK = $5k
- Directory paths (CACHE_DIR, RESULTS_DIR)

**Used by**: All modules

### Data Sources

#### Base (`src/data_sources/base.py`)
Abstract interface:
```python
class DataSource(ABC):
    name: str
    def query(self, *args, **kwargs) -> Dict: ...
```

#### CALA (`src/data_sources/cala.py`)
Concrete REST API client:
- `knowledge_query(query: str)` → typed structured results
- `knowledge_search(question: str)` → NLP search with citations
- `entity_search(name: str)` → fuzzy entity lookup
- `retrieve_entity(entity_id: str)` → full entity details

**Used by**: Experiments

### Experiments

#### Base (`src/experiments/base.py`)
Abstract interface:
```python
@dataclass
class Portfolio:
    allocations: Dict[str, float]  # ticker → USD amount
    total: float
    num_stocks: int
    metadata: Dict

class Experiment(ABC):
    name: str
    version: str
    data_sources: List[DataSource]
    def run(self) -> Portfolio: ...
```

#### Implementations
- `experiment_001_cala_fundamentals.py` — research + Claude scoring
- `experiment_demo_simple.py` — equal-weight demo (no API calls)
- `my_strategy.py` — user-created experiments

### Portfolio (`src/portfolio.py`)

Validation and normalization:
- `PortfolioValidator.validate(allocations)` → (is_valid, error_msg)
- `PortfolioValidator.normalize(allocations)` → adjusted dict with exact $1M total
- `PortfolioValidator.describe(allocations)` → human-readable summary

**Used by**: Experiments, Backtester

### Cache (`src/cache.py`)

Persist experiment runs:
- `get_run(exp_name, run_idx)` → cached Portfolio + metrics or None
- `save_run(exp_name, run_idx, portfolio, metrics)` → write to JSON
- `list_runs(exp_name)` → all cached run indices
- `get_test_results(exp_name)` → summary of all runs
- `save_test_results(exp_name, results)` → write summary

**Files**: `cache/<exp>_run_<idx>.json`, `results/<exp>_test_results.json`

**Used by**: Backtester, CLI

### Backtester (`src/backtester.py`)

Run experiment N times:
1. For each run:
   - Check cache (reuse if found, unless --force)
   - Execute experiment.run()
   - Validate portfolio (raise on error)
   - Compute metrics (num_stocks, concentration, etc.)
   - Save to cache
2. Aggregate across runs:
   - mean, stdev for each metric
   - Save test results summary
   - Print summary to console

**Used by**: CLI test command

### Submission (`src/submission.py`)

Submit portfolio to leaderboard:
- `PortfolioSubmitter.submit(portfolio, agent_name, agent_version)`
- POST to leaderboard API with portfolio allocations
- Fallback to alternative endpoints if primary fails

**Used by**: CLI submit command

## Data Flow for Each Command

### `cala create my_strategy`

```
CLI.create()
  → template = scaffold_experiment()
  → write to src/experiments/my_strategy.py
  → user edits file
```

### `cala test my_strategy`

```
CLI.test()
  → discover_experiments()
    → import_module("src.experiments.my_strategy")
    → find Experiment subclass → MyStrategy
  → backtester = Backtester(MyStrategy(), num_runs=5)
  → results = backtester.run(force_rerun=False)
    → for each run:
      → cached = ExperimentCache.get_run()
      → if cached and not force_rerun: use cached
      → else:
        → portfolio = experiment.run()
        → validate(portfolio)
        → metrics = backtester._compute_metrics(portfolio)
        → ExperimentCache.save_run(portfolio, metrics)
    → aggregate results
    → ExperimentCache.save_test_results()
  → print summary
```

### `cala submit my_strategy --run 0`

```
CLI.submit()
  → discover_experiments()
  → cached = ExperimentCache.get_run(exp_name, run_idx)
  → portfolio = Portfolio(**cached["portfolio"])
  → validate(portfolio)  # double-check
  → submitter = PortfolioSubmitter()
  → submitter.submit(portfolio, agent_name, agent_version)
    → POST to https://cala-leaderboard.../api/submit
    → return response
```

### `cala list-experiments`

```
CLI.list_experiments()
  → discover_experiments()
  → for each experiment:
    → cached_runs = ExperimentCache.list_runs(exp_name)
    → test_results = ExperimentCache.get_test_results(exp_name)
    → print name, version, cached_runs, metrics
```

## File Locations

```
ProjectBarcelona/
├── .env                          # User secrets (CALA_API_KEY, etc.)
├── .env.example                  # Template
├── pyproject.toml                # uv dependencies
├── README.md                      # Quick start
├── WRITING_EXPERIMENTS.md        # How to write strategies
├── ARCHITECTURE.md               # This file
├── main.py                       # CLI entry point
├── src/
│   ├── __init__.py
│   ├── cli.py                    # Commands: create, test, submit, list
│   ├── config.py                 # Constants, env vars
│   ├── portfolio.py              # Validation & normalization
│   ├── cache.py                  # Persist runs & results
│   ├── backtester.py             # Run N times, aggregate
│   ├── submission.py             # Leaderboard submission
│   ├── data_sources/
│   │   ├── __init__.py
│   │   ├── base.py               # DataSource interface
│   │   ├── cala.py               # CALA REST client
│   │   └── (future: yfinance.py, sec.py, etc.)
│   └── experiments/
│       ├── __init__.py
│       ├── base.py               # Experiment & Portfolio classes
│       ├── experiment_001_cala_fundamentals.py   # Example
│       ├── experiment_demo_simple.py             # Demo (no API)
│       └── my_strategy.py        # User strategies
├── cache/                        # Cached runs (JSON)
│   └── experiment_<name>_run_<idx>.json
└── results/                      # Test summaries (JSON)
    └── experiment_<name>_test_results.json
```

## Key Design Decisions

### 1. **Pluggable Data Sources**
   - DataSource interface allows adding new sources (yfinance, SEC, etc.)
   - Experiments declare which sources they use
   - Decouples research logic from data access

### 2. **Experiment Discovery via Module Import**
   - Scans `src/experiments/*.py` for Experiment subclasses
   - Allows users to add strategies without modifying CLI
   - File naming flexible (not required to match "experiment_*")

### 3. **Caching by Run Index**
   - Each run cached separately: `<exp>_run_0.json`, `<exp>_run_1.json`, etc.
   - Fast iteration: re-running only recomputes uncached runs
   - `--force` flag skips cache if needed
   - Supports reproducible testing (same run index = same file)

### 4. **Aggregate Metrics = Mean ± StdDev**
   - Non-deterministic experiments (LLM) run N times
   - Metrics aggregated across runs (mean, stddev)
   - Primary metric: portfolio total value
   - Descriptive metrics: concentration, stock count, etc.
   - **TODO**: Explicability (per-stock rationale, sources)

### 5. **Portfolio Normalization**
   - Automatically adjusts for rounding errors ($0.01 increments)
   - Ensures exact $1M total while respecting constraints
   - Experiments just allocate; framework enforces constraints

### 6. **CLI over REST API**
   - User-friendly commands (create, test, submit, list)
   - Local caching and testing before submission
   - Single point of entry: `uv run python main.py <command>`

## Extensibility Points

1. **New Data Source**: Inherit from DataSource in `src/data_sources/`
2. **New Experiment**: Create file in `src/experiments/` with Experiment subclass
3. **Custom Metrics**: Extend `backtester._compute_metrics()`
4. **New CLI Command**: Add method to CLI group in `src/cli.py`

## Testing Strategy

- **Unit-level**: Validate each component (Portfolio, DataSource, Cache)
- **Integration-level**: Test full CLI workflows (create → test → submit)
- **Regression-level**: Cache ensures consistent results across runs
