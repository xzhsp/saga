"""Manual smoke for the LLM content brain.

Usage:

    OPENAI_API_KEY=sk-... \\
    PYTHONPATH=services/agent_service/src \\
        python scripts/llm_brain_smoke.py "原标题提示" path/to/article.txt

What it does:

1. reads the file at `path/to/article.txt`
2. asks the configured LLM brain to rewrite it into an Outline
3. pretty-prints the resulting title / summary / blocks

The brain falls back to the rule-based path if the LLM response is empty,
not JSON, or fails schema validation, so this script also confirms that
the fallback is wired correctly when credentials are missing.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from agent_service.content_pipeline.brain import RawInput
from agent_service.content_pipeline.brain_factory import build_default_brain_factory


def main() -> int:
    parser = argparse.ArgumentParser(description="LLM content brain smoke")
    parser.add_argument("title_hint")
    parser.add_argument("path")
    parser.add_argument("--brain-kind", default=None)
    args = parser.parse_args()

    content = Path(args.path).read_text(encoding="utf-8")
    brain = build_default_brain_factory(brain_kind=args.brain_kind)()
    outline = brain.analyze(
        RawInput(
            input_type="article_text",
            title_hint=args.title_hint,
            content=content,
        )
    )
    print(json.dumps(outline.model_dump(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
