# water-api-mcp 설계 문서

- 작성일: 2026-05-15
- 작성자: yangheeseok@kei.re.kr (with Claude)
- 상태: 초안 — 사용자 검토 대기

## 1. 목적

한국 물 관련 정부 사이트들이 제공하는 OpenAPI를 하나의 Python 패키지로 묶고, 사이트별/통합 진입점을 가진 MCP 서버를 만든다. LLM(Claude 등)이 도구 호출만으로 실시간 수문·지하수·댐·수질·상수도 데이터를 활용할 수 있도록 한다.

## 2. 범위

### Phase 1 — HRFCO 단일 사이트
- 한강홍수통제소 (HRFCO) — `api.hrfco.go.kr`, 자체 서비스키, 5개 카테고리(waterlevel/rainfall/dam/bo/fldfct)가 단일 URL 패턴으로 통일된 단순 구조.

### Phase 2 — "데이터셋 인덱스 + endpoint 매핑" 공통 패턴 (Phase 1 완료 후)
다음 사이트들은 모두 "데이터셋별 활용신청 + 각자 다른 endpoint URL + 단일 키로 여러 데이터셋 호출" 구조다. 인증 키 종류와 호출 도메인만 다르므로 공통 클라이언트 골격으로 묶어 구현한다.

| 사이트 | 호출 도메인 | 인증 키 종류 | 인증 파라미터 |
|---|---|---|---|
| 국가지하수정보센터 (GIMS) | `www.gims.go.kr` | GIMS 자체 발급 | `KEY` |
| K-water 공공데이터 개방포털 | `opendata.kwater.or.kr` | data.go.kr ServiceKey | `serviceKey` |
| 물환경정보시스템 (NIER) | data.go.kr 또는 자체 | data.go.kr ServiceKey | `serviceKey` |
| 하수도정보시스템 | data.go.kr 경유 | data.go.kr ServiceKey | `serviceKey` |
| RIMGIS 하천관리지리정보 | 자체 (`www.river.go.kr`) | 미확정 (data.go.kr 경유 가능성) | 미확정 |
| 국가가뭄정보포털 | data.go.kr 또는 자체 | data.go.kr ServiceKey | `serviceKey` |
| 국가상수도정보시스템 | data.go.kr (K-water 서비스 `15090339`) | data.go.kr ServiceKey | `serviceKey` |

Phase 2의 공통 골격: `clients/dataset_based.py` (가칭) — `DatasetBasedClient(auth_key, key_param_name, dataset_index)` 형태로 7개 사이트가 같은 클래스를 인스턴스화한다. 데이터셋 인덱스는 사이트별로 `_data/<site>_index.json`에 저장한다.

**Phase 1 작업 중 작성된 GIMS·K-water 클라이언트/도구 코드는 placeholder로 보존**되어 있다. Phase 2에서 위 공통 골격에 맞춰 재설계하면서 흡수한다.

### 명시적 제외
- 물모아: 단독 서비스가 존재하지 않음 (MyWater로 흡수). 별도 트랙 없음.
- WAMIS: 자체 OpenAPI 페이지는 있으나 실질 API는 HRFCO로 통합. HRFCO 도구가 곧 WAMIS 커버.
- MyWater 자체: 시민용 웹 포털, API 없음. 데이터는 K-water 통합 포털에서 가져옴.

## 3. 기술 스택

- 언어/런타임: Python 3.11+
- MCP SDK: 공식 Python SDK (`mcp` 패키지)
- HTTP 클라이언트: `httpx` (async/sync 모두 지원)
- XML 파싱: `xmltodict` (한국 정부 API XML 응답 대응)
- 패키지 관리: `uv`
- 진입점 라우팅: `argparse` + `--site` 옵션

## 4. 아키텍처

### 4.1 단일 패키지 + 다중 진입점

```
water-api-mcp/
├── pyproject.toml
├── README.md
├── docs/
│   └── superpowers/specs/2026-05-15-water-api-mcp-design.md
├── src/
│   └── water_api_mcp/
│       ├── __init__.py
│       ├── server.py              # 진입점 라우터: --site hrfco|gims|kwater|all
│       ├── config.py              # 환경변수에서 API 키 로드
│       ├── clients/               # 사이트별 HTTP 클라이언트 (도구 정의와 분리)
│       │   ├── __init__.py
│       │   ├── hrfco.py
│       │   ├── gims.py
│       │   └── kwater.py
│       └── tools/                 # MCP 도구 정의 (사이트별)
│           ├── __init__.py
│           ├── hrfco.py
│           ├── gims.py
│           └── kwater.py
└── tests/
    ├── clients/
    │   ├── test_hrfco_client.py
    │   ├── test_gims_client.py
    │   └── test_kwater_client.py
    └── tools/
        ├── test_hrfco_tools.py
        ├── test_gims_tools.py
        └── test_kwater_tools.py
```

