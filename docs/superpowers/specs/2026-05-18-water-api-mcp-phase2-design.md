# water-api-mcp Phase 2 설계 문서

- 작성일: 2026-05-18
- 작성자: yangheeseok@kei.re.kr (with Claude)
- 상태: 초안 — 사용자 검토 대기
- 의존: Phase 1 완료 ([2026-05-15-water-api-mcp-design.md](2026-05-15-water-api-mcp-design.md))

## 1. 목적

Phase 1의 HRFCO 단일 사이트에 더해, **6개 사이트**를 공통 `DatasetBasedClient` 패턴으로 통합한다. 각 사이트는 자체 도메인 또는 data.go.kr 경유로 호출되지만, 인증 키와 데이터셋 인덱스만 갈아끼우면 같은 코드 골격으로 동작한다. LLM은 사이트별 **search → fetch 2단계** 패턴으로 데이터셋을 검색하고 조회한다.

## 2. 범위

### Phase 2 사이트 (6개)

| # | 사이트 | 호출 도메인 | 인증 키 | 인증 파라미터 |
|---|---|---|---|---|
| 1 | 국가지하수정보센터 (GIMS) | `www.gims.go.kr` | GIMS 자체 발급 | `KEY` |
| 2 | K-water 공공데이터 개방포털 | `opendata.kwater.or.kr` | data.go.kr ServiceKey | `serviceKey` |
| 3 | 물환경정보시스템 (NIER) | (사전 확인) | data.go.kr ServiceKey | `serviceKey` |
| 4 | 국가가뭄정보포털 | (사전 확인) | data.go.kr ServiceKey | `serviceKey` |
| 5 | 하수도정보시스템 | (사전 확인) | data.go.kr ServiceKey | `serviceKey` |
| 6 | 국가상수도정보시스템 | (사전 확인) | data.go.kr ServiceKey | `serviceKey` |

K-water·물환경·가뭄·하수도·상수도 5개 사이트는 모두 동일한 data.go.kr ServiceKey를 공유한다 (사용자가 data.go.kr에 한 번 가입하고 데이터셋별 활용신청만 추가).

### 명시적 제외

- **RIMGIS** (하천관리지리정보시스템): 자체 REST API가 거의 없고 PDF 보고서·SHP 파일 다운로드 위주. LLM이 사용하기 어려운 형식이라 Phase 2 범위 밖.

## 3. 기술 스택 (Phase 1과 동일)

추가 의존성 없음. Phase 1에서 이미 도입한 `httpx`, `mcp`, `xmltodict`, `python-dotenv`로 충분하다.

## 4. 아키텍처

### 4.1 공통 골격 `DatasetBasedClient`

6개 사이트가 모두 인스턴스화하는 베이스 클래스. 사이트 간 차이는 클래스 속성과 hook으로 흡수한다.

```python
# src/water_api_mcp/clients/_dataset_based.py
class DatasetBasedClient:
    """6개 Phase 2 사이트의 공통 베이스.

    각 사이트는 이 클래스를 상속하고 클래스 속성 4개를 override한다.
    응답 스키마가 표준과 다르면 _extract_items / _extract_error 도 override.
    """

    # === 사이트별 override 필요 ===
    BASE_URL: str = ""                    # 사이트 도메인 (예: https://www.gims.go.kr)
    KEY_PARAM_NAME: str = "serviceKey"    # GIMS는 "KEY", 나머지는 "serviceKey"
    ITEMS_KEY: str = "items"              # 응답 최상위에서 데이터 배열을 꺼낼 키
    DEFAULT_FORMAT: str = "json"          # "json" 또는 "xml"

    def __init__(
        self,
        auth_key: str,
        dataset_index: list[dict[str, Any]],
        timeout: float = 10.0,
    ) -> None: ...

    def search_datasets(
        self, query: str, category: str | None = None, limit: int = 20
    ) -> list[dict[str, Any]]:
        """로컬 인덱스에서 데이터셋 메타 검색. K-water 클라이언트와 동일 패턴."""
        ...

    def get_dataset(
        self, dataset_id: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """인덱스에서 dataset_id를 찾아 endpoint_path를 호출한다.
        사이트 BASE_URL + endpoint_path + auth_key + params 조합."""
        ...

    def _extract_items(self, raw: dict[str, Any]) -> list[dict[str, Any]]:
        """기본 구현은 raw[ITEMS_KEY]. 응답이 중첩(`response.body.items`)이면 override."""
        return raw.get(self.ITEMS_KEY, [])

    # context manager + close 등은 Phase 1 클라이언트 패턴 그대로
```

### 4.2 사이트별 클래스 = 클래스 속성만 다름

```python
# src/water_api_mcp/clients/gims_v2.py  (Phase 1의 gims.py를 대체)
class GIMSClient(DatasetBasedClient):
    BASE_URL = "https://www.gims.go.kr"
    KEY_PARAM_NAME = "KEY"
    ITEMS_KEY = "items"  # 사전 확인 후 확정

# src/water_api_mcp/clients/kwater_v2.py
class KwaterClient(DatasetBasedClient):
    BASE_URL = "https://opendata.kwater.or.kr"
    KEY_PARAM_NAME = "serviceKey"
    # ITEMS_KEY 등은 사전 확인 후 확정

# ... 나머지 4개도 같은 패턴
```

