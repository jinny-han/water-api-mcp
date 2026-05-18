"""GIMS MCP 도구 정의. `register_tools(mcp, client)`로 3개 도구를 등록한다.

도구 함수는 동기(`def`)다. FastMCP가 자동으로 스레드풀에 dispatch한다.
GIMS 응답은 `items` 키 아래의 배열을 사용한다.
"""
from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.gims import GIMSClient


def _shape_list(raw: dict[str, Any]) -> dict[str, Any]:
    return {"source": "gims", "data": raw.get("items", [])}


def _shape_timeseries(raw: dict[str, Any], limit: int) -> dict[str, Any]:
    items = raw.get("items", [])
    if limit <= 0:
        return {
            "source": "gims",
            "truncated": bool(items),
            "data": [],
            "last_timestamp": None,
        }
    truncated = len(items) > limit
    return {
        "source": "gims",
        "truncated": truncated,
        "data": items[:limit],
        "last_timestamp": items[limit - 1].get("time") if truncated else None,
    }


def register_tools(mcp: FastMCP, client: GIMSClient) -> None:
    @mcp.tool()
    def gims_list_stations(region: str | None = None) -> dict[str, Any]:
        """국가지하수 관측망 목록을 반환한다.

        Args:
            region: 지역 필터(시도/시군구 명, 예: "대전"). 기본 None(전체).
        """
        raw = client.list_stations(region=region)
        return _shape_list(raw)

    @mcp.tool()
    def gims_get_groundwater_level(
        station_code: str, start: str, end: str, limit: int = 1000
    ) -> dict[str, Any]:
        """지하수위 시계열 조회.

        Args:
            station_code: 관측소 코드 (`gims_list_stations`로 조회 가능).
            start: 시작일 (YYYYMMDD).
            end: 종료일 (YYYYMMDD).
            limit: 반환할 최대 레코드 수. truncated가 True이면 last_timestamp를
                다음 호출의 start로 사용해 이어 조회할 수 있다.
        """
        raw = client.get_groundwater_level(station_code, start, end)
        return _shape_timeseries(raw, limit)

    @mcp.tool()
    def gims_get_water_quality(
        station_code: str, year: str
    ) -> dict[str, Any]:
        """지하수 수질 측정자료 조회.

        Args:
            station_code: 관측소 코드.
            year: 4자리 연도 (예: "2026"). 실제 API가 기간 단위를 쓸 경우
                Task 0 확인 결과에 맞춰 파라미터를 수정한다.
        """
        raw = client.get_water_quality(station_code, year)
        return _shape_list(raw)
