from unittest.mock import MagicMock

import pytest
from mcp.server.fastmcp import FastMCP

from water_api_mcp.tools.hrfco import register_tools


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def fake_client() -> MagicMock:
    client = MagicMock()
    client.list_stations.return_value = {
        "content": [{"wlobscd": "1018640", "obsnm": "한강대교"}]
    }
    client.get_timeseries.return_value = {
        "content": [
            {"ymdhm": "202601010000", "wl": "1.23", "fw": "100"},
            {"ymdhm": "202601010100", "wl": "1.24", "fw": "101"},
        ]
    }
    client.get_floodforecast.return_value = {
        "content": [
            {
                "ANCDT": "202605181200",
                "OBSNM": "한강대교",
                "KIND": "주의보",
                "RVRNM": "한강",
            }
        ]
    }
    return client


def _get_tool_fn(mcp: FastMCP, name: str):
    # direct .fn() bypasses FastMCP dispatch to unit-test the shaping logic.
    return mcp._tool_manager.get_tool(name).fn  # type: ignore[attr-defined]


async def test_register_tools_adds_six_tools(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    tools = await mcp.list_tools()
    names = {t.name for t in tools}
    assert names == {
        "hrfco_list_stations",
        "hrfco_get_waterlevel",
        "hrfco_get_rainfall",
        "hrfco_get_dam",
        "hrfco_get_weir",
        "hrfco_get_floodforecast",
    }


def test_list_stations_unwraps_content_into_data(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    fn = _get_tool_fn(mcp, "hrfco_list_stations")

    result = fn(station_type="waterlevel")

    fake_client.list_stations.assert_called_once_with("waterlevel")
    assert result == {
        "source": "hrfco",
        "data": [{"wlobscd": "1018640", "obsnm": "한강대교"}],
    }


def test_get_waterlevel_passes_args_and_marks_truncated(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    fn = _get_tool_fn(mcp, "hrfco_get_waterlevel")

    result = fn(
        station_code="1018640",
        start="202601010000",
        end="202601020000",
        interval="1H",
        limit=1,
    )

    fake_client.get_timeseries.assert_called_once_with(
        type_="waterlevel",
        station_code="1018640",
        start="202601010000",
        end="202601020000",
        interval="1H",
    )
    assert result["truncated"] is True
    assert len(result["data"]) == 1
    assert result["source"] == "hrfco"
    assert result["last_timestamp"] == "202601010000"


def test_shape_timeseries_rejects_non_positive_limit(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    fn = _get_tool_fn(mcp, "hrfco_get_waterlevel")

    # limit=0 must not raise IndexError and must return an empty data list.
    result = fn(
        station_code="1018640",
        start="202601010000",
        end="202601020000",
        interval="1H",
        limit=0,
    )

    assert result["data"] == []
    assert result["truncated"] is True  # underlying data existed
    assert result["last_timestamp"] is None


def test_get_waterlevel_within_limit_marks_not_truncated(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    fn = _get_tool_fn(mcp, "hrfco_get_waterlevel")

    # fake_client returns 2 items; limit=5 means all items fit, not truncated.
    result = fn(
        station_code="1018640",
        start="202601010000",
        end="202601020000",
        interval="1H",
        limit=5,
    )

    assert result["truncated"] is False
    assert len(result["data"]) == 2
    assert result["last_timestamp"] is None


def test_floodforecast_default_edt_none(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    fn = _get_tool_fn(mcp, "hrfco_get_floodforecast")

    result = fn()

    fake_client.get_floodforecast.assert_called_once_with(edt=None)
    assert result == {
        "source": "hrfco",
        "data": [
            {
                "ANCDT": "202605181200",
                "OBSNM": "한강대교",
                "KIND": "주의보",
                "RVRNM": "한강",
            }
        ],
    }


def test_floodforecast_forwards_edt(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    fn = _get_tool_fn(mcp, "hrfco_get_floodforecast")

    fn(edt="20260518")

    fake_client.get_floodforecast.assert_called_once_with(edt="20260518")
