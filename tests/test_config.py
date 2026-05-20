import pytest
from water_api_mcp.config import Config


def test_from_env_reads_all_keys(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "h-key")
    monkeypatch.setenv("GIMS_API_KEY", "g-key")
    monkeypatch.setenv("DATA_GO_KR_API_KEY", "d-key")

    config = Config.from_env()

    assert config.hrfco_api_key == "h-key"
    assert config.gims_api_key == "g-key"
    assert config.data_go_kr_api_key == "d-key"


def test_from_env_missing_keys_become_none(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    for var in ("HRFCO_API_KEY", "GIMS_API_KEY", "DATA_GO_KR_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    config = Config.from_env()

    assert config.hrfco_api_key is None
    assert config.gims_api_key is None
    assert config.data_go_kr_api_key is None


def test_available_sites_hrfco_and_gims_only(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "h")
    monkeypatch.setenv("GIMS_API_KEY", "g")
    monkeypatch.delenv("DATA_GO_KR_API_KEY", raising=False)

    config = Config.from_env()

    assert config.available_sites() == {"hrfco", "gims"}


def test_available_sites_data_go_kr_unlocks_five_sites(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    """DATA_GO_KR_API_KEY 하나로 5개 사이트(kwater/nier/drought/sewage/waterworks)
    모두 활성화된다."""
    monkeypatch.delenv("HRFCO_API_KEY", raising=False)
    monkeypatch.delenv("GIMS_API_KEY", raising=False)
    monkeypatch.setenv("DATA_GO_KR_API_KEY", "d")

    config = Config.from_env()

    assert config.available_sites() == {
        "kwater", "nier", "drought", "sewage", "waterworks"
    }


def test_available_sites_all_keys_present(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "h")
    monkeypatch.setenv("GIMS_API_KEY", "g")
    monkeypatch.setenv("DATA_GO_KR_API_KEY", "d")

    config = Config.from_env()

    assert config.available_sites() == {
        "hrfco", "gims", "kwater", "nier", "drought", "sewage", "waterworks"
    }


def test_available_sites_empty_when_no_keys(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    for var in ("HRFCO_API_KEY", "GIMS_API_KEY", "DATA_GO_KR_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    config = Config.from_env()

    assert config.available_sites() == set()


def test_from_env_empty_string_treated_as_missing(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "")
    monkeypatch.delenv("GIMS_API_KEY", raising=False)
    monkeypatch.delenv("DATA_GO_KR_API_KEY", raising=False)

    config = Config.from_env()

    assert config.hrfco_api_key is None


# ---- key_status (water_api_status 도구용) ------------------------------------


def test_key_status_reports_configured_flag_and_apply_url() -> None:
    """key_status는 키별 설정 여부 + 발급 URL + 사이트 한글명을 반환한다."""
    config = Config(hrfco_api_key="h", gims_api_key=None, data_go_kr_api_key=None)
    status = {s["env_var"]: s for s in config.key_status()}

    assert status["HRFCO_API_KEY"]["configured"] is True
    assert status["GIMS_API_KEY"]["configured"] is False
    assert status["DATA_GO_KR_API_KEY"]["configured"] is False

    # 발급 URL 존재
    assert status["DATA_GO_KR_API_KEY"]["apply_url"].startswith("https://")
    # data.go.kr 키는 5개 사이트를 활성화 (한글명 매핑)
    assert len(status["DATA_GO_KR_API_KEY"]["sites"]) == 5
    assert "kwater" in status["DATA_GO_KR_API_KEY"]["sites"]


def test_key_status_covers_all_three_keys() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", data_go_kr_api_key="d")
    env_vars = {s["env_var"] for s in config.key_status()}
    assert env_vars == {"HRFCO_API_KEY", "GIMS_API_KEY", "DATA_GO_KR_API_KEY"}
    assert all(s["configured"] for s in config.key_status())


# ---- .env 동작 검증 ----------------------------------------------------------


def test_dotenv_file_is_loaded_from_cwd(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("HRFCO_API_KEY=from-dotenv\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    for var in ("HRFCO_API_KEY", "GIMS_API_KEY", "DATA_GO_KR_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    config = Config.from_env()

    assert config.hrfco_api_key == "from-dotenv"


def test_existing_env_var_wins_over_dotenv(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("HRFCO_API_KEY=from-dotenv\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HRFCO_API_KEY", "from-os-env")

    config = Config.from_env()

    assert config.hrfco_api_key == "from-os-env"


def test_missing_dotenv_is_silently_ignored(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    monkeypatch.chdir(tmp_path)
    for var in ("HRFCO_API_KEY", "GIMS_API_KEY", "DATA_GO_KR_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    config = Config.from_env()

    assert config.hrfco_api_key is None
