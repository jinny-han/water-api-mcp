"""국가지하수정보센터(GIMS) OpenAPI 클라이언트.

DatasetBasedClient를 상속해 GIMS 고유 속성만 정의한다. 인증은 GIMS 자체 발급
키로 `KEY=` 파라미터를 통해 전달한다. 호출 URL은 `https://www.gims.go.kr` +
데이터셋별 endpoint_path.
"""
from __future__ import annotations

from importlib.resources import files
from pathlib import Path

from water_api_mcp.clients._dataset_based import DatasetBasedClient


class GIMSClient(DatasetBasedClient):
    BASE_URL = "https://www.gims.go.kr"
    KEY_PARAM_NAME = "KEY"
    ITEMS_KEY = "items"
    DEFAULT_FORMAT = "json"

    @classmethod
    def _default_index_path(cls) -> Path:
        return Path(
            str(files("water_api_mcp") / "_data" / "gims_index.json")
        )
