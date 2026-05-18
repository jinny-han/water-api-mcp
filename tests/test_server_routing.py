import pytest

from water_api_mcp.config import Config
from water_api_mcp.server import build_mcp


def test_all_keys_present_registers_ten_tools() -> None:
    config = Config(
        hrfco_api_key="h",
        gims_api_key="g",
        kwater_api_key="k",
    )
    mcp = build_mcp(config, site="all")
    names = {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]
    assert len(names) == 10
    assert {n for n in names if n.startswith("hrfco_")} == {
        "hrfco_list_stations",
        "hrfco_get_waterlevel",
        "hrfco_get_rainfall",
        "hrfco_get_dam",
        "hrfco_get_weir",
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
    names = {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]
    assert len(names) == 10


def test_site_hrfco_only_registers_five() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", kwater_api_key="k")
    mcp = build_mcp(config, site="hrfco")
    names = {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]
    assert len(names) == 5
    assert all(n.startswith("hrfco_") for n in names)


def test_site_gims_only_registers_three() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", kwater_api_key="k")
    mcp = build_mcp(config, site="gims")
    names = {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]
    assert len(names) == 3
    assert all(n.startswith("gims_") for n in names)


def test_site_kwater_only_registers_two() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", kwater_api_key="k")
    mcp = build_mcp(config, site="kwater")
    names = {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]
    assert len(names) == 2
    assert all(n.startswith("kwater_") for n in names)


def test_missing_gims_key_skips_gims_tools(
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = Config(hrfco_api_key="h", gims_api_key=None, kwater_api_key="k")
    mcp = build_mcp(config, site="all")
    names = {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]
    assert not any(n.startswith("gims_") for n in names)
    # Still has HRFCO (5) + K-water (2) = 7
    assert len(names) == 7
    stderr = capsys.readouterr().err
    assert "GIMS_API_KEY" in stderr


def test_missing_all_keys_yields_empty_mcp(
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = Config(
        hrfco_api_key=None, gims_api_key=None, kwater_api_key=None
    )
    mcp = build_mcp(config, site="all")
    names = {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]
    assert names == set()
    stderr = capsys.readouterr().err
    assert "HRFCO_API_KEY" in stderr
    assert "GIMS_API_KEY" in stderr
    assert "KWATER_API_KEY" in stderr


def test_unknown_site_raises() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", kwater_api_key="k")
    with pytest.raises(ValueError, match="unknown site"):
        build_mcp(config, site="bogus")
