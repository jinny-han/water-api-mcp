import pytest

from water_api_mcp.config import Config
from water_api_mcp.server import build_mcp
from tests.conftest import tool_names


def test_all_keys_present_registers_eighteen_tools() -> None:
    config = Config(
        hrfco_api_key="h",
        gims_api_key="g",
        data_go_kr_api_key="d",
    )
    mcp = build_mcp(config, site="all")
    names = tool_names(mcp)
    assert len(names) == 18

    # HRFCO 6 (Phase 1 + fldfct)
    assert {n for n in names if n.startswith("hrfco_")} == {
        "hrfco_list_stations",
        "hrfco_get_waterlevel",
        "hrfco_get_rainfall",
        "hrfco_get_dam",
        "hrfco_get_weir",
        "hrfco_get_floodforecast",
    }
    # Phase 2 6 사이트 × 2 = 12
    for prefix in ("gims", "kwater", "nier", "drought", "sewage", "waterworks"):
        assert {n for n in names if n.startswith(prefix + "_")} == {
            f"{prefix}_search_datasets",
            f"{prefix}_get_dataset",
        }


def test_no_site_arg_is_same_as_all() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", data_go_kr_api_key="d")
    mcp = build_mcp(config)
    assert len(tool_names(mcp)) == 18


def test_site_gims_only_two_tools() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", data_go_kr_api_key="d")
    mcp = build_mcp(config, site="gims")
    names = tool_names(mcp)
    assert names == {"gims_search_datasets", "gims_get_dataset"}


def test_site_nier_only_two_tools() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", data_go_kr_api_key="d")
    mcp = build_mcp(config, site="nier")
    names = tool_names(mcp)
    assert names == {"nier_search_datasets", "nier_get_dataset"}


def test_site_hrfco_only_registers_six() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", data_go_kr_api_key="d")
    mcp = build_mcp(config, site="hrfco")
    names = tool_names(mcp)
    assert len(names) == 6
    assert all(n.startswith("hrfco_") for n in names)


def test_missing_data_go_kr_key_skips_five_sites(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """DATA_GO_KR_API_KEY 누락 시 K-water/NIER/가뭄/하수도/상수도 모두 비활성."""
    config = Config(hrfco_api_key="h", gims_api_key="g", data_go_kr_api_key=None)
    mcp = build_mcp(config, site="all")
    names = tool_names(mcp)
    for prefix in ("kwater", "nier", "drought", "sewage", "waterworks"):
        assert not any(n.startswith(prefix + "_") for n in names)
    # HRFCO 6 + GIMS 2 = 8 남음
    assert len(names) == 8
    stderr = capsys.readouterr().err
    assert "DATA_GO_KR_API_KEY" in stderr


def test_missing_gims_key_skips_gims(
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = Config(hrfco_api_key="h", gims_api_key=None, data_go_kr_api_key="d")
    mcp = build_mcp(config, site="all")
    names = tool_names(mcp)
    assert not any(n.startswith("gims_") for n in names)
    stderr = capsys.readouterr().err
    assert "GIMS_API_KEY" in stderr


def test_missing_all_keys_yields_empty_mcp(
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = Config(hrfco_api_key=None, gims_api_key=None, data_go_kr_api_key=None)
    mcp = build_mcp(config, site="all")
    assert tool_names(mcp) == set()
    stderr = capsys.readouterr().err
    assert "HRFCO_API_KEY" in stderr
    assert "GIMS_API_KEY" in stderr
    assert "DATA_GO_KR_API_KEY" in stderr


def test_unknown_site_raises() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", data_go_kr_api_key="d")
    with pytest.raises(ValueError, match="unknown site"):
        build_mcp(config, site="bogus")
