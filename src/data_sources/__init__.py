"""Data sources package.

Primary export: CALADataSource — the verified entity graph API client.
Also exports DataSourceError for callers that need to catch API errors.
"""

from .base import DataSource, DataSourceError
from .cala import CALADataSource
from .universe import UniverseDataSource

__all__ = ["DataSource", "DataSourceError", "CALADataSource", "UniverseDataSource"]
