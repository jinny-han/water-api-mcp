"""GIMS MCP 도구 등록. 공통 helper를 호출하기만 한다."""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.gims import GIMSClient
from water_api_mcp.tools._dataset_tools import register_dataset_tools


def register_tools(mcp: FastMCP, client: GIMSClient) -> None:
    register_dataset_tools(
        mcp,
        client,
        prefix="gims",
        source="gims",
        site_description_ko="국가지하수정보센터(GIMS)",
    )
