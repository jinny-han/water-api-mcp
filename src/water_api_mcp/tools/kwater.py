"""K-water MCP 도구 등록."""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.kwater import KwaterClient
from water_api_mcp.tools._dataset_tools import register_dataset_tools


def register_tools(mcp: FastMCP, client: KwaterClient) -> None:
    register_dataset_tools(
        mcp,
        client,
        prefix="kwater",
        source="kwater",
        site_description_ko="K-water 공공데이터 개방포털",
    )
