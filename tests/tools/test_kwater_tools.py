import json
from pathlib import Path

import httpx
import pytest
import respx
from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.kwater import KwaterClient
from water_api_mcp.tools.kwater import register_tools


SAMPLE_INDEX = [
    {
        "id": "dam_power",
        "title": "다목적댐 발전량",
        "description": "다목적댐 시간별 발전량",
        "category": "수자원",
        "endpoint_path": "/openapi-data/service/pubd/dam/list",
        "required_params": [],
        "optional_params": [],
    }
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "kwater_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def client(index_path: Path) -> KwaterClient:
    return KwaterClient(auth_key="k", index_path=index_path)


def _get_tool_fn(mcp: FastMCP, name: str):
    return mcp._tool_manager.get_tool(name).fn  # type: ignore[attr-defined]


async def test_register_adds_two_kwater_tools(
    mcp: FastMCP, client: KwaterClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    names = {t.name for t in tools}
    assert names == {"kwater_search_datasets", "kwater_get_dataset"}


def test_search_returns_kwater_source(
    mcp: FastMCP, client: KwaterClient
) -> None:
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "kwater_search_datasets")

    result = fn(query="발전")

    assert result["source"] == "kwater"
    assert result["data"][0]["id"] == "dam_power"


@respx.mock
def test_get_dataset_returns_kwater_source(
    mcp: FastMCP, client: KwaterClient
) -> None:
    respx.get(
        "https://opendata.kwater.or.kr/openapi-data/service/pubd/dam/list"
    ).mock(return_value=httpx.Response(200, json={"items": [{"k": "v"}]}))
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "kwater_get_dataset")

    result = fn(dataset_id="dam_power")

    assert result == {"source": "kwater", "data": {"items": [{"k": "v"}]}}


async def test_kwater_tools_have_non_empty_descriptions(
    mcp: FastMCP, client: KwaterClient
) -> None:
    """Phase 2 도구 description 회귀 방지."""
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    for tool in tools:
        assert tool.description
        assert "K-water" in tool.description
