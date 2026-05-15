import pytest
from water_api_mcp.config import Config


def test_from_env_reads_all_three_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "h-key")
    monkeypatch.setenv("GIMS_API_KEY", "g-key")
    monkeypatch.setenv("KWATER_API_KEY", "k-key")

    config = Config.from_env()

    assert config.hrfco_api_key == "h-key"
    assert config.gims_api_key == "g-key"
    assert config.kwater_api_key == "k-key"


def test_from_env_missing_keys_become_none(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ("HRFCO_API_KEY", "GIMS_API_KEY", "KWATER_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    config = Config.from_env()

    assert config.hrfco_api_key is None
    assert config.gims_api_key is None
    assert config.kwater_api_key is None


def test_available_sites_reflects_present_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "h-key")
    monkeypatch.delenv("GIMS_API_KEY", raising=False)
    monkeypatch.setenv("KWATER_API_KEY", "k-key")

    config = Config.from_env()

    assert config.available_sites() == {"hrfco", "kwater"}


def test_from_env_empty_string_treated_as_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "")
    monkeypatch.delenv("GIMS_API_KEY", raising=False)
    monkeypatch.delenv("KWATER_API_KEY", raising=False)

    config = Config.from_env()

    assert config.hrfco_api_key is None
