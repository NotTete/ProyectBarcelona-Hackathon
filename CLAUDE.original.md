# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

CALA Hackathon: "Lobster of Wall Street: AI Version". Build AI agent allocating $1M across ≥50 NASDAQ stocks (min $5k each), beats S&P 500 baseline. Use CALA API only. Prices locked April 15, 2025.

## Common Commands

```bash
# Setup
uv init ProjectBarcelona
uv add anthropic requests click python-dotenv

# List all experiments
uv run python main.py list-experiments

# Create new experiment scaffold
uv run python main.py create <name>

# Test experiment (5 runs default, caches results)
uv run python main.py test <name>
uv run python main.py test <name> --runs 10 --force  # force re-run

# Submit to leaderboard
uv run python main.py submit <name> --agent MyAgent --version 1.0

# Help
uv run python main.py --help
```

## Architecture

**Layer 1: Data Sources** (`src/data_sources/`)
- `base.py` — DataSource interface (pluggable)
- `cala.py` — CALA REST wrapper (knowledge_query, knowledge_search, entity_search, retrieve_entity)
- Future: yfinance.py, sec.py, etc.

**Layer 2: Experiments** (`src/experiments/`)
- `base.py` — Experiment interface + Portfolio dataclass
- User strategies implement `run() → Portfolio`
- Auto-discovered from `src/experiments/experiment_*.py` (and `<name>.py`)
- Examples: `experiment_001_cala_fundamentals.py`, `experiment_demo_simple.py`

**Layer 3: Constraints & Validation** (`src/portfolio.py`)
- `PortfolioValidator.validate(allocations)` — check constraints
- `PortfolioValidator.normalize(allocations)` — auto-adjust to exact $1M
- Constraints: $1M total, min 50 stocks, min $5k per stock

**Layer 4: Persistence** (`src/cache.py`)
- Cache per-run: `cache/<exp>_run_<idx>.json`
- Cache test summary: `results/<exp>_test_results.json`
- `ExperimentCache.get_run() / save_run()`

**Layer 5: Backtesting** (`src/backtester.py`)
- Run experiment N times (non-deterministic support)
- Check cache first (skip unless `--force`)
- Validate each run
- Aggregate metrics: mean ± stddev across runs
- Save results to cache

**Layer 6: Submission** (`src/submission.py`)
- POST portfolio to leaderboard API
- Fallback endpoint logic included

**Layer 7: CLI** (`src/cli.py`)
- Discover experiments via module import
- Orchestrate: create / test / submit / list-experiments
- Uses Click framework

**Layer 8: Config** (`src/config.py`)
- Load `.env`: CALA_API_KEY, ANTHROPIC_API_KEY, TEAM_SLUG
- Constants: TOTAL_BUDGET, MIN_STOCKS, MIN_PER_STOCK
- Dir paths: CACHE_DIR, RESULTS_DIR

## Key Design Decisions

1. **Experiment Discovery**: Scan `src/experiments/*.py` for Experiment subclasses at runtime. Allows users to add strategies without modifying CLI.

2. **Pluggable Data Sources**: DataSource interface decouples research logic from API access. CALA is one implementation; others (yfinance, SEC) are drop-in.

3. **Caching by Run Index**: Each run cached separately (`run_0.json`, `run_1.json`). Fast iteration—re-test skips cached runs unless `--force`.

4. **Aggregate Metrics = Mean ± StdDev**: Non-deterministic experiments (LLM) run N times. Primary metric: portfolio total value. Descriptive: concentration, stock count, etc. **TODO**: Explicability (per-stock rationale).

5. **Portfolio Auto-Normalization**: Experiments just allocate; framework enforces exact $1M total + 50 stocks via `PortfolioValidator.normalize()`. Handles $0.01 rounding errors.

6. **Constraint Validation**: Every portfolio validated before cache/submit. Error on violation (raise, don't silent-fix).

## Data Flow for Key Commands

### `create <name>`
```
CLI.create() → scaffold template → write to src/experiments/<name>.py
User edits file → class inherits Experiment, implements run()
```

### `test <name>`
```
CLI.test() → discover_experiments() → import src/experiments/<name>.py
Backtester.run(num_runs=5)
  for each run:
    cached = ExperimentCache.get_run() → if found & not --force: use
    else: portfolio = experiment.run()
    validate(portfolio) → raise if invalid
    metrics = compute_metrics(portfolio)
    ExperimentCache.save_run(portfolio, metrics)
aggregate() → mean, stdev
ExperimentCache.save_test_results()
```

### `submit <name>`
```
CLI.submit() → ExperimentCache.get_run(exp_name, run_idx)
load Portfolio → validate → PortfolioSubmitter.submit()
POST to leaderboard /api/submit or /api/v1/submissions (fallback)
```

## Adding Features

### New Data Source
1. Create `src/data_sources/<name>.py`
2. Inherit from DataSource
3. Implement `query()`
4. Use in experiments: `self.<name> = MySource()` → `self.data_sources = [self.<name>]`

### New Experiment
1. Create `src/experiments/<name>.py`
2. Define class inheriting from Experiment
3. Set `name`, `version`, implement `run() → Portfolio`
4. Auto-discovered by CLI

### New CLI Command
1. Add method to CLI group in `src/cli.py`
2. Decorate with `@cli.command()`
3. Use Click for args/options

### New Metric
1. Extend `backtester._compute_metrics(portfolio)` → add key to dict
2. Metric auto-aggregated (mean/stdev) in `backtester.run()`

## File Locations

| File | Purpose |
|------|---------|
| `.env` | API keys (CALA_API_KEY, ANTHROPIC_API_KEY, TEAM_SLUG) |
| `src/config.py` | Constants, env loading |
| `src/cli.py` | Commands: create, test, submit, list-experiments |
| `src/data_sources/cala.py` | CALA REST wrapper |
| `src/experiments/base.py` | Experiment & Portfolio interfaces |
| `src/portfolio.py` | Validation + normalization |
| `src/cache.py` | JSON persistence |
| `src/backtester.py` | Run N times, aggregate |
| `src/submission.py` | Leaderboard POST |
| `cache/` | `<exp>_run_<idx>.json` (cached runs) |
| `results/` | `<exp>_test_results.json` (summaries) |

## Documentation

- `README.md` — Overview, quick start
- `GETTING_STARTED.md` — Setup + first submission walkthrough
- `WRITING_EXPERIMENTS.md` — How to write strategies + examples
- `ARCHITECTURE.md` — Deep dive on design + extensibility

## Constraints (Enforced)

- **Total**: Exactly $1,000,000 (auto-normalized)
- **Min stocks**: 50
- **Min per stock**: $5,000
- **Max per stock**: Flexible (≤ total after minimums)

Validation in `src/portfolio.py`. Raise if violated.

## Testing

- No unit tests yet (TODO)
- Manual testing: `uv run python main.py test experiment_demo_simple` (no API calls, instant feedback)
- Caching: re-run same command → loads from cache (verify persistence works)
- Integration: `create` → `test` → `list-experiments` (full CLI flow)

## Notes

- **Leaderboard API**: Exact endpoint not fully documented. Submission.py tries `/api/submit` then falls back to `/api/v1/submissions`
- **Non-deterministic**: LLM-based experiments vary. Run ≥5 times for reliable metrics
- **Primary metric**: Portfolio total value (what leaderboard measures)
- **Explicability**: TODO. Store per-stock rationale + sources in Portfolio.metadata for future use
