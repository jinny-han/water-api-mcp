import json
from pathlib import Path

import httpx
import pytest
import respx
from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.gims import GIMSClient
from water_api_mcp.tools.gims import register_tools


SAMPLE_INDEX = [
    {
        "id": "groundwater_level",
        "title": "국가지하수 관측망 시간별 수위",
        "description": "전국 관측망의 시간별 지하수위",
        "category": "지하수",
        "endpoint_path": "/api/groundwater/level",
        "required_params": ["station_code"],
        "optional_params": [],
    }
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "gims_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def client(index_path: Path) -> GIMSClient:
    return GIMSClient(auth_key="k", index_path=index_path)


def _get_tool_fn(mcp: FastMCP, name: str):
    # direct .fn() bypasses FastMCP dispatch to unit-test the shaping logic.
    return mcp._tool_manager.get_tool(name).fn  # type: ignore[attr-defined]


async def test_register_tools_adds_two_tools(
    mcp: FastMCP, client: GIMSClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    names = {t.name for t in tools}
    assert names == {"gims_search_datasets", "gims_get_dataset"}


def test_search_wraps_results_with_source(
    mcp: FastMCP, client: GIMSClient
) -> None:
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "gims_search_datasets")

    result = fn(query="수위")

    assert result["source"] == "gims"
    assert result["data"][0]["id"] == "groundwater_level"


@respx.mock
def test_get_dataset_wraps_raw_with_source(
    mcp: FastMCP, client: GIMSClient
) -> None:
    respx.get("https://www.gims.go.kr/api/groundwater/level").mock(
        return_value=httpx.Response(200, json={"items": [{"k": "v"}]})
    )
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "gims_get_dataset")

    result = fn(dataset_id="groundwater_level", params={"station_code": "GW001"})

    assert result == {"source": "gims", "data": {"items": [{"k": "v"}]}}
