"""테스트 공통 헬퍼.

여러 테스트 파일에서 재사용되는 fixture·유틸을 모은다.
"""
from __future__ import annotations

import pytest
from mcp.server.fastmcp import FastMCP

import water_api_mcp.config as _config_module


def tool_names(mcp: FastMCP) -> set[str]:
    """등록된 도구 이름의 집합을 반환한다.

    FastMCP의 공식 `list_tools()`는 async라 동기 테스트에서 부적합하므로
    내부 `_tool_manager`를 사용한다. SDK 변경 시 여기 한 곳만 수정하면 된다.
    """
    return {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]


def site_tool_names(mcp: FastMCP) -> set[str]:
    """사이트 데이터 도구 이름만 반환한다 (메타 도구 `water_api_status` 제외).

    `water_api_status`는 site·키 유무와 무관하게 항상 등록되므로, 사이트별
    도구 등록 로직을 검증할 때는 이 헬퍼로 메타 도구를 제외한다.
    """
    return tool_names(mcp) - {"water_api_status"}


@pytest.fixture
def no_dotenv(monkeypatch: pytest.MonkeyPatch) -> None:
    """`Config.from_env()`가 호출하는 `load_dotenv`를 no-op으로 대체한다.

    개발자 머신에 우연히 .env 파일이 존재해도 테스트 결과가 흔들리지 않게
    격리해 준다. .env 동작 자체를 검증하려는 테스트는 이 fixture를 쓰지 않고
    실제 `load_dotenv`를 호출하면 된다.
    """
    monkeypatch.setattr(_config_module, "load_dotenv", lambda *args, **kwargs: False)
