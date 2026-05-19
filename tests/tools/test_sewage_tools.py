import json
from pathlib import Path

import httpx
import pytest
import respx
from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.sewage import SewageClient
from water_api_mcp.tools.sewage import register_tools


SAMPLE_INDEX = [
    {
        "id": "coverage",
        "title": "하수도 보급률",
        "description": "전국 시군구 보급률 통계",
        "category": "하수도",
        "endpoint_path": "/openapi/sewage/coverage",
        "required_params": [],
        "optional_params": [],
    }
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "sewage_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def client(index_path: Path) -> SewageClient:
    return SewageClient(auth_key="k", index_path=index_path)


def _get_tool_fn(mcp: FastMCP, name: str):
    return mcp._tool_manager.get_tool(name).fn  # type: ignore[attr-defined]


async def test_register_adds_two_sewage_tools(
    mcp: FastMCP, client: SewageClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    names = {t.name for t in tools}
    assert names == {"sewage_search_datasets", "sewage_get_dataset"}


def test_search_returns_sewage_source(
    mcp: FastMCP, client: SewageClient
) -> None:
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "sewage_search_datasets")
    result = fn(query="보급률")
    assert result["source"] == "sewage"
    assert result["data"][0]["id"] == "coverage"


@respx.mock
def test_sewage_get_dataset_wraps_source(
    mcp: FastMCP, client: SewageClient
) -> None:
    respx.get("https://apis.data.go.kr/openapi/sewage/coverage").mock(
        return_value=httpx.Response(200, json={"items": []})
    )
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "sewage_get_dataset")
    result = fn(dataset_id="coverage")
    assert result == {"source": "sewage", "data": {"items": []}}


async def test_sewage_tools_have_non_empty_descriptions(
    mcp: FastMCP, client: SewageClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    for tool in tools:
        assert tool.description
        assert "하수도" in tool.description
