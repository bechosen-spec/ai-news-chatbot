import json
from pathlib import Path

from backend.app.core.config import Settings


def test_comma_separated_allowed_origins(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://a.example, https://b.example")
    assert Settings().allowed_origins == ["https://a.example", "https://b.example"]


def test_serverless_defaults_keep_database_pool_bounded():
    settings = Settings()
    assert settings.db_pool_size == 1
    assert settings.db_max_overflow == 0


def test_vercel_function_explicitly_includes_verified_svm_artifact():
    repository_root = Path(__file__).resolve().parents[2]
    config = json.loads((repository_root / "vercel.json").read_text())
    function = config["functions"]["backend/app/main.py"]

    assert function["includeFiles"] == "ml/artifacts/{selected_model.joblib,model_metadata.json}"
    assert (repository_root / "ml/artifacts/selected_model.joblib").is_file()
    assert (repository_root / "ml/artifacts/model_metadata.json").is_file()
