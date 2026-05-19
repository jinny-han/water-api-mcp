"""물환경정보시스템(NIER) 클라이언트.

data.go.kr ServiceKey를 사용해 국립환경과학원이 등록한 수질측정망·자동측정망·
조류경보제 등 데이터셋을 호출한다. 호출 도메인은 apis.data.go.kr 표준 게이트
웨이를 가정한다. (실제 도메인이 다르면 BASE_URL을 조정.)

KEY_PARAM_NAME, _default_index_path는 베이스 클래스 기본값(`serviceKey`,
`_data/nier_index.json`)을 그대로 사용한다.
"""
from __future__ import annotations

from water_api_mcp.clients._dataset_based import DatasetBasedClient


class NierClient(DatasetBasedClient):
    BASE_URL = "http://apis.data.go.kr"
    ITEMS_KEY = "items"
    DEFAULT_FORMAT = "json"
