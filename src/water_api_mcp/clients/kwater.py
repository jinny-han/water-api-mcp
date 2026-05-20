"""K-water 공공데이터 개방포털 클라이언트.

K-water가 data.go.kr에 등록한 데이터셋은 표준 게이트웨이
`apis.data.go.kr/B500001/...`을 통해 호출된다. 옛 도메인
`opendata.kwater.or.kr`은 deprecated — 메타데이터의 description에도
"변경전: opendata.kwater.or.kr → 변경후: apis.data.go.kr/B500001"이 명시되어 있다.

data.go.kr 경유 5개 사이트(K-water·NIER·가뭄·하수도·상수도)는 모두 같은
ServiceKey를 공유한다 — Config의 `data_go_kr_api_key`.

`KEY_PARAM_NAME`, `ITEMS_KEY`, `_default_index_path`는 베이스 클래스 기본값
그대로 사용한다.
"""
from __future__ import annotations

from water_api_mcp.clients._dataset_based import DatasetBasedClient


class KwaterClient(DatasetBasedClient):
    BASE_URL = "https://apis.data.go.kr"
