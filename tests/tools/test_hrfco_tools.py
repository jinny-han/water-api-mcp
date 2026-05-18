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
    return client


def test_register_tools_adds_five_tools(mcp: FastMCP, fake_client: MagicMock) -> None:
    register_tools(mcp, fake_client)
    names = {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]
    assert names == {
        "hrfco_list_stations",
        "hrfco_get_waterlevel",
        "hrfco_get_rainfall",
        "hrfco_get_dam",
        "hrfco_get_weir",
    }


def test_list_stations_passes_type(mcp: FastMCP, fake_client: MagicMock) -> None:
    register_tools(mcp, fake_client)
    tool = mcp._tool_manager.get_tool("hrfco_list_stations")  # type: ignore[attr-defined]

    result = tool.fn(type="waterlevel")

    fake_client.list_stations.assert_called_once_with("waterlevel")
    assert result["source"] == "hrfco"
    assert result["data"] == {"content": [{"wlobscd": "1018640", "obsnm": "한강대교"}]}


def test_get_waterlevel_passes_args_and_marks_truncated(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    tool = mcp._tool_manager.get_tool("hrfco_get_waterlevel")  # type: ignore[attr-defined]

    result = tool.fn(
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
