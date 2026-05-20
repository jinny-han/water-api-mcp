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
        f"{site_description_ko}의 데이터셋을 검색/탐색한다.\n\n"
        '먼저 query를 비워(query="") 전체 목록을 훑어보라. 각 데이터셋의 제목·\n'
        "요약과 함께 어떤 조회 기능(operations)이 있고 무슨 필드를 반환하는지\n"
        "(returns)가 슬림하게 나오므로, 원하는 데이터가 어디 있는지 빠짐없이\n"
        "파악할 수 있다. 후보를 찾으면 키워드로 검색해 상세(요청 파라미터 등)를\n"
        f"확인하거나, 바로 `{get_name}`(dataset_id, operation)으로 호출한다.\n\n"
        '  - query="": 사이트 전체를 슬림 목록으로 (탐색용, 기본 전체 반환)\n'
        '  - query="키워드": 매칭 데이터셋을 상세 형태로 (확인용)\n\n'
        "검색 팁: 데이터는 공공기관 공식 용어로 등록되어 있다. 키워드 검색이\n"
        "0건이면 일상어를 공식 용어로 바꾸거나 토큰을 줄여 재시도하라.\n"
        "  예) 수원시설 → 취수시설 / 취수장,  수돗물 → 상수도,\n"
        "      제원 → 시설정보 / 시설용량,  보(洑) → 수문\n\n"
        "Args:\n"
        "    query: 검색어. 빈 문자열이면 전체 슬림 목록(전체 훑기).\n"
        "    category: 카테고리 필터 (사이트별로 다름).\n"
        "    limit: 반환 최대 수. 미지정 시 전체 훑기는 무제한, 키워드는 20.\n"
    )
    get_description = (
        f"{site_description_ko}의 특정 데이터셋의 실제 데이터를 조회한다.\n\n"
        f"먼저 `{search_name}`로 데이터셋을 검색해 id와 필요 파라미터를\n"
        "확인한 뒤 호출한다.\n\n"
        "한 데이터셋에 조회 기능(operation)이 여러 개일 수 있다. 검색 결과의\n"
        "`operations` 배열에 기능이 2개 이상이면, 원하는 기능을 `operation`\n"
        "인자로 지정해야 한다. 미지정 시 첫 번째(대표) 기능만 호출된다. 예를\n"
        "들어 상수도시설정보는 취수/정수/가압 3개 기능을 가지므로 정수장을\n"
        "원하면 operation='정수시설'처럼 호출한다.\n\n"
        "Args:\n"
        "    dataset_id: 검색 결과의 `id` 필드.\n"
        "    params: 데이터셋별 쿼리 파라미터 (검색 결과의\n"
        "        `required_params`/`optional_params` 참고).\n"
        "    operation: (선택) 여러 기능 중 호출할 기능 이름. 검색 결과의\n"
        "        `operations[].operation_name`에 대한 부분 문자열로 매칭한다.\n"
    )

    @mcp.tool(name=search_name, description=search_description)
    def _search_datasets(
        query: str,
        category: str | None = None,
        limit: int | None = None,
    ) -> dict[str, Any]:
        results = client.search_datasets(
            query=query, category=category, limit=limit
        )
        return {"source": source, "data": results}

    @mcp.tool(name=get_name, description=get_description)
    def _get_dataset(
        dataset_id: str,
        params: dict[str, Any] | None = None,
        operation: str | None = None,
    ) -> dict[str, Any]:
        raw = client.get_dataset(
            dataset_id, params=params, operation=operation
        )
        return {"source": source, "data": raw}
