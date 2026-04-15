import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Paths
PROJECT_ROOT = Path(__file__).parent.parent
CACHE_DIR = PROJECT_ROOT / "cache"
RESULTS_DIR = PROJECT_ROOT / "results"

# Create directories if they don't exist
CACHE_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)

# API Keys and credentials
CALA_API_KEY = os.getenv("CALA_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
TEAM_SLUG = os.getenv("TEAM_SLUG", "")
LEADERBOARD_URL = os.getenv("LEADERBOARD_URL", "https://different-cormorant-663.convex.site")

# CALA API Configuration
CALA_BASE_URL = "https://api.cala.ai/v1"
CALA_MCP_URL = "https://api.cala.ai/mcp"

# Portfolio constraints
TOTAL_BUDGET = 1_000_000
MIN_STOCKS = 50
MIN_PER_STOCK = 5_000
MAX_PER_STOCK = TOTAL_BUDGET - (MIN_STOCKS - 1) * MIN_PER_STOCK  # Leave room for others

# Backtesting
DEFAULT_TEST_RUNS = 5

# Validation warnings (not assertions, so CLI still works for scaffolding)
if not CALA_API_KEY:
    import sys
    print("Warning: CALA_API_KEY not set in .env", file=sys.stderr)
if not ANTHROPIC_API_KEY:
    import sys
    print("Warning: ANTHROPIC_API_KEY not set in .env", file=sys.stderr)
if not TEAM_SLUG:
    import sys
    print("Warning: TEAM_SLUG not set in .env", file=sys.stderr)
