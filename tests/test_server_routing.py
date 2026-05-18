import pytest

from water_api_mcp.config import Config
from water_api_mcp.server import build_mcp
from tests.conftest import tool_names


def test_all_keys_present_registers_eleven_tools() -> None:
    config = Config(
        hrfco_api_key="h",
        gims_api_key="g",
        kwater_api_key="k",
    )
    mcp = build_mcp(config, site="all")
    names = tool_names(mcp)
    assert len(names) == 11
    assert {n for n in names if n.startswith("hrfco_")} == {
        "hrfco_list_stations",
        "hrfco_get_waterlevel",
        "hrfco_get_rainfall",
        "hrfco_get_dam",
        "hrfco_get_weir",
        "hrfco_get_floodforecast",
    }
    assert {n for n in names if n.startswith("gims_")} == {
        "gims_list_stations",
        "gims_get_groundwater_level",
        "gims_get_water_quality",
    }
    assert {n for n in names if n.startswith("kwater_")} == {
        "kwater_search_datasets",
        "kwater_get_dataset",
    }


def test_no_site_arg_is_same_as_all() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", kwater_api_key="k")
    mcp = build_mcp(config)  # default site="all"
    names = tool_names(mcp)
    assert len(names) == 11


def test_site_hrfco_only_registers_six() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", kwater_api_key="k")
    mcp = build_mcp(config, site="hrfco")
    names = tool_names(mcp)
    assert len(names) == 6
    assert all(n.startswith("hrfco_") for n in names)


def test_site_gims_only_registers_three() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", kwater_api_key="k")
    mcp = build_mcp(config, site="gims")
    names = tool_names(mcp)
    assert len(names) == 3
    assert all(n.startswith("gims_") for n in names)


def test_site_kwater_only_registers_two() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", kwater_api_key="k")
    mcp = build_mcp(config, site="kwater")
    names = tool_names(mcp)
    assert len(names) == 2
    assert all(n.startswith("kwater_") for n in names)


def test_missing_gims_key_skips_gims_tools(
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = Config(hrfco_api_key="h", gims_api_key=None, kwater_api_key="k")
    mcp = build_mcp(config, site="all")
    names = tool_names(mcp)
    assert not any(n.startswith("gims_") for n in names)
    # Still has HRFCO (6) + K-water (2) = 8
    assert len(names) == 8
    stderr = capsys.readouterr().err
    assert "GIMS_API_KEY" in stderr


def test_missing_all_keys_yields_empty_mcp(
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = Config(
        hrfco_api_key=None, gims_api_key=None, kwater_api_key=None
    )
    mcp = build_mcp(config, site="all")
    names = tool_names(mcp)
    assert names == set()
    stderr = capsys.readouterr().err
    assert "HRFCO_API_KEY" in stderr
    assert "GIMS_API_KEY" in stderr
    assert "KWATER_API_KEY" in stderr


def test_unknown_site_raises() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", kwater_api_key="k")
    with pytest.raises(ValueError, match="unknown site"):
        build_mcp(config, site="bogus")
