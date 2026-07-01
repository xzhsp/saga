from pathlib import Path

from agent_service.media_assets.cover import generate_cover_from_template


_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def test_generate_cover_writes_valid_png(tmp_path: Path):
    cover = generate_cover_from_template(
        title="Saga: Resident Desktop Agent",
        output_dir=tmp_path,
        width=600,
        height=300,
    )

    out_path = Path(cover.path)
    assert out_path.exists()
    assert out_path.read_bytes()[:8] == _PNG_MAGIC
    assert cover.source == "template_generated"
    assert cover.width == 600
    assert cover.height == 300


def test_generate_cover_uses_supplied_filename(tmp_path: Path):
    cover = generate_cover_from_template(
        title="t",
        output_dir=tmp_path,
        filename="custom-cover.png",
    )

    assert Path(cover.path).name == "custom-cover.png"


def test_generate_cover_handles_empty_title(tmp_path: Path):
    cover = generate_cover_from_template(title="", output_dir=tmp_path)

    out_path = Path(cover.path)
    assert out_path.exists()
    assert out_path.stat().st_size > 0
