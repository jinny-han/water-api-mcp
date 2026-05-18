"""국가지하수정보센터(GIMS) OpenAPI 클라이언트.

BASE_URL과 엔드포인트 경로는 Task 0의 활용신청 승인 후 확정된 명세에 맞춰
수정한다. 응답은 raw JSON dict로 반환하고, shaping은 도구 계층에서 한다.
"""
from __future__ import annotations

from typing import Any

import httpx


class GIMSClient:
    # Task 0 확인 후 spec에서 확정한 실제 URL로 교체
    BASE_URL = "https://www.gims.go.kr/api"

    def __init__(self, service_key: str, timeout: float = 10.0) -> None:
        self._service_key = service_key
        # serviceKey is injected as a default client-level param. Methods must
        # NOT re-pass serviceKey in their own `params=...` argument, or the
        # default will be clobbered for that single request.
        self._client = httpx.Client(
            timeout=timeout, params={"serviceKey": service_key}
        )

    def list_stations(self, region: str | None = None) -> dict[str, Any]:
        params = {"region": region} if region else {}
        response = self._client.get(f"{self.BASE_URL}/stations", params=params)
        response.raise_for_status()
        return response.json()

    def get_groundwater_level(
        self, station_code: str, start: str, end: str
    ) -> dict[str, Any]:
        params = {"stationCode": station_code, "start": start, "end": end}
        response = self._client.get(
            f"{self.BASE_URL}/groundwater-level", params=params
        )
        response.raise_for_status()
        return response.json()

    def get_water_quality(self, station_code: str, year: str) -> dict[str, Any]:
        # Task 0 확인 후 year vs start/end 단위 조정
        params = {"stationCode": station_code, "year": year}
        response = self._client.get(
            f"{self.BASE_URL}/water-quality", params=params
        )
        response.raise_for_status()
        return response.json()

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "GIMSClient":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
