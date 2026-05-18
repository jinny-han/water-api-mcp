import pytest
from water_api_mcp.config import Config


def test_from_env_reads_all_three_keys(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "h-key")
    monkeypatch.setenv("GIMS_API_KEY", "g-key")
    monkeypatch.setenv("KWATER_API_KEY", "k-key")

    config = Config.from_env()

    assert config.hrfco_api_key == "h-key"
    assert config.gims_api_key == "g-key"
    assert config.kwater_api_key == "k-key"


def test_from_env_missing_keys_become_none(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    for var in ("HRFCO_API_KEY", "GIMS_API_KEY", "KWATER_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    config = Config.from_env()

    assert config.hrfco_api_key is None
    assert config.gims_api_key is None
    assert config.kwater_api_key is None


def test_available_sites_reflects_present_keys(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "h-key")
    monkeypatch.delenv("GIMS_API_KEY", raising=False)
    monkeypatch.setenv("KWATER_API_KEY", "k-key")

    config = Config.from_env()

    assert config.available_sites() == {"hrfco", "kwater"}


def test_from_env_empty_string_treated_as_missing(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "")
    monkeypatch.delenv("GIMS_API_KEY", raising=False)
    monkeypatch.delenv("KWATER_API_KEY", raising=False)

    config = Config.from_env()

    assert config.hrfco_api_key is None


# ---- .env 동작 검증 (no_dotenv를 일부러 안 씀) -------------------------------


def test_dotenv_file_is_loaded_from_cwd(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    """현재 작업 디렉토리에 .env 파일이 있으면 자동으로 로드된다."""
    env_file = tmp_path / ".env"
    env_file.write_text("HRFCO_API_KEY=from-dotenv\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    for var in ("HRFCO_API_KEY", "GIMS_API_KEY", "KWATER_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    config = Config.from_env()

    assert config.hrfco_api_key == "from-dotenv"


def test_existing_env_var_wins_over_dotenv(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    """OS 환경변수가 이미 설정돼 있으면 .env 값이 그것을 덮어쓰지 않는다.

    Claude Desktop 설정의 `env` 필드처럼 호출자가 명시적으로 전달한 값이
    .env 파일에 의해 silently 변경되는 사고를 막는다.
    """
    env_file = tmp_path / ".env"
    env_file.write_text("HRFCO_API_KEY=from-dotenv\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HRFCO_API_KEY", "from-os-env")

    config = Config.from_env()

    assert config.hrfco_api_key == "from-os-env"


def test_missing_dotenv_is_silently_ignored(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    """현재 디렉토리에 .env가 없어도 예외가 발생하지 않는다."""
    monkeypatch.chdir(tmp_path)  # 빈 임시 디렉토리, .env 없음
    for var in ("HRFCO_API_KEY", "GIMS_API_KEY", "KWATER_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    config = Config.from_env()  # 예외 없이 반환되어야 함

    assert config.hrfco_api_key is None
