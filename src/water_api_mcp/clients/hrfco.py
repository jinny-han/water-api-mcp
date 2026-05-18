"""한강홍수통제소(HRFCO) OpenAPI 클라이언트.

URL 패턴: https://api.hrfco.go.kr/{ServiceKey}/{type}/{kind}/...

`list_stations`는 관측소 메타데이터, `get_timeseries`는 측정 시계열을 반환한다.
응답은 가공 없이 raw JSON dict를 그대로 돌려준다. 도구 계층(`tools/hrfco.py`)
에서 LLM이 보기 좋은 형태로 정리한다.
"""
from __future__ import annotations

from typing import Any, Literal

import httpx

StationType = Literal["waterlevel", "rainfall", "dam", "bo"]
Interval = Literal["10M", "1H", "1D"]


class HRFCOClient:
    BASE_URL = "https://api.hrfco.go.kr"

    def __init__(self, service_key: str, timeout: float = 10.0) -> None:
        self._service_key = service_key
        self._client = httpx.Client(timeout=timeout)

    def list_stations(self, type_: StationType) -> dict[str, Any]:
        url = f"{self.BASE_URL}/{self._service_key}/{type_}/info.json"
        response = self._client.get(url)
        response.raise_for_status()
        return response.json()

    def get_timeseries(
        self,
        type_: StationType,
        station_code: str,
        start: str,
        end: str,
        interval: Interval = "1H",
    ) -> dict[str, Any]:
        url = (
            f"{self.BASE_URL}/{self._service_key}/{type_}/list/"
            f"{interval}/{station_code}/{start}/{end}.json"
        )
        response = self._client.get(url)
        response.raise_for_status()
        return response.json()

    def get_floodforecast(self, edt: str | None = None) -> dict[str, Any]:
        """홍수예보 발령 정보를 조회한다.

        다른 4종(수위·강수·댐·보)과 달리 시계열이 아니라 이벤트 목록이며,
        URL 패턴도 단순하다: `/fldfct/list[.json]` 또는 `/fldfct/list/{edt}.json`.
        관측소 코드·TimeType·Sdt 같은 파라미터가 없다.

        Args:
            edt: 종료일(YYYYMMDD). 명시하면 그 날짜 기준 전일 자료,
                생략하면 전체 관측소의 최근 24시간 자료.
        """
        if edt:
            url = f"{self.BASE_URL}/{self._service_key}/fldfct/list/{edt}.json"
        else:
            url = f"{self.BASE_URL}/{self._service_key}/fldfct/list.json"
        response = self._client.get(url)
        response.raise_for_status()
        return response.json()

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "HRFCOClient":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
