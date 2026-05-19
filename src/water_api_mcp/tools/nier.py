"""NIER (물환경정보시스템) MCP 도구 등록."""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.nier import NierClient
from water_api_mcp.tools._dataset_tools import register_dataset_tools


def register_tools(mcp: FastMCP, client: NierClient) -> None:
    register_dataset_tools(
        mcp,
        client,
        prefix="nier",
        source="nier",
        site_description_ko="물환경정보시스템(국립환경과학원)",
    )