### 4.2 진입점

```
water-api-mcp                # 통합 모드 (= --site all)
water-api-mcp --site all     # 통합 (명시적)
water-api-mcp --site hrfco   # HRFCO 도구만
water-api-mcp --site gims    # GIMS 도구만
water-api-mcp --site kwater  # K-water 도구만
```

`--site` 미지정 시 `all`과 동일하게 동작. 내부적으로 `server.py`가 `--site` 인자에 따라 `tools/<site>.py`의 `register_tools(mcp)` 함수를 선택적으로 호출. 통합 모드는 모든 사이트의 `register_tools`를 차례로 호출.

`pyproject.toml`에 진입점 등록:
```toml
[project.scripts]
water-api-mcp = "water_api_mcp.server:main"
```

### 4.3 도구 네이밍 — prefix 패턴

통합 MCP에서도 도구 충돌이 나지 않도록 모든 도구 이름은 `<site>_<verb>_<noun>` 형식:
- `hrfco_get_waterlevel`, `hrfco_list_stations`
- `gims_get_groundwater_level`
- `kwater_search_datasets`, `kwater_get_dataset`

사이트별 모드에서도 동일 prefix를 유지 (도구 이름의 의미적 일관성을 위해).

## 5. 도구 정의

### 5.1 HRFCO 도구 (6개)

> ⚠️ 아래 응답 필드는 **예상값**이다. 구현 첫 단계에서 실제 API 응답을 점검한 뒤 확정한다.

| 도구 | 파라미터 | 예상 응답 |
|---|---|---|
| `hrfco_get_waterlevel` | `station_code: str, start: str(YYYYMMDDHHMM), end: str, interval: "10M"\|"1H"\|"1D" = "1H", limit: int = 1000` | 시계열 [{time, water_level_m, flow_rate_m3s}] |
| `hrfco_get_rainfall` | `station_code, start, end, interval, limit` | 시계열 [{time, rainfall_mm}] |
| `hrfco_get_dam` | `dam_code, start, end, interval, limit` | [{time, storage_level_m, inflow_m3s, outflow_m3s}] |
| `hrfco_get_weir` | `weir_code, start, end, interval, limit` | [{time, upstream_level, downstream_level, flow}] |
| `hrfco_list_stations` | `type: "waterlevel"\|"rainfall"\|"dam"\|"bo"` | [{code, name, river, lat, lon}] (좌표 포함됨) |
| `hrfco_get_floodforecast` | `edt: str(YYYYMMDD)\|None = None` | [{ANCDT, OBSNM, KIND, RVRNM, STTCURHGT, ...}] — 이벤트 목록 (시계열 아님) |

API URL 패턴:
- 시계열: `https://api.hrfco.go.kr/{ServiceKey}/{type}/list/{interval}/{station}/{start}/{end}.json`
- 홍수예보 발령: `https://api.hrfco.go.kr/{ServiceKey}/fldfct/list[/edt].json`

페이징: `limit`을 초과한 응답은 응답 본문에 `truncated: true`와 마지막 timestamp를 포함하여 LLM이 후속 호출을 결정할 수 있도록 한다.

### 5.2 GIMS 도구 (3개)

> ⚠️ 파라미터·응답 모두 **예상값**이다. GIMS 활용신청 승인 후 실제 API 명세를 확인하여 확정한다. 특히 `gims_get_water_quality`의 `year` 단위 vs `start/end` 단위는 실제 명세에 맞춰 조정한다.

| 도구 | 파라미터(예상) | 예상 응답 |
|---|---|---|
| `gims_get_groundwater_level` | `station_code, start, end, limit: int = 1000` | 시계열 [{time, level_m, temp_c, ec_uscm}] |
| `gims_get_water_quality` | `station_code, year` (또는 start/end — API 확인 후) | 수질 측정자료 |
| `gims_list_stations` | `region: str = None` | [{code, name, region, lat?, lon?}] |

