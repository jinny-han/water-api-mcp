"""6개 Phase 2 사이트가 공유하는 search/fetch 도구 등록 helper.

각 사이트의 tools/<site>.py는 이 함수를 호출하기만 한다.
"""
from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients._dataset_based import DatasetBasedClient


def register_dataset_tools(
    mcp: FastMCP,
    client: DatasetBasedClient,
    prefix: str,
    source: str,
    site_description_ko: str,
) -> None:
    """search/fetch 도구 2개를 등록한다.

    Args:
        mcp: FastMCP 인스턴스
        client: DatasetBasedClient 서브클래스 인스턴스
        prefix: 도구 이름 prefix (예: "gims", "nier")
        source: 응답 envelope의 source 필드 값
        site_description_ko: 도구 docstring에 들어갈 사이트 한국어 설명
    """
    search_name = f"{prefix}_search_datasets"
    get_name = f"{prefix}_get_dataset"

    # NOTE: 도구 description은 `@mcp.tool(description=...)`로 미리 넘긴다.
    # 데코레이터 시점에 FastMCP가 Tool 객체를 만들면서 fn.__doc__을 읽기 때문에,
    # 데코레이터 뒤에 `fn.__doc__ = ...`로 할당하면 무효이다 (description이 빈
    # 문자열로 등록됨).
    search_description = (
        f"{site_description_ko}의 데이터셋 메타정보를 검색한다.\n\n"
        "검색어는 공백으로 토큰화되어 모든 토큰이 제목·설명에 포함된 데이터셋만\n"
        "반환된다(대소문자 무시). 결과의 `id`를 사용해 같은 사이트의\n"
        f"`{get_name}`을 호출하면 실제 데이터를 받을 수 있다.\n\n"
        "Args:\n"
        "    query: 검색어. 빈 문자열이면 카테고리 필터만 적용.\n"
        "    category: 카테고리 필터 (사이트별로 다름).\n"
        "    limit: 반환할 최대 데이터셋 수. 기본 20.\n"
    )
    get_description = (
        f"{site_description_ko}의 특정 데이터셋의 실제 데이터를 조회한다.\n\n"
        f"먼저 `{search_name}`로 데이터셋을 검색해 id와 필요 파라미터를\n"
        "확인한 뒤 호출한다.\n\n"
        "Args:\n"
        "    dataset_id: 검색 결과의 `id` 필드.\n"
        "    params: 데이터셋별 쿼리 파라미터 (검색 결과의\n"
        "        `required_params`/`optional_params` 참고).\n"
    )

    @mcp.tool(name=search_name, description=search_description)
    def _search_datasets(
        query: str,
        category: str | None = None,
        limit: int = 20,
    ) -> dict[str, Any]:
        results = client.search_datasets(
            query=query, category=category, limit=limit
        )
        return {"source": source, "data": results}

    @mcp.tool(name=get_name, description=get_description)
    def _get_dataset(
        dataset_id: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        raw = client.get_dataset(dataset_id, params=params)
        return {"source": source, "data": raw}
