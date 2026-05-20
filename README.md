# water-api-mcp

한국 물 관련 정부 OpenAPI 7개를 MCP(Model Context Protocol)로 묶어, Claude 같은 LLM이 도구로 직접 호출할 수 있게 해주는 Python 패키지입니다.

**현재 사용 가능 (Phase 1 + Phase 2 완료)**: 한강홍수통제소(HRFCO) · 국가지하수정보센터(GIMS) · K-water 공공데이터 개방포털 · 물환경정보시스템(NIER) · 국가가뭄정보포털 · 하수도정보시스템 · 국가상수도정보시스템.

**사이트 도구 18개** (HRFCO 6 + 나머지 6사이트 × 2) **+ 상태 안내 도구 `water_api_status` 1개**. 키가 발급된 사이트만 자동 활성화되며, 키가 없는 사이트는 `water_api_status`를 호출해 어떤 키를 어디서 발급받는지 안내받을 수 있습니다.

> ℹ️ data.go.kr 경유 6개 사이트(GIMS·K-water·NIER·가뭄·하수도·상수도)의 데이터셋 인덱스 **259건이 호출 endpoint까지 자동으로 채워져 있습니다.** 사용자는 data.go.kr에서 원하는 데이터셋을 **활용신청**하고 키만 설정하면 즉시 호출할 수 있습니다. 자세한 흐름은 아래 "데이터셋 인덱스" 섹션 참고.

## ✨ 무엇을 할 수 있나

| 질문 예시 | 동작 |
|---|---|
| "한강대교 어제 수위는?" | `hrfco_list_stations` → `hrfco_get_waterlevel` |
| "오늘 비 많이 온 지역" | `hrfco_get_rainfall` 병렬 호출 |
| "현재 활성 홍수예보 있어?" | `hrfco_get_floodforecast` |
| "지하수 관측망 자료 뭐 있어?" | `gims_search_datasets("")` → `gims_get_dataset(id)` |
| "다목적댐 발전량 데이터 있어?" | `kwater_search_datasets("다목적댐 발전")` → `kwater_get_dataset(id)` |
| "수질측정망 데이터 보여줘" | `nier_search_datasets("수질")` → `nier_get_dataset(id)` |
| "SPI 가뭄지수는?" | `drought_search_datasets("SPI")` → `drought_get_dataset(id)` |
| "하수도 보급률 통계" | `sewage_search_datasets("보급률")` → `sewage_get_dataset(id)` |
| "상수도 수질검사 결과" | `waterworks_search_datasets("수질")` → `waterworks_get_dataset(id)` |

## 🚀 빠른 시작

### 1단계: API 키 발급

| 사이트 | 발급 위치 | 환경변수 |
|---|---|---|
| 한강홍수통제소 (HRFCO) | <https://www.hrfco.go.kr/web/openapiPage/intro.do> | `HRFCO_API_KEY` |
| 국가지하수정보센터 (GIMS) | <https://www.gims.go.kr/apiIntro.do> (활용신청 1~3영업일) | `GIMS_API_KEY` |
| **그 외 5개 사이트** (K-water·NIER·가뭄·하수도·상수도) | <https://www.data.go.kr> 회원가입 + 사용할 데이터셋마다 활용신청 | `DATA_GO_KR_API_KEY` (1개 키 공유) |

data.go.kr 키 하나가 5개 사이트를 동시에 활성화합니다. 한 번만 발급받고 사용할 데이터셋마다 활용신청 클릭하면 됩니다.

### 2단계: 설치 (PyPI 없이도 GitHub에서 바로)

```bash
# 즉시 실행 (uv 필요: https://docs.astral.sh/uv/)
uvx --from git+https://github.com/heeseokuyang/water-api-mcp water-api-mcp --help
```

또는 영구 설치:
```bash
uv tool install git+https://github.com/heeseokuyang/water-api-mcp
```

### 2.5단계: 키 보관 — `.env` 파일 (선택)

로컬에서 직접 호출(개발·시험)하실 거라면 `.env` 파일이 가장 편합니다. 저장소를 클론한 위치에서:

```bash
cp .env.example .env
# .env 파일을 열어 발급받은 키를 채워 넣음
```

`.env`는 `.gitignore`에 포함돼 있어 커밋되지 않습니다. **이미 설정된 OS 환경변수가 있으면 그것이 우선**합니다 (Claude Desktop 설정의 `env` 필드가 .env에 의해 덮어써지지 않도록).

### 3단계: Claude Desktop 설정

