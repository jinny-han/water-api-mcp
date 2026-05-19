"""국가가뭄정보포털 클라이언트.

data.go.kr ServiceKey를 사용해 K-water/행정안전부/농어촌공사가 등록한 가뭄
관련 데이터셋(SPI 지수·저수율·가뭄 예경보·농업용수 가뭄 등)을 호출한다.
호출 도메인은 apis.data.go.kr 표준 게이트웨이 가정.

`KEY_PARAM_NAME`, `ITEMS_KEY`, `_default_index_path`는 베이스 클래스 기본값
그대로 사용한다.
"""
from __future__ import annotations

from water_api_mcp.clients._dataset_based import DatasetBasedClient


class DroughtClient(DatasetBasedClient):
    BASE_URL = "https://apis.data.go.kr"
