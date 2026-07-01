"""Developer smoke for the media assets pipeline.

Usage:
    PYTHONPATH=services/agent_service/src \
      python scripts/media_assets_smoke.py \
        --title "Test cover" \
        --source-url https://example.com/article \
        --user-image /tmp/img.png \
        --artifact-root artifacts/media-smoke
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from agent_service.media_assets.pipeline import build_default_media_pipeline


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--title", required=True)
    parser.add_argument("--source-url", default=None)
    parser.add_argument("--user-image", action="append", default=[])
    parser.add_argument("--artifact-root", default="artifacts/media-smoke")
    parser.add_argument("--enable-template-cover", action="store_true")
    args = parser.parse_args()

    pipeline = build_default_media_pipeline(
        Path(args.artifact_root),
        enable_template_cover=args.enable_template_cover or None,
    )
    media = pipeline.assemble(
        title=args.title,
        user_images=[{"path": p} for p in args.user_image],
        source_url=args.source_url,
    )

    print(
        json.dumps(
            {
                "body_images": [
                    {
                        "asset_id": img.asset_id,
                        "path": img.path,
                        "source": img.source,
                        "role": img.role,
                        "source_url": img.source_url,
                    }
                    for img in media.body_images
                ],
                "cover": (
                    {"path": media.cover.path, "source": media.cover.source}
                    if media.cover
                    else None
                ),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