`claude_desktop_config.json` (macOS: `~/Library/Application Support/Claude/`, Windows: `%APPDATA%\Claude\`)에 추가:

```json
{
  "mcpServers": {
    "water-api": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/heeseokuyang/water-api-mcp",
        "water-api-mcp"
      ],
      "env": {
        "HRFCO_API_KEY": "발급받은-HRFCO-키",
        "GIMS_API_KEY": "발급받은-GIMS-키",
        "DATA_GO_KR_API_KEY": "발급받은-data.go.kr-ServiceKey"
      }
    }
  }
}
```

Claude Desktop을 재시작하면 채팅창 아래에 도구 아이콘이 나타납니다.

### Cursor / Claude Code

`.cursor/mcp.json` 또는 `.mcp.json`에 동일한 형식으로 추가합니다.

## 🛠 사이트 일부만 사용하고 싶다면

`--site` 옵션으로 특정 사이트의 도구만 노출할 수 있습니다.

```bash
water-api-mcp                   # 통합 (모든 사이트, 기본)
water-api-mcp --site hrfco      # 한강홍수통제소 (6 도구)
water-api-mcp --site gims       # 국가지하수정보센터 (2 도구)
water-api-mcp --site kwater     # K-water (2 도구)
water-api-mcp --site nier       # 물환경정보시스템 (2 도구)
water-api-mcp --site drought    # 국가가뭄정보포털 (2 도구)
water-api-mcp --site sewage     # 하수도정보시스템 (2 도구)
water-api-mcp --site waterworks # 국가상수도정보시스템 (2 도구)
```

키가 없는 사이트의 도구는 통합 모드에서도 **자동으로 비활성화**됩니다.

## 📚 도구 목록 (총 18개)

### 한강홍수통제소 (HRFCO) — 6개

| 도구 | 설명 |
|---|---|
| `hrfco_list_stations` | 관측소 메타데이터 (수위·강수·댐·보) |
| `hrfco_get_waterlevel` | 수위·유량 시계열 |
| `hrfco_get_rainfall` | 강수량 시계열 |
| `hrfco_get_dam` | 댐 저수위·유입·방류 시계열 |
| `hrfco_get_weir` | 보 상·하류 수위·유량 시계열 |
| `hrfco_get_floodforecast` | 홍수예보 발령 정보 |

### Phase 2 사이트들 (사이트당 search + fetch 2개씩)

각 사이트마다 두 가지 도구가 등록됩니다:
- `<site>_search_datasets(query, category?, limit?)` — 사이트의 데이터셋 인덱스에서 메타정보 검색
- `<site>_get_dataset(dataset_id, params?)` — 검색 결과의 id로 실제 데이터 조회

| 사이트 | 도구 prefix | 설명 |
|---|---|---|
| 국가지하수정보센터 | `gims_` | 지하수위·수질·관정 제원 등 |
| K-water 공공데이터 개방포털 | `kwater_` | 다목적댐·발전량·저수율·시화조력 등 411건 |
| 물환경정보시스템 (NIER) | `nier_` | 수질측정망·자동측정망·조류경보 등 |
| 국가가뭄정보포털 | `drought_` | SPI 가뭄지수·저수율·가뭄 예경보 등 |
| 하수도정보시스템 | `sewage_` | 보급률·공공하수처리시설·하수도요금 등 |
| 국가상수도정보시스템 | `waterworks_` | 상수도법정수질정보·광역상수도 등 |

## 🧭 LLM 활용 흐름 (Phase 2 사이트)

Phase 2 사이트는 **(전체 훑기 →) 검색 → 조회** 흐름으로 데이터를 찾습니다.

**① 전체 훑기 — `query=""`** (어떤 데이터가 있는지 모르거나 키워드 검색이 0건일 때)

```
LLM: kwater_search_datasets(query="")
↓
사이트 전체를 슬림 목록으로 — 각 데이터셋의 제목·요약과 함께
어떤 조회 기능(operations)이 있고 무슨 필드를 반환하는지(returns)가 보임
[{id, title, summary, operations: [{name, returns}], apply_url}, ...]
```

검색어가 인덱스 표현과 달라 못 찾는 일을 막고, 데이터셋이 "무엇을 주는지"까지 한눈에 파악할 수 있습니다.

**② 검색 → 조회** (원하는 데이터를 알 때)

```
사용자: "다목적댐 발전량 자료 보여줘"
↓
LLM: kwater_search_datasets(query="다목적댐 발전")   # 키워드 검색 = 상세
↓
{source: "kwater", data: [{id, title, endpoint_path, operations: [...], ...}]}
↓
LLM: kwater_get_dataset(dataset_id="...", params={...})
↓
실제 데이터 반환
```

> 한 데이터셋에 조회 기능(operation)이 여럿이면(예: 상수도시설정보 = 취수/정수/가압) `kwater_get_dataset(id, operation="정수시설")`처럼 기능을 골라 호출합니다.

## 📦 데이터셋 인덱스 (Phase 2 사이트)

Phase 2 사이트는 `src/water_api_mcp/_data/<site>_index.json` 파일에 미리 정의된 데이터셋 카탈로그를 기반으로 작동합니다. **이 저장소에는 6개 사이트의 호출 가능한 데이터셋 259건이 이미 채워져 있습니다** (data.go.kr 메타데이터 API로 자동 수집, 호출 endpoint까지 자동 입력):

| 사이트 | 데이터셋 수 |
|---|---|
| K-water (한국수자원공사) | 77 |
| 하수도 (한국환경공단) | 76 |
| NIER (국립환경과학원) | 47 |
| 가뭄 (다부처) | 35 |
| 상수도 (K-water 부분집합) | 13 |
| GIMS (K-water 부분집합) | 11 |

각 항목엔 제목·설명·운영기관·키워드·요청파라미터(영문/한국어)·응답필드·**호출 endpoint(`endpoint_path`)**·활용신청 URL이 포함됩니다. 데이터셋 수는 `list_id` 단위로 dedupe되었고, 호출 endpoint가 없는 항목(파일 다운로드형·지자체 인벤토리 등록물 등)은 제외되어 **인덱스의 모든 항목은 활용신청 후 즉시 호출 가능**합니다.

### 자동 갱신 (선택)

새 데이터셋이 등록되거나 기존 데이터셋이 변경되면 다음 명령으로 인덱스를 갱신할 수 있습니다:

```bash
python -m uv run python scripts/refresh_indexes.py
```

이 스크립트는 `DATA_GO_KR_API_KEY`로 `공공데이터활용지원센터_목록조회서비스`(data.go.kr ID `15077093`)를 호출합니다. 위 API의 활용신청이 별도로 필요합니다 (자동 승인, 1회).

### 설치 후 동작 확인 (선택)

발급한 키로 실제 호출까지 잘 되는지 한 번에 점검하려면:

```bash
python -m uv run python scripts/e2e_smoke.py
```

서버를 실제로 띄워 MCP 프로토콜로 initialize → 도구 목록 → search/get 실호출 → 키 누락 안내까지 검증합니다 (실제 키·네트워크 필요).

### 데이터셋 호출 흐름

인덱스의 모든 항목은 **호출 endpoint(`endpoint_path`)가 이미 채워져 있어**, 활용신청과 키 설정만 끝나면 바로 호출됩니다. 각 항목 형식:

```json
{
  "id": "15099026",
  "title": "한국수자원공사_다목적댐 발전량",
  "description": "다목적댐의 월별 발전실적 정보",
  "category": "산업고용",
  "keywords": "발전 실적,전력거래량,...",
  "endpoint_path": "/B500001/electric/elcpPerformance/elcpPerformancelist",
  "operations": [{ "operation_name": "...", "request_params_en": "...", "response_params_ko": "..." }],
  "apply_url": "https://www.data.go.kr/data/15099026/openapi.do"
}
```

사용자가 할 일은 4단계뿐입니다:
1. 검색 결과(`<site>_search_datasets`)에서 원하는 데이터셋의 `apply_url`로 이동
2. data.go.kr(GIMS는 자체 사이트)에서 **활용신청** 클릭 — 대부분 즉시 자동승인
3. `DATA_GO_KR_API_KEY`(또는 `GIMS_API_KEY`)를 `.env`/환경변수에 설정
4. `<site>_get_dataset(dataset_id, params)` 호출 → 실제 데이터 수신

#### 한 데이터셋에 기능이 여러 개일 때 — `operation` 인자

일부 데이터셋은 한 ID 안에 조회 기능(operation)을 여러 개 가집니다 (검색 결과의 `operations` 배열이 2개 이상). 이때 `operation` 인자로 원하는 기능을 골라야 합니다. 미지정 시 첫 번째(대표) 기능만 호출됩니다.

```python
# 상수도시설정보(15089952)는 취수/정수/가압 3개 기능을 가짐
kwater_get_dataset("15089952")                       # 취수시설 (대표)
kwater_get_dataset("15089952", operation="정수시설")  # 정수시설
kwater_get_dataset("15089952", operation="가압시설")  # 가압시설
```

`operation` 값은 `operations[].operation_name`에 대한 부분 문자열로 매칭됩니다. 없는 이름이면 사용 가능한 기능 목록을 알려주고, 여러 개에 걸리면 더 구체적으로 지정하라고 안내합니다.

> 인덱스에 없는 신규 데이터셋을 추가하려면 위 "자동 갱신"의 `refresh_indexes.py`를 다시 실행하면 됩니다. 스크립트가 메타데이터 API의 `operation_url`(없으면 활용신청 페이지 HTML)에서 endpoint를 자동 추출해 채웁니다.

### 왜 `apply_url`이 중요한가

한국 공공API는 **사용자별 인증** 모델입니다. 다른 사람이 이 패키지를 받아 써도, 그 사람은 자기 ServiceKey를 발급받고 데이터셋마다 자기 계정에서 활용신청을 클릭해야 합니다 (대부분 즉시 승인).

인덱스에 `apply_url`을 넣어두면 검색 결과에 자동으로 포함되어, LLM이 "이 데이터셋은 [링크]에서 먼저 신청하세요"라고 사용자에게 안내해 줄 수 있습니다. 안 넣어도 동작은 하지만 다른 사용자의 부담이 큽니다.

## 🚨 트러블슈팅

- **특정 사이트 도구가 안 보임**: 해당 사이트의 API 키가 없어 비활성화된 상태입니다. `water_api_status` 도구를 호출하면 어떤 키가 없고 어디서 발급받는지 알려줍니다. (키가 하나도 없어도 `water_api_status`는 항상 떠 있습니다.)
- **도구가 전혀 보이지 않음**: 환경변수가 제대로 전달되었는지 확인. Claude Desktop은 `claude_desktop_config.json`의 `env` 필드만 인식하며 OS 환경변수는 사용하지 않습니다.
- **`KEY_NAME missing → ... tools disabled` 메시지**: 해당 키가 비어 있거나 환경변수가 전달되지 않았습니다.
- **401 Unauthorized**: 키가 만료되었거나 잘못되었습니다. 발급 사이트에서 갱신.
- **403 Forbidden**: 해당 데이터셋을 아직 활용신청하지 않았습니다. 검색 결과의 `apply_url`에서 신청하세요 (대부분 즉시 자동승인).
- **404 Not Found**: 인덱스의 `endpoint_path`가 실제 API와 다릅니다. `refresh_indexes.py`로 인덱스를 갱신하거나 사이트 호출 가이드를 재확인하세요.
- **`unknown dataset_id`**: 해당 id가 사이트 인덱스에 없습니다. 먼저 `<site>_search_datasets`로 검색하세요.
- **`<site>_search_datasets`가 빈 배열 반환**: 검색어가 공식 용어와 다를 수 있습니다. 동의어로 재시도하거나 토큰을 줄여보세요 (예: 수원시설 → 취수시설).

## 🗺️ 로드맵

**완료**:
- Phase 1: HRFCO (도구 6개, 실호출 검증 완료)
- Phase 2: GIMS · K-water · NIER · 가뭄 · 하수도 · 상수도 (도구 12개, 호출 가능 데이터셋 259건 완비, 실호출 검증 완료)

**향후 가능한 확장**:
- RIMGIS 하천관리지리정보 (현재 제외 — REST API 거의 없음, PDF/SHP 다운로드 위주)
- 더 풍부한 데이터셋 인덱스 (사용 중 점진 추가)
- WMS/WFS 공간 데이터 처리 (LLM 친화 변환 필요)

## 🏗️ 개발

```bash
# 저장소 클론 + 개발 환경
git clone https://github.com/heeseokuyang/water-api-mcp
cd water-api-mcp
uv sync --extra dev

# 테스트 (현재 95개)
uv run pytest -v

# 로컬에서 MCP 서버 실행 (개발용)
$env:HRFCO_API_KEY = "..."
uv run water-api-mcp --site hrfco
```

## 📝 라이선스

MIT (자세한 내용은 [LICENSE](LICENSE) 참조)

## 🙏 데이터 출처

- 환경부 한강홍수통제소
- 환경부 국가지하수정보센터
- 한국수자원공사 공공데이터 개방포털
- 국립환경과학원 물환경정보시스템
- 행정안전부·K-water 국가가뭄정보포털
- 한국환경공단 하수도정보시스템
- 한국수자원공사 국가상수도정보시스템

각 사이트의 이용약관과 표시·인용 의무를 준수해 주세요. 모든 데이터셋 메타·인용 출처는 해당 기관에 있습니다.
