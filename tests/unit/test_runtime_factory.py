from agent_service.publishing_runtime.factory import build_default_factory
from agent_service.publishing_runtime.playwright_runtime import (
    PlaywrightPublishingRuntime,
)
from agent_service.publishing_runtime.runtime import PublishingRuntime


def test_factory_defaults_to_simulator():
    factory = build_default_factory()

    instance = factory()

    assert isinstance(instance, PublishingRuntime)


def test_factory_returns_playwright_when_requested(tmp_path):
    factory = build_default_factory(
        runtime_kind="playwright",
        user_data_dir=tmp_path / "profile",
    )

    instance = factory()

    assert isinstance(instance, PlaywrightPublishingRuntime)


def test_factory_reads_env(monkeypatch, tmp_path):
    monkeypatch.setenv("SAGA_PUBLISHING_RUNTIME", "playwright")
    monkeypatch.setenv("SAGA_PLAYWRIGHT_USER_DATA", str(tmp_path / "p"))

    factory = build_default_factory()
    instance = factory()

    assert isinstance(instance, PlaywrightPublishingRuntime)