Phase 1에서 작성된 `clients/gims.py`, `clients/kwater.py`는 Phase 2에서 같은 파일 경로에 **덮어쓰기**로 재작성한다. 이전 구현은 git history에서 확인 가능 (Phase 1 마지막 커밋: `0424543`).

### 4.3 MCP 도구 = 사이트당 2개 × 6 = 12개

| 도구 | 설명 |
|---|---|
| `<site>_search_datasets(query, category?, limit?)` | 사이트별 데이터셋 메타 검색 |
| `<site>_get_dataset(dataset_id, params?)` | dataset_id로 실제 데이터 조회 |

prefix는 사이트 약칭: `gims`, `kwater`, `nier` (물환경), `drought` (가뭄), `sewage` (하수도), `waterworks` (상수도).

Phase 1과 합치면 통합 모드 총 도구 수 = HRFCO 6 + Phase 2 12 = **18개**.

### 4.4 도구 등록 — `tools/_dataset_tools.py` 공통 helper

```python
# src/water_api_mcp/tools/_dataset_tools.py
def register_dataset_tools(
    mcp: FastMCP,
    client: DatasetBasedClient,
    prefix: str,                # "gims", "kwater", ...
    source: str,                # 응답 envelope의 "source" 필드 값
) -> None:
    """2개 도구(<prefix>_search_datasets, <prefix>_get_dataset)를 등록한다."""
    ...
```

각 사이트의 `tools/<site>.py`는 이 helper를 호출하기만 함 (5~10줄).

## 5. 데이터셋 인덱스 형식

각 사이트의 `_data/<site>_index.json`에 저장.

```json
[
  {
    "id": "groundwater_well_info",
    "title": "국가지하수 측정망 관정 제원 정보",
    "description": "허가공/신고공/기타공 관정의 위치·구조·장비·시공 이력. 관측정 주소, 지하수 수위, 굴착 깊이, 위경도 등 포함.",
    "category": "지하수",
    "endpoint_path": "/api/openapi/groundwater/wellInfo",
    "required_params": ["station_code"],
    "optional_params": ["region"],
    "response_format": "json",
    "apply_url": "https://www.gims.go.kr/apiDetail.do?apiNo=12",
    "notes": "관측소 코드는 사이트에서 확인"
  }
]
```

- `id`: LLM이 `get_dataset(id=...)` 호출 시 사용 (URL에 안 들어감)
- `title`/`description`: search_datasets의 매칭 대상 (token-AND 매칭)
- `endpoint_path`: `BASE_URL + endpoint_path` 로 실제 호출 URL 조립
- `required_params` / `optional_params`: LLM에게 어떤 파라미터 필요한지 안내
- `apply_url` (선택): 이 데이터셋의 활용신청 페이지 URL. 다른 사용자가 이 패키지를 받아 쓸 때 자기 계정에서 신청해야 하므로, 검색 결과에 포함되어 LLM이 안내할 수 있도록 한다.

인덱스 entry는 raw dict로 search_datasets 결과에 통과되므로, `apply_url` 외에도 사이트별로 필요한 추가 필드를 자유롭게 넣을 수 있다 (예: `response_schema`, `pagination_supported`, `data_freshness`).

## 6. 환경 설정 / API 키

```
# .env
GIMS_API_KEY=...           # GIMS 자체 키 (gims.go.kr에서 활용신청)
DATA_GO_KR_API_KEY=...     # data.go.kr ServiceKey (5개 사이트 공유)
```

### 6.1 graceful degradation

- `Config.from_env()` 시 `available_sites()`가 도구 등록 대상 결정
- `GIMS_API_KEY` 없으면 GIMS 도구 2개 비활성
- `DATA_GO_KR_API_KEY` 없으면 K-water·NIER·가뭄·하수도·상수도 도구 10개 모두 비활성

`Config` 클래스에 필드 추가:
```python
@dataclass(frozen=True)
class Config:
    hrfco_api_key: str | None         # Phase 1
    gims_api_key: str | None          # Phase 2
    data_go_kr_api_key: str | None    # Phase 2 (5개 사이트 공유)
    # Phase 1의 kwater_api_key는 삭제 (data_go_kr_api_key로 흡수)
```

`available_sites()`는 5개 site에 대해 같은 키를 보고 활성/비활성 판정하도록 매핑 테이블 추가.

## 7. 에러 처리

Phase 1과 동일 정책. 추가 고려:

- **HTTP 200 + 본문에 errorCode** 형태의 한국 정부 API 응답: `DatasetBasedClient._extract_error(raw)` hook으로 사이트별 처리.
- **활용신청 미승인** (`INVALID_KEY` 등 사이트별 코드): hook이 `{"error": "...", "code": "...", "source": "..."}`로 정규화.

## 8. 통합 MCP 동작 방식

Phase 1 라우팅(`server.py`)에 사이트 5개 추가. `_VALID_SITES`와 `_enabled` 분기에 5개 site key 추가:

