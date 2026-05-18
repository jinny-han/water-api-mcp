"""K-water MCP 도구 정의 (검색 + 조회 2단계).

도구 함수는 동기(`def`)다. FastMCP가 자동으로 스레드풀에 dispatch한다.
K-water 클라이언트의 `search_datasets`는 dict가 아닌 list를 반환하므로,
`_helpers.shape_list`(items 키 unwrap) 대신 직접 list를 data 필드에 감싼다.
"""
from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.kwater import Category, DatasetType, KwaterClient


def register_tools(mcp: FastMCP, client: KwaterClient) -> None:
    @mcp.tool()
    def kwater_search_datasets(
        query: str,
        category: Category | None = None,
        dataset_type: DatasetType | None = None,
        limit: int = 20,
    ) -> dict[str, Any]:
        """K-water 공공데이터 개방포털 411건 메타데이터 검색.

        query는 공백으로 토큰화되어 모든 토큰이 제목+설명에 포함된 데이터셋만
        반환한다 (대소문자 무시). 결과의 `id`를 사용해 `kwater_get_dataset`을
        호출하면 실제 데이터를 조회할 수 있다.

        Args:
            query: 검색어. 공백으로 토큰 분리 후 AND 매칭. 빈 문자열이면
                필터링 없이 모든 항목 반환.
            category: 분류 필터 (수자원/수질/기타). 기본 None(전체).
            dataset_type: 제공 형태 필터 (API/FILE). 기본 None(전체).
            limit: 반환할 최대 데이터셋 수. 기본 20.
        """
        results = client.search_datasets(
            query=query, category=category, dataset_type=dataset_type, limit=limit
        )
        return {"source": "kwater", "data": results}

    @mcp.tool()
    def kwater_get_dataset(
        dataset_id: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """특정 데이터셋의 실제 데이터를 조회한다.

        `params`는 데이터셋별로 다르다. 먼저 `kwater_search_datasets`로
        메타데이터를 검색하고, 결과의 `description`이나 K-water 포털의 호출
        가이드에서 필요한 파라미터를 확인한다.

        Args:
            dataset_id: 데이터셋 식별자 (검색 결과의 `id` 필드). 빈 문자열은
                허용되지 않는다.
            params: 데이터셋별 쿼리 파라미터. 기본 None.

        Raises:
            ValueError: dataset_id가 빈 문자열일 때.
        """
        if not dataset_id or not dataset_id.strip():
            raise ValueError("dataset_id must be a non-empty string")
        raw = client.get_dataset(dataset_id, params=params)
        return {"source": "kwater", "data": raw}
