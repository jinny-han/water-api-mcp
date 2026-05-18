"""테스트 공통 헬퍼.

여러 테스트 파일에서 재사용되는 fixture·유틸을 모은다.
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP


def tool_names(mcp: FastMCP) -> set[str]:
    """등록된 도구 이름의 집합을 반환한다.

    FastMCP의 공식 `list_tools()`는 async라 동기 테스트에서 부적합하므로
    내부 `_tool_manager`를 사용한다. SDK 변경 시 여기 한 곳만 수정하면 된다.
    """
    return {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]
