from unittest.mock import MagicMock

import pytest
from mcp.server.fastmcp import FastMCP

from water_api_mcp.tools.kwater import register_tools


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def fake_client() -> MagicMock:
    client = MagicMock()
    client.search_datasets.return_value = [
        {
            "id": "DS001",
            "title": "한국수자원공사_다목적댐 발전량",
            "category": "수자원",
            "dataset_type": "FILE",
        }
    ]
    client.get_dataset.return_value = {"rows": [{"k": "v"}]}
    return client


def _get_tool_fn(mcp: FastMCP, name: str):
    # direct .fn() bypasses FastMCP dispatch to unit-test the shaping logic.
    return mcp._tool_manager.get_tool(name).fn  # type: ignore[attr-defined]


async def test_register_tools_adds_two_tools(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    tools = await mcp.list_tools()
    names = {t.name for t in tools}
    assert names == {"kwater_search_datasets", "kwater_get_dataset"}


def test_search_forwards_all_params(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    fn = _get_tool_fn(mcp, "kwater_search_datasets")

    result = fn(
        query="댐 발전", category="수자원", dataset_type="API", limit=5
    )

    fake_client.search_datasets.assert_called_once_with(
        query="댐 발전", category="수자원", dataset_type="API", limit=5
    )
    assert result["source"] == "kwater"
    assert result["data"][0]["id"] == "DS001"


def test_search_default_params(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    fn = _get_tool_fn(mcp, "kwater_search_datasets")

    fn(query="댐")

    fake_client.search_datasets.assert_called_once_with(
        query="댐", category=None, dataset_type=None, limit=20
    )


def test_get_dataset_forwards_id_and_params(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    fn = _get_tool_fn(mcp, "kwater_get_dataset")

    result = fn(dataset_id="DS001", params={"region": "대전"})

    fake_client.get_dataset.assert_called_once_with(
        "DS001", params={"region": "대전"}
    )
    assert result == {"source": "kwater", "data": {"rows": [{"k": "v"}]}}


def test_get_dataset_default_params_none(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    fn = _get_tool_fn(mcp, "kwater_get_dataset")

    fn(dataset_id="DS001")

    fake_client.get_dataset.assert_called_once_with("DS001", params=None)


def test_get_dataset_rejects_empty_id(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    fn = _get_tool_fn(mcp, "kwater_get_dataset")

    with pytest.raises(ValueError, match="dataset_id"):
        fn(dataset_id="")

    with pytest.raises(ValueError, match="dataset_id"):
        fn(dataset_id="   ")

    fake_client.get_dataset.assert_not_called()
