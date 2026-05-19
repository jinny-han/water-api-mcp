import json
from pathlib import Path

import httpx
import pytest
import respx
from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.waterworks import WaterworksClient
from water_api_mcp.tools.waterworks import register_tools


SAMPLE_INDEX = [
    {
        "id": "tapwater_quality",
        "title": "상수도법정수질정보",
        "description": "법정 수질검사 결과",
        "category": "상수도",
        "endpoint_path": "/openapi/waterworks/quality",
        "required_params": [],
        "optional_params": [],
    }
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "waterworks_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def client(index_path: Path) -> WaterworksClient:
    return WaterworksClient(auth_key="k", index_path=index_path)


def _get_tool_fn(mcp: FastMCP, name: str):
    return mcp._tool_manager.get_tool(name).fn  # type: ignore[attr-defined]


async def test_register_adds_two_waterworks_tools(
    mcp: FastMCP, client: WaterworksClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    names = {t.name for t in tools}
    assert names == {"waterworks_search_datasets", "waterworks_get_dataset"}


def test_search_returns_waterworks_source(
    mcp: FastMCP, client: WaterworksClient
) -> None:
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "waterworks_search_datasets")
    result = fn(query="수질")
    assert result["source"] == "waterworks"
    assert result["data"][0]["id"] == "tapwater_quality"


@respx.mock
def test_waterworks_get_dataset_wraps_source(
    mcp: FastMCP, client: WaterworksClient
) -> None:
    respx.get("https://apis.data.go.kr/openapi/waterworks/quality").mock(
        return_value=httpx.Response(200, json={"items": []})
    )
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "waterworks_get_dataset")
    result = fn(dataset_id="tapwater_quality")
    assert result == {"source": "waterworks", "data": {"items": []}}


async def test_waterworks_tools_have_non_empty_descriptions(
    mcp: FastMCP, client: WaterworksClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    for tool in tools:
        assert tool.description
        assert "상수도" in tool.description