```python
_VALID_SITES = frozenset({
    "all", "hrfco", "gims", "kwater", "nier", "drought", "sewage", "waterworks"
})
```

`--site nier`처럼 사이트별로 끄고 켤 수 있게 한다.

## 9. Phase 2 단계 분할 (안전 장치 포함)

| 단계 | 작업 | 사용자 확인 게이트 |
|---|---|---|
| **A** | `DatasetBasedClient` 공통 골격 + `register_dataset_tools` helper + 단위 테스트 | 단위 테스트만 통과하면 됨 |
| **B** | GIMS 적용 (사용자 사전 확인 후 인덱스 작성) | 실호출로 최소 1개 데이터셋 성공 |
| **C** | K-water 적용 | 실호출 검증 |
| **D1** | 물환경(NIER) — 사용자 사전 확인 후 적용 | 실호출 검증 |
| **D2** | 가뭄 — 사용자 사전 확인 후 적용 | 실호출 검증 |
| **D3** | 하수도 — 사용자 사전 확인 후 적용 | 실호출 검증 |
| **D4** | 상수도 — 사용자 사전 확인 후 적용 | 실호출 검증 |
| **E** | 통합 점검 + README 업데이트 | 사용자 최종 점검 |

각 사이트(B~D4) 시작 전에 사용자가 다음을 확인하고 spec/구현에 반영:

1. 실제 호출 URL의 path 패턴
2. 인증 파라미터 이름 (대부분 `serviceKey`이지만 GIMS는 `KEY`)
3. 응답 최상위 키 (어디에서 `items` 배열을 꺼낼지)
4. 활용신청 단위 (전체 키 1개 vs 데이터셋별)

이 사전 확인 결과를 보고 `BASE_URL`, `KEY_PARAM_NAME`, `ITEMS_KEY` 값을 사이트 클래스에 채운다. 깨질 위험이 거의 없다.

## 10. 사전 확인 사항 (각 사이트 단계 시작 전)

각 사이트 단계가 시작되기 직전, 사용자가 사이트에 가입·활용신청·1건 호출 시도를 거쳐 다음 정보를 확보한다 (Phase 1 Task 0 패턴):

1. **활용신청 URL** (data.go.kr인지 사이트 자체인지)
2. **발급된 키 형식** (단순 토큰 vs URL-encoded long token)
3. **호출 URL의 정확한 path** (`/openapi/...`, `/openapi-data/service/...` 등)
4. **인증 파라미터 이름**
5. **샘플 응답의 최상위 구조** (json key 한 단계 또는 두 단계)
6. **활용신청 단위** (사이트 단위 / 데이터셋 단위)

이 결과를 spec 부록 (또는 별도 노트)에 누적 기록한다.

## 11. 비목표

- **데이터셋 인덱스 자동 스크래핑**: 사이트마다 인덱스 구조가 달라 비용 대비 효과 작음. 사용자가 직접 채우거나 small helper script로 일부 자동화.
- **데이터셋 간 통합 스키마**: 사이트별 응답 raw 그대로 반환 (Phase 1 정책 유지).
- **WMS/WFS 공간 데이터 처리**: GIS 이미지/벡터는 LLM이 직접 쓰기 어려워 별도 다룸 (Phase 3 이상).
- **인덱스의 전수 채움**: 사이트당 3~5개 핵심 데이터셋부터 시작, 사용 중 점진 추가.

## 12. Phase 2 종료 정의 (MVP)

다음 모두 충족 시 Phase 2 완료:

1. `DatasetBasedClient` 공통 골격 + 단위 테스트 통과
2. 6개 사이트 각각의 클래스가 골격을 상속하고 search/fetch 도구 등록
3. 각 사이트당 **최소 1개 데이터셋의 실호출 성공** (사용자 검증)
4. 통합 모드(`water-api-mcp --site all`)에서 도구 18개 모두 노출
5. `--site <name>`로 각 사이트별 노출 가능
6. `Config`가 `DATA_GO_KR_API_KEY` 1개로 5개 사이트 모두 활성/비활성 처리
7. README 업데이트: 사이트별 키 발급 절차 + 예제

데이터셋 인덱스의 양은 점진적 — Phase 2 종료 시점에 사이트당 3~5개면 OK, 사용 중 추가.

## 13. 마이그레이션 (Phase 1과의 호환)

- Phase 1의 `clients/hrfco.py`, `tools/hrfco.py`, `tools/_helpers.py`: **변경 없음**
- Phase 1의 `clients/gims.py`, `clients/kwater.py`, `tools/gims.py`, `tools/kwater.py`, `_data/kwater_index.json`: **Phase 2에서 재작성**. 기존 코드는 backup으로 git history에 남음.
- Phase 1의 `Config`: `kwater_api_key` 삭제 + `data_go_kr_api_key` 추가. `gims_api_key`는 유지.
- 기존 58개 테스트 중 GIMS·K-water 관련은 Phase 2 새 클라이언트에 맞게 재작성. HRFCO·config 기본·smoke 테스트는 변경 없음.
