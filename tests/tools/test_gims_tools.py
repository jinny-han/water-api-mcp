from unittest.mock import MagicMock

import pytest
from mcp.server.fastmcp import FastMCP

from water_api_mcp.tools.gims import register_tools


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def fake_client() -> MagicMock:
    client = MagicMock()
    client.list_stations.return_value = {
        "items": [{"code": "GW001", "name": "서울 1호"}]
    }
    client.get_groundwater_level.return_value = {
        "items": [
            {"time": "20260101", "level_m": 5.1},
            {"time": "20260102", "level_m": 5.2},
        ]
    }
    client.get_water_quality.return_value = {
        "items": [{"year": "2026", "ph": 7.1}]
    }
    return client


def _get_tool_fn(mcp: FastMCP, name: str):
    # direct .fn() bypasses FastMCP dispatch to unit-test the shaping logic.
    return mcp._tool_manager.get_tool(name).fn  # type: ignore[attr-defined]


async def test_register_tools_adds_three_tools(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    tools = await mcp.list_tools()
    names = {t.name for t in tools}
    assert names == {
        "gims_list_stations",
        "gims_get_groundwater_level",
        "gims_get_water_quality",
    }


def test_list_stations_unwraps_items_and_forwards_region(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    fn = _get_tool_fn(mcp, "gims_list_stations")

    result = fn(region="대전")

    fake_client.list_stations.assert_called_once_with(region="대전")
    assert result == {
        "source": "gims",
        "data": [{"code": "GW001", "name": "서울 1호"}],
    }


def test_groundwater_level_applies_limit_and_marks_truncated(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    fn = _get_tool_fn(mcp, "gims_get_groundwater_level")

    result = fn(
        station_code="GW001", start="20260101", end="20260102", limit=1
    )

    fake_client.get_groundwater_level.assert_called_once_with(
        "GW001", "20260101", "20260102"
    )
    assert result["source"] == "gims"
    assert result["truncated"] is True
    assert len(result["data"]) == 1
    assert result["last_timestamp"] == "20260101"


def test_groundwater_level_rejects_non_positive_limit(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    fn = _get_tool_fn(mcp, "gims_get_groundwater_level")

    result = fn(
        station_code="GW001", start="20260101", end="20260102", limit=0
    )

    assert result["data"] == []
    assert result["truncated"] is True  # mock returned 2 items
    assert result["last_timestamp"] is None


def test_water_quality_unwraps_items(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    fn = _get_tool_fn(mcp, "gims_get_water_quality")

    result = fn(station_code="GW001", year="2026")

    fake_client.get_water_quality.assert_called_once_with("GW001", "2026")
    assert result == {
        "source": "gims",
        "data": [{"year": "2026", "ph": 7.1}],
    }
