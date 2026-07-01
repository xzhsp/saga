"""DeerFlow adapter package.

Currently a thin placeholder that wraps an existing ContentBrain. When the
real DeerFlow 2 integration lands, the public surface here stays the same
so the rest of the system does not have to know.
"""

from agent_service.deerflow_adapter.adapter import DeerFlowAdapter

__all__ = ["DeerFlowAdapter"]
