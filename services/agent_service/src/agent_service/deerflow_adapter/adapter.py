from __future__ import annotations

from agent_service.content_pipeline.brain import ContentBrain, Outline, RawInput


class DeerFlowAdapter:
    """Wrap a ContentBrain behind the DeerFlow adapter boundary.

    For MVP this is a passthrough: it forwards calls to the underlying
    brain while keeping the import surface that future DeerFlow-specific
    logic will live behind. Replacing the body with a real DeerFlow call
    does not require touching any other module.
    """

    def __init__(self, brain: ContentBrain) -> None:
        self._brain = brain

    def analyze(self, raw: RawInput) -> Outline:
        return self._brain.analyze(raw)