GIMS는 속성 API(XML/JSON) + 공간 API(WMS/WFS)를 함께 제공하지만, Phase 1에서는 속성 API만 다룬다. 공간 데이터(WMS/WFS)는 LLM이 직접 호출하기 어려운 형식이라 별도 평가 후 Phase 2에서 결정.

### 5.3 K-water 도구 (2개) — 검색 + 조회 패턴

K-water opendata 포털은 411건 데이터셋이 있어 1:1 매핑이 불가능하다. 2단계 도구로 모든 데이터셋을 다룬다.

| 도구 | 파라미터 | 응답 |
|---|---|---|
| `kwater_search_datasets` | `query: str, category: "수자원"\|"수질"\|"기타" = None, dataset_type: "API"\|"FILE" = None, limit: int = 20` | [{id, title, description, category, dataset_type, format, fields}] |
| `kwater_get_dataset` | `dataset_id: str, params: dict = {}` | 데이터셋 응답 (구조는 데이터셋마다 다름) |

LLM 흐름:
1. `kwater_search_datasets("다목적댐 발전")` → 결과에서 적합한 dataset_id 선택
2. `kwater_get_dataset(dataset_id, params={...})` → 실제 데이터

**검색 구현의 분기**: K-water opendata가 외부 노출 검색 API를 제공하면 그것을 사용한다. 제공하지 않으면 **fallback**으로 패키지 빌드 시 411건 메타데이터를 정적 인덱스(JSON)로 동봉하고 `kwater_search_datasets`는 인덱스를 로컬에서 필터링한다. 어느 쪽인지는 사전 확인 사항 10.3에서 결정한다.

### 5.4 총합
HRFCO 5 + GIMS 3 + K-water 2 = **10개 도구** (통합 모드 기준).

## 6. 환경 설정 / API 키

### 6.1 환경변수
사용자가 각 사이트에서 직접 키를 발급받아 환경변수로 전달:
- `HRFCO_API_KEY` — HRFCO 자체 발급
- `GIMS_API_KEY` — GIMS 활용신청 후 발급
- `KWATER_API_KEY` — K-water 공공데이터 개방포털 키 (Phase 1 첫 작업에서 발급 절차 확인 필요)

### 6.2 graceful degradation
키가 없는 사이트의 도구는 등록 시점에 비활성화하고, MCP 도구 목록에서 제외. 시작 시 stderr에 "HRFCO_API_KEY 미설정 → 5개 도구 비활성화" 식의 로그 출력.

### 6.3 MCP 클라이언트 설정 예시 (Claude Desktop)
```json
{
  "mcpServers": {
    "water-api": {
      "command": "uvx",
      "args": ["water-api-mcp"],
      "env": {
        "HRFCO_API_KEY": "...",
        "GIMS_API_KEY": "...",
        "KWATER_API_KEY": "..."
      }
    }
  }
}
```

## 7. 에러 처리 / 캐싱

### 7.1 에러 처리

키 누락은 시작 시점에 처리한다(6.2 graceful degradation). 7.1은 **런타임 호출 실패**만 다룬다.

- 업스트림 4xx/5xx: MCP 도구 응답에 `{"error": "...", "status": <code>, "source": "hrfco"}` 형태로 반환
- 네트워크 타임아웃: 기본 10초, 재시도는 하지 않음 (LLM이 판단해서 재호출)
- 런타임 인증 거부(키 만료·서비스키 거부): 명시적인 에러 메시지로 반환하고 "관리자에게 키 갱신 요청" 안내 포함
- 응답 잘림: 페이징 정책(5.1 참고)에 따라 `truncated: true`와 cursor 정보 반환

### 7.2 캐싱
- Phase 1에서는 **캐싱 없음**. 정부 API 호출 제한이 일반적으로 1,000~10,000건/일이라 LLM 사용 패턴(소량·간헐적)에서는 캐싱 없이도 충분.
- 캐싱 필요성이 드러나면 Phase 2에서 in-memory TTL 캐시 추가 검토.

## 8. 통합 MCP 동작 방식

통합 MCP는 별도 프로세스나 프록시를 사용하지 않는다. 단일 프로세스 안에서 `tools/hrfco.py`, `tools/gims.py`, `tools/kwater.py`의 `register_tools(mcp)` 함수를 모두 호출하여 도구 10개를 한 MCP 인스턴스에 등록한다.

이 방식의 장점:
- 디버깅이 단일 프로세스로 단순
- 자식 프로세스/프록시 오버헤드 없음
- 진입점 분기는 `--site` 인자 처리만 추가하면 끝

