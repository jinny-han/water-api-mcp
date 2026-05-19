"""하수도정보시스템 클라이언트.

한국환경공단이 data.go.kr에 등록한 하수도 보급률·공공하수처리시설·하수도
요금·분뇨처리시설 통계 데이터를 호출한다. 호출 도메인은 apis.data.go.kr
표준 게이트웨이 가정.

`KEY_PARAM_NAME`, `ITEMS_KEY`, `_default_index_path`는 베이스 클래스 기본값
그대로 사용한다.
"""
from __future__ import annotations

from water_api_mcp.clients._dataset_based import DatasetBasedClient


class SewageClient(DatasetBasedClient):
    BASE_URL = "https://apis.data.go.kr"
