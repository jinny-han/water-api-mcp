"""국가지하수정보센터(GIMS) OpenAPI 클라이언트.

DatasetBasedClient를 상속해 GIMS 고유 속성만 정의한다. 인증은 GIMS 자체 발급
키로 `KEY=` 파라미터를 통해 전달한다. 호출 URL은 `https://www.gims.go.kr` +
데이터셋별 endpoint_path.

`_default_index_path`는 베이스 클래스의 규약(`_data/gims_index.json`)을
그대로 사용한다.
"""
from __future__ import annotations

from water_api_mcp.clients._dataset_based import DatasetBasedClient


class GIMSClient(DatasetBasedClient):
    BASE_URL = "https://www.gims.go.kr"
    KEY_PARAM_NAME = "KEY"
    ITEMS_KEY = "items"
    DEFAULT_FORMAT = "json"
