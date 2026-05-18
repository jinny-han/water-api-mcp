"""HRFCO MCP 도구 정의. `register_tools(mcp, client)`로 5개 도구를 등록한다.

도구 함수는 동기(`def`)다. FastMCP가 자동으로 스레드풀에 dispatch하므로
이벤트 루프 블로킹은 발생하지 않는다.
"""
from __future__ import annotations

from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.hrfco import HRFCOClient


def _shape_timeseries(raw: dict[str, Any], limit: int) -> dict[str, Any]:
    items = raw.get("content", [])
    truncated = len(items) > limit
    return {
        "source": "hrfco",
        "truncated": truncated,
        "data": items[:limit],
        "last_timestamp": items[limit - 1].get("ymdhm") if truncated else None,
    }


def register_tools(mcp: FastMCP, client: HRFCOClient) -> None:
    @mcp.tool()
    def hrfco_list_stations(
        type: Literal["waterlevel", "rainfall", "dam", "bo"],
    ) -> dict[str, Any]:
        """관측소 메타데이터 목록을 반환한다.

        Args:
            type: 관측소 종류 (waterlevel=수위, rainfall=강수량, dam=댐, bo=보)
        """
        raw = client.list_stations(type)
        return {"source": "hrfco", "data": raw}

    @mcp.tool()
    def hrfco_get_waterlevel(
        station_code: str,
        start: str,
        end: str,
        interval: Literal["10M", "1H", "1D"] = "1H",
        limit: int = 1000,
    ) -> dict[str, Any]:
        """수위·유량 시계열 조회. start/end 형식: YYYYMMDDHHMM."""
        raw = client.get_timeseries(
            type_="waterlevel",
            station_code=station_code,
            start=start,
            end=end,
            interval=interval,
        )
        return _shape_timeseries(raw, limit)

    @mcp.tool()
    def hrfco_get_rainfall(
        station_code: str,
        start: str,
        end: str,
        interval: Literal["10M", "1H", "1D"] = "1H",
        limit: int = 1000,
    ) -> dict[str, Any]:
        """강수량 시계열 조회. start/end 형식: YYYYMMDDHHMM."""
        raw = client.get_timeseries(
            type_="rainfall",
            station_code=station_code,
            start=start,
            end=end,
            interval=interval,
        )
        return _shape_timeseries(raw, limit)

    @mcp.tool()
    def hrfco_get_dam(
        dam_code: str,
        start: str,
        end: str,
        interval: Literal["10M", "1H", "1D"] = "1H",
        limit: int = 1000,
    ) -> dict[str, Any]:
        """댐 저수위·유입·방류 시계열 조회. start/end 형식: YYYYMMDDHHMM."""
        raw = client.get_timeseries(
            type_="dam",
            station_code=dam_code,
            start=start,
            end=end,
            interval=interval,
        )
        return _shape_timeseries(raw, limit)

    @mcp.tool()
    def hrfco_get_weir(
        weir_code: str,
        start: str,
        end: str,
        interval: Literal["10M", "1H", "1D"] = "1H",
        limit: int = 1000,
    ) -> dict[str, Any]:
        """보 상·하류 수위·유량 시계열 조회. start/end 형식: YYYYMMDDHHMM."""
        raw = client.get_timeseries(
            type_="bo",
            station_code=weir_code,
            start=start,
            end=end,
            interval=interval,
        )
        return _shape_timeseries(raw, limit)
