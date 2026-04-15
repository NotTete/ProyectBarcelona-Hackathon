"""Business logic for portfolio management — no UI framework dependency."""

import difflib
from pathlib import Path
from importlib import import_module
from src.config import PROJECT_ROOT
from src.cache import ExperimentCache
from src.portfolio import PortfolioValidator


def discover_experiments() -> dict:
    """Discover all available experiments by scanning src/experiments/."""
    experiments_dir = PROJECT_ROOT / "src" / "experiments"
    experiments = {}

    for exp_file in experiments_dir.glob("*.py"):
        if exp_file.name in ("base.py", "__init__.py"):
            continue

        module_name = exp_file.stem
        try:
            module = import_module(f"src.experiments.{module_name}")
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if (
                    isinstance(attr, type) and
                    attr_name != "Experiment" and
                    hasattr(attr, "name") and
                    hasattr(attr, "run")
                ):
                    experiments[module_name] = attr
        except ImportError as e:
            raise RuntimeError(f"Failed to load {module_name}: {e}")

    return experiments


def fuzzy_match(name: str, candidates: list[str]) -> tuple[str | None, list[str]]:
    """Return (exact_or_unique_match, close_matches)."""
    substr = [c for c in candidates if name in c]
    if len(substr) == 1:
        return substr[0], []
    if len(substr) > 1:
        return None, substr

    close = difflib.get_close_matches(name, candidates, n=5, cutoff=0.4)
    return None, close


def create_experiment(name: str) -> Path:
    """Create new experiment scaffold. Returns path to created file."""
    exp_file = PROJECT_ROOT / "src" / "experiments" / f"{name}.py"
    if exp_file.exists():
        raise FileExistsError(f"{exp_file} already exists")

    class_name = "".join(word.capitalize() for word in name.split("_"))

    template = f'''from src.experiments.base import Experiment, Portfolio
from src.data_sources.cala import CALADataSource
from src.portfolio import PortfolioValidator
from src.config import TOTAL_BUDGET, MIN_PER_STOCK, MIN_STOCKS


class {class_name}(Experiment):
    """
    Auto-generated experiment: {name}

    Strategy:
    - TODO: Describe your research strategy here
    """

    name = "{name}"
    version = "0.1"

    def __init__(self):
        self.cala = CALADataSource()
        self.data_sources = [self.cala]

    def run(self) -> Portfolio:
        """Execute the strategy once."""
        # TODO: Implement your portfolio allocation logic

        num_stocks = MIN_STOCKS
        amount_per_stock = TOTAL_BUDGET / num_stocks

        allocations = {{}}
        for i in range(num_stocks):
            ticker = f"STOCK{{i:02d}}"  # Placeholder
            allocations[ticker] = amount_per_stock

        allocations = PortfolioValidator.normalize(allocations)

        return Portfolio(
            allocations=allocations,
            total=sum(allocations.values()),
            num_stocks=len(allocations),
            metadata={{"strategy": "{name}"}}
        )
'''

    exp_file.write_text(template)
    return exp_file


def get_experiment_instance(name: str, experiments: dict):
    """Get experiment instance by name with fuzzy matching."""
    names = list(experiments.keys())

    if name in experiments:
        return name, experiments[name]()

    match, candidates = fuzzy_match(name, names)
    if match:
        return match, experiments[match]()

    if candidates:
        raise ValueError(f"No exact match for '{name}'. Did you mean: {', '.join(candidates)}?")
    raise ValueError(f"No experiment matching '{name}'")
