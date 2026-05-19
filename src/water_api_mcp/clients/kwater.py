"""K-water 공공데이터 개방포털 클라이언트.

호출 도메인은 `opendata.kwater.or.kr` 자체이지만 인증은 data.go.kr에서 발급
받은 ServiceKey를 사용한다. data.go.kr 경유 5개 사이트(K-water·NIER·가뭄·
하수도·상수도)는 모두 같은 키를 공유한다 — Config의 `data_go_kr_api_key`.

KEY_PARAM_NAME은 베이스 클래스 기본값 "serviceKey"를 그대로 사용한다.
"""
from __future__ import annotations

from water_api_mcp.clients._dataset_based import DatasetBasedClient


class KwaterClient(DatasetBasedClient):
    BASE_URL = "https://opendata.kwater.or.kr"
    ITEMS_KEY = "items"
    DEFAULT_FORMAT = "json"
