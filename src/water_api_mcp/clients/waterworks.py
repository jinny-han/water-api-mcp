"""국가상수도정보시스템 클라이언트.

data.go.kr ServiceKey로 K-water가 등록한 상수도 관련 데이터셋(상수도법정
수질정보 등)을 호출한다. 호출 도메인은 apis.data.go.kr 표준 게이트웨이.

`KEY_PARAM_NAME`, `ITEMS_KEY`, `_default_index_path`는 베이스 클래스 기본값
그대로 사용한다.
"""
from __future__ import annotations

from water_api_mcp.clients._dataset_based import DatasetBasedClient


class WaterworksClient(DatasetBasedClient):
    BASE_URL = "https://apis.data.go.kr"
