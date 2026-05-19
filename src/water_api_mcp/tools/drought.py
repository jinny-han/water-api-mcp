"""국가가뭄정보포털 MCP 도구 등록."""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.drought import DroughtClient
from water_api_mcp.tools._dataset_tools import register_dataset_tools


def register_tools(mcp: FastMCP, client: DroughtClient) -> None:
    register_dataset_tools(
        mcp,
        client,
        prefix="drought",
        source="drought",
        site_description_ko="국가가뭄정보포털",
    )
