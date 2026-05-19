import json
from pathlib import Path

import httpx
import pytest
import respx
from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.nier import NierClient
from water_api_mcp.tools.nier import register_tools


SAMPLE_INDEX = [
    {
        "id": "wq_network",
        "title": "수질측정망",
        "description": "월별 수질 측정 자료",
        "category": "수질",
        "endpoint_path": "/B500001/wq/list",
        "required_params": [],
        "optional_params": [],
    }
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "nier_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def client(index_path: Path) -> NierClient:
    return NierClient(auth_key="k", index_path=index_path)


def _get_tool_fn(mcp: FastMCP, name: str):
    return mcp._tool_manager.get_tool(name).fn  # type: ignore[attr-defined]


async def test_register_adds_two_nier_tools(
    mcp: FastMCP, client: NierClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    names = {t.name for t in tools}
    assert names == {"nier_search_datasets", "nier_get_dataset"}


def test_nier_search_returns_nier_source(
    mcp: FastMCP, client: NierClient
) -> None:
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "nier_search_datasets")
    result = fn(query="수질")
    assert result["source"] == "nier"
    assert result["data"][0]["id"] == "wq_network"


@respx.mock
def test_nier_get_dataset_wraps_with_nier_source(
    mcp: FastMCP, client: NierClient
) -> None:
    respx.get("https://apis.data.go.kr/B500001/wq/list").mock(
        return_value=httpx.Response(200, json={"items": []})
    )
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "nier_get_dataset")
    result = fn(dataset_id="wq_network")
    assert result == {"source": "nier", "data": {"items": []}}


async def test_nier_tools_have_non_empty_descriptions(
    mcp: FastMCP, client: NierClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    for tool in tools:
        assert tool.description
        assert "물환경" in tool.description or "NIER" in tool.description
