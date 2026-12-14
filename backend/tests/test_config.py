import pytest

from app.core.config import Settings
from app.services import storage_provider
from app.services.storage_provider import StorageNotConfiguredError


@pytest.mark.parametrize("environment_key", ["APP_ENV", "ENVIRONMENT"])
def test_production_environment_disables_local_storage(monkeypatch, environment_key):
    settings = Settings(_env_file=None, **{environment_key: "production"})
    monkeypatch.setattr(storage_provider, "get_settings", lambda: settings)

    with pytest.raises(StorageNotConfiguredError, match="Local storage is disabled"):
        storage_provider.get_storage_provider()


def test_environment_name_prefers_app_env_when_both_are_set():
    settings = Settings(_env_file=None, APP_ENV="production", ENVIRONMENT="development")

    assert settings.env_name == "production"


def test_embedding_dimension_matches_pgvector_schema_default():
    assert Settings.model_fields["gemini_embedding_dimension"].default == 3072