## 9. Phase 2 확장 계획

Phase 2 사이트들은 모두 data.go.kr 경유로 API를 제공한다. 따라서:
- `clients/datagokr.py` — data.go.kr 공통 호출 모듈 (ServiceKey 인증)
- `tools/nier.py`, `tools/sewage.py`, `tools/rimgis.py`, `tools/drought.py`, `tools/waterworks.py` — 각 사이트별 도구 (data.go.kr의 특정 API ID를 호출)
- 환경변수 `DATA_GO_KR_API_KEY` 추가 (data.go.kr는 단일 키로 모든 API 호출 가능)

Phase 1의 아키텍처를 그대로 따르므로 추가 설계 변경 없음.

## 10. 사전 확인 사항 (Phase 1 착수 전)

다음 항목은 Phase 1 작업 첫 단계에서 사용자가 직접 확인해야 한다 (Claude는 외부망 조회만 가능, 키 발급 불가):

1. **HRFCO 서비스키 발급 + 실제 응답 스키마**: `hrfco.go.kr/web/openapiPage/intro.do`에서 발급. 발급 후 대표 호출(예: `hrfco_list_stations` 대응) 1회로 좌표 포함 여부 등 5.1의 예상 스키마를 확정한다.
2. **GIMS 활용신청 + 실제 명세**: `gims.go.kr/apiIntro.do`에서 신청 후 키 발급(승인 대기 시간 발생 가능). 발급 후 `gims_get_water_quality`가 `year` 단위인지 `start/end` 단위인지 등 5.2의 예상 명세를 확정한다.
3. **K-water 인증 방식 확인**: `opendata.kwater.or.kr`에서 API 항목 1건을 클릭하여 인증이 ① 자체 키, ② data.go.kr ServiceKey 위임, ③ 미인증 공개 중 어느 것인지 확정. 이에 따라 `KWATER_API_KEY` 변수 사용 여부 결정.
4. **K-water 검색 API 존재 확인**: 포털이 외부에서 호출 가능한 데이터셋 검색·메타데이터 API를 제공하는지 확인. **제공 안 하면 fallback 경로** = 패키지 빌드 시 411건 메타데이터를 스크래핑해 정적 JSON 인덱스로 동봉(5.3 참고).
5. **K-water의 411건 중 "API" 타입 개수**: 포털 페이지의 필터 동작이 SPA여서 외부에서는 정확히 계산 어려움. 사용자가 직접 확인하면 도구 description에 반영.

## 11. 비목표 (Non-goals)

- 데이터 시각화/차트 생성 — MCP는 raw 데이터만 반환, 시각화는 LLM 또는 사용자가 처리
- 데이터셋 간 정규화/통합 스키마 — 사이트별 raw 형태 유지 (LLM이 해석)
- 인증 키의 자동 발급/순환 — 사용자가 수동 관리
- 도구 단위 권한 분리 — 모든 도구는 동일 권한
- 로컬 캐시/저장 — 호출 결과는 메모리에서만

## 12. 성공 기준 (Phase 1 완료 조건)

### 단위 테스트 (자동)
1. 클라이언트별 단위 테스트(`tests/clients/`)는 응답 모킹으로 통과
2. `register_tools` 호출 후 MCP 인스턴스의 도구 목록 검증 테스트 통과

### 통합 점검 체크리스트 (수동, 키 필요)
3. `uv run water-api-mcp` 가 통합 모드로 10개 도구를 노출하고 MCP Inspector에서 도구 목록이 보임
4. 3개 사이트 각각의 키가 설정된 상태에서 대표 도구 1개씩 실제 API 호출 → 정상 응답:
   - `hrfco_list_stations(type="waterlevel")`
   - `gims_list_stations()`
   - `kwater_search_datasets(query="댐")`
5. `--site` 옵션(hrfco/gims/kwater/all/미지정)별로 노출 도구 수가 예상과 일치
6. 키 누락 시나리오: 해당 사이트의 키만 빼고 실행 → 그 사이트 도구가 도구 목록에서 빠지고 stderr에 비활성 로그 출력

### 문서
7. README에 (a) 키 발급 절차, (b) MCP 클라이언트 설정 예시(Claude Desktop·Claude Code), (c) 도구 10개 한국어 설명 포함

### 외부 의존 (사용자가 직접 처리)
8. 10번 사전 확인 사항 1~5번 항목 모두 결과가 정해져 있고 문서에 반영됨
