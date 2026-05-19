"""국가상수도정보시스템 MCP 도구 등록."""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.waterworks import WaterworksClient
from water_api_mcp.tools._dataset_tools import register_dataset_tools


def register_tools(mcp: FastMCP, client: WaterworksClient) -> None:
    register_dataset_tools(
        mcp,
        client,
        prefix="waterworks",
        source="waterworks",
        site_description_ko="국가상수도정보시스템",
    )
