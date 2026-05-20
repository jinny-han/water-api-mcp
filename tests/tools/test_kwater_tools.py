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
        "https://apis.data.go.kr/openapi-data/service/pubd/dam/list"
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


async def test_search_tool_description_guides_synonym_retry(
    mcp: FastMCP, client: KwaterClient
) -> None:
    """검색 0건 시 동의어 재시도를 LLM에 안내하는 가이드가 description에 포함.

    동의어 사전을 코드에 가두는 대신 LLM 유연성을 활용하는 접근. 도구 설명에
    공식 용어 재시도 방향 + few-shot 예시를 제공한다.
    """
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    search_tool = next(t for t in tools if t.name == "kwater_search_datasets")
    desc = search_tool.description
    assert "재시도" in desc
    assert "취수시설" in desc  # 동의어 few-shot 예시 포함


async def test_get_dataset_tool_description_explains_operation(
    mcp: FastMCP, client: KwaterClient
) -> None:
    """multi-operation 데이터셋에서 operation 인자 사용법이 description에 포함."""
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    get_tool = next(t for t in tools if t.name == "kwater_get_dataset")
    assert "operation" in get_tool.description


async def test_get_dataset_tool_accepts_operation_param(
    mcp: FastMCP, client: KwaterClient
) -> None:
    """get_dataset 도구가 operation 파라미터를 노출한다 (MCP 스키마에 포함)."""
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    get_tool = next(t for t in tools if t.name == "kwater_get_dataset")
    assert "operation" in get_tool.inputSchema["properties"]


def test_search_tool_browse_mode_returns_envelope(
    mcp: FastMCP, client: KwaterClient
) -> None:
    """빈 검색이 도구 envelope로 슬림 목록을 반환한다."""
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "kwater_search_datasets")
    result = fn(query="")
    assert result["source"] == "kwater"
    assert isinstance(result["data"], list)
    assert result["data"][0]["id"] == "dam_power"
    assert "summary" in result["data"][0]


async def test_search_description_documents_browse_mode(
    mcp: FastMCP, client: KwaterClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    search_tool = next(t for t in tools if t.name == "kwater_search_datasets")
    assert 'query=""' in search_tool.description
