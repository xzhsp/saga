from pathlib import Path

from agent_service.media_assets.archive import ImageArchive


class _FakeBytesFetcher:
    def __init__(self, payloads: dict):
        self.payloads = payloads
        self.calls = 0

    def fetch(self, url: str):
        self.calls += 1
        return self.payloads[url]


def test_store_local_copies_file_into_archive(tmp_path: Path):
    src = tmp_path / "src.png"
    src.write_bytes(b"\x89PNG\r\n\x1a\nfake-bytes")

    archive = ImageArchive(tmp_path / "archive")
    asset = archive.store_local(src)

    assert asset is not None
    assert Path(asset.path).read_bytes() == src.read_bytes()
    assert asset.source == "user_supplied"
    assert asset.content_hash


def test_store_local_returns_none_for_missing_file(tmp_path: Path):
    archive = ImageArchive(tmp_path / "archive")
    assert archive.store_local(tmp_path / "nope.png") is None


def test_store_remote_downloads_once_per_content(tmp_path: Path):
    fetcher = _FakeBytesFetcher(
        {"https://example.com/a.png": (b"BINARY-A", "image/png")}
    )
    archive = ImageArchive(tmp_path / "archive", fetcher=fetcher)

    a1 = archive.store_remote("https://example.com/a.png")
    a2 = archive.store_remote("https://example.com/a.png")

    assert a1 is not None and a2 is not None
    assert a1.path == a2.path
    assert a1.content_hash == a2.content_hash
    assert Path(a1.path).read_bytes() == b"BINARY-A"


def test_store_remote_handles_fetch_failure(tmp_path: Path):
    class Broken:
        def fetch(self, url):
            raise RuntimeError("no network")

    archive = ImageArchive(tmp_path / "archive", fetcher=Broken())
    assert archive.store_remote("https://example.com/x.png") is None


def test_store_remote_uses_mime_for_suffix(tmp_path: Path):
    fetcher = _FakeBytesFetcher(
        {"https://example.com/a": (b"jpg-bytes", "image/jpeg; charset=binary")}
    )
    archive = ImageArchive(tmp_path / "archive", fetcher=fetcher)

    asset = archive.store_remote("https://example.com/a")
    assert asset is not None
    assert asset.path.endswith(".jpg")
