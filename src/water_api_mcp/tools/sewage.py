"""하수도정보시스템 MCP 도구 등록."""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.sewage import SewageClient
from water_api_mcp.tools._dataset_tools import register_dataset_tools


def register_tools(mcp: FastMCP, client: SewageClient) -> None:
    register_dataset_tools(
        mcp,
        client,
        prefix="sewage",
        source="sewage",
        site_description_ko="하수도정보시스템",
    )
