"""K-water 공공데이터 개방포털 클라이언트.

호출 도메인은 `opendata.kwater.or.kr` 자체이지만 인증은 data.go.kr에서 발급
받은 ServiceKey를 사용한다. data.go.kr 경유 5개 사이트(K-water·NIER·가뭄·
하수도·상수도)는 모두 같은 키를 공유한다 — Config의 `data_go_kr_api_key`.
"""
from __future__ import annotations

from importlib.resources import files
from pathlib import Path

from water_api_mcp.clients._dataset_based import DatasetBasedClient


class KwaterClient(DatasetBasedClient):
    BASE_URL = "https://opendata.kwater.or.kr"
    KEY_PARAM_NAME = "serviceKey"
    ITEMS_KEY = "items"
    DEFAULT_FORMAT = "json"

    @classmethod
    def _default_index_path(cls) -> Path:
        return Path(
            str(files("water_api_mcp") / "_data" / "kwater_index.json")
        )
