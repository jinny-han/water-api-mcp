import json
from pathlib import Path

import httpx
import pytest
import respx
from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.drought import DroughtClient
from water_api_mcp.tools.drought import register_tools


SAMPLE_INDEX = [
    {
        "id": "spi",
        "title": "SPI 가뭄지수",
        "description": "표준강수지수",
        "category": "가뭄지수",
        "endpoint_path": "/openapi/drought/spi",
        "required_params": [],
        "optional_params": [],
    }
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "drought_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def client(index_path: Path) -> DroughtClient:
    return DroughtClient(auth_key="k", index_path=index_path)


def _get_tool_fn(mcp: FastMCP, name: str):
    return mcp._tool_manager.get_tool(name).fn  # type: ignore[attr-defined]


async def test_register_adds_two_drought_tools(
    mcp: FastMCP, client: DroughtClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    names = {t.name for t in tools}
    assert names == {"drought_search_datasets", "drought_get_dataset"}


def test_search_returns_drought_source(
    mcp: FastMCP, client: DroughtClient
) -> None:
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "drought_search_datasets")
    result = fn(query="SPI")
    assert result["source"] == "drought"
    assert result["data"][0]["id"] == "spi"


@respx.mock
def test_drought_get_dataset_wraps_source(
    mcp: FastMCP, client: DroughtClient
) -> None:
    respx.get("https://apis.data.go.kr/openapi/drought/spi").mock(
        return_value=httpx.Response(200, json={"items": []})
    )
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "drought_get_dataset")
    result = fn(dataset_id="spi")
    assert result == {"source": "drought", "data": {"items": []}}


async def test_drought_tools_have_non_empty_descriptions(
    mcp: FastMCP, client: DroughtClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    for tool in tools:
        assert tool.description
        assert "가뭄" in tool.description
