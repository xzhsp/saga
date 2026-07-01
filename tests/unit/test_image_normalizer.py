from agent_service.media_assets.normalizer import normalize_user_images


def test_normalize_user_images_fills_defaults():
    result = normalize_user_images(
        [
            {"path": "/tmp/a.png"},
            {"path": "/tmp/b.png", "role": "cover", "source": "user_supplied"},
        ]
    )

    assert len(result) == 2
    assert result[0].role == "body"
    assert result[0].source == "user_supplied"
    assert result[0].asset_id.startswith("img_")
    assert result[1].role == "cover"


def test_normalize_user_images_drops_entries_without_path():
    result = normalize_user_images([{"role": "body"}, {"path": ""}, None])

    assert result == []


def test_normalize_user_images_preserves_supplied_asset_id():
    result = normalize_user_images([{"asset_id": "preset", "path": "/tmp/a.png"}])

    assert result[0].asset_id == "preset"


def test_normalize_user_images_handles_none_input():
    assert normalize_user_images(None) == []
