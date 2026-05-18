"""HRFCO MCP 도구 정의. `register_tools(mcp, client)`로 6개 도구를 등록한다.

도구 함수는 동기(`def`)다. FastMCP가 자동으로 스레드풀에 dispatch하므로
이벤트 루프 블로킹은 발생하지 않는다.

도구 구성:
- `hrfco_list_stations`: 관측소 메타데이터 (수위·강수·댐·보)
- `hrfco_get_waterlevel`, `_rainfall`, `_dam`, `_weir`: 시계열 4종
- `hrfco_get_floodforecast`: 홍수예보 발령 이벤트 목록 (시계열 아님)
"""
from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.hrfco import HRFCOClient, Interval, StationType
from water_api_mcp.tools._helpers import shape_list, shape_timeseries

_SOURCE = "hrfco"
_ITEMS_KEY = "content"
_TIME_KEY = "ymdhm"


def register_tools(mcp: FastMCP, client: HRFCOClient) -> None:
    @mcp.tool()
    def hrfco_list_stations(station_type: StationType) -> dict[str, Any]:
        """관측소 메타데이터 목록을 반환한다.

        Args:
            station_type: 관측소 종류 (waterlevel=수위, rainfall=강수량,
                dam=댐, bo=보).
        """
        raw = client.list_stations(station_type)
        return shape_list(raw, source=_SOURCE, items_key=_ITEMS_KEY)

    @mcp.tool()
    def hrfco_get_waterlevel(
        station_code: str,
        start: str,
        end: str,
        interval: Interval = "1H",
        limit: int = 1000,
    ) -> dict[str, Any]:
        """수위·유량 시계열 조회.

        Args:
            station_code: 관측소 코드 (`hrfco_list_stations`로 조회 가능).
            start: 시작 시각 (YYYYMMDDHHMM).
            end: 종료 시각 (YYYYMMDDHHMM).
            interval: 10분/시간/일 단위. 기본 "1H".
            limit: 반환할 최대 레코드 수. truncated가 True이면 last_timestamp를
                다음 호출의 start로 사용해 이어 조회할 수 있다.
        """
        raw = client.get_timeseries(
            type_="waterlevel",
            station_code=station_code,
            start=start,
            end=end,
            interval=interval,
        )
        return shape_timeseries(
            raw, source=_SOURCE, items_key=_ITEMS_KEY, time_key=_TIME_KEY, limit=limit
        )

    @mcp.tool()
    def hrfco_get_rainfall(
        station_code: str,
        start: str,
        end: str,
        interval: Interval = "1H",
        limit: int = 1000,
    ) -> dict[str, Any]:
        """강수량 시계열 조회.

        Args:
            station_code: 관측소 코드.
            start: 시작 시각 (YYYYMMDDHHMM).
            end: 종료 시각 (YYYYMMDDHHMM).
            interval: 10분/시간/일 단위. 기본 "1H".
            limit: 반환할 최대 레코드 수.
        """
        raw = client.get_timeseries(
            type_="rainfall",
            station_code=station_code,
            start=start,
            end=end,
            interval=interval,
        )
        return shape_timeseries(
            raw, source=_SOURCE, items_key=_ITEMS_KEY, time_key=_TIME_KEY, limit=limit
        )

    @mcp.tool()
    def hrfco_get_dam(
        dam_code: str,
        start: str,
        end: str,
        interval: Interval = "1H",
        limit: int = 1000,
    ) -> dict[str, Any]:
        """댐 저수위·유입·방류 시계열 조회.

        Args:
            dam_code: 댐 코드.
            start: 시작 시각 (YYYYMMDDHHMM).
            end: 종료 시각 (YYYYMMDDHHMM).
            interval: 10분/시간/일 단위. 기본 "1H".
            limit: 반환할 최대 레코드 수.
        """
        raw = client.get_timeseries(
            type_="dam",
            station_code=dam_code,
            start=start,
            end=end,
            interval=interval,
        )
        return shape_timeseries(
            raw, source=_SOURCE, items_key=_ITEMS_KEY, time_key=_TIME_KEY, limit=limit
        )

    @mcp.tool()
    def hrfco_get_weir(
        weir_code: str,
        start: str,
        end: str,
        interval: Interval = "1H",
        limit: int = 1000,
    ) -> dict[str, Any]:
        """보 상·하류 수위·유량 시계열 조회.

        Args:
            weir_code: 보 코드.
            start: 시작 시각 (YYYYMMDDHHMM).
            end: 종료 시각 (YYYYMMDDHHMM).
            interval: 10분/시간/일 단위. 기본 "1H".
            limit: 반환할 최대 레코드 수.
        """
        raw = client.get_timeseries(
            type_="bo",
            station_code=weir_code,
            start=start,
            end=end,
            interval=interval,
        )
        return shape_timeseries(
            raw, source=_SOURCE, items_key=_ITEMS_KEY, time_key=_TIME_KEY, limit=limit
        )

    @mcp.tool()
    def hrfco_get_floodforecast(edt: str | None = None) -> dict[str, Any]:
        """홍수예보 발령 정보를 조회한다.

        시계열이 아니라 이벤트 목록이라 truncated/last_timestamp 없이
        `{source, data}` 형태로만 반환한다. 응답의 각 항목은 발표일시(ANCDT),
        지점(OBSNM), 예보종류(KIND), 강명(RVRNM), 현재수위(STTCURHGT) 등을
        포함한다.

        Args:
            edt: 종료일(YYYYMMDD). 명시하면 그 날짜 기준 전일 자료,
                생략하면 전체 관측소의 최근 24시간 자료.
        """
        raw = client.get_floodforecast(edt=edt)
        return shape_list(raw, source=_SOURCE, items_key=_ITEMS_KEY)
