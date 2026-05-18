# water-api-mcp

한국 물 관련 정부 OpenAPI 3곳(한강홍수통제소·국가지하수정보센터·K-water 공공데이터 개방포털)을 MCP(Model Context Protocol)로 묶어, Claude 같은 LLM이 도구로 직접 호출할 수 있게 해주는 Python 패키지입니다.

> ⚠️ **사전 확인**: 일부 응답 스키마는 API 키 발급 후 실제 호출로 검증해야 합니다. 발급 후 도구가 정상 동작하지 않으면 [Issue](https://github.com/<USERNAME>/water-api-mcp/issues)를 열어주세요.

## ✨ 무엇을 할 수 있나

| 질문 예시 | 동작 |
|---|---|
| "한강대교 어제 수위는?" | HRFCO 도구로 관측소 코드 조회 → 시계열 조회 |
| "대전 지하수위 추세 보여줘" | GIMS 도구로 관측망 조회 → 시계열 조회 |
| "K-water에 다목적댐 발전량 데이터 있어?" | K-water 도구로 데이터셋 검색 → 데이터 조회 |
| "오늘 한반도에 비가 많이 온 지역" | HRFCO 강수량 도구로 여러 관측소 병렬 조회 |

## 🚀 빠른 시작 (3분)

### 1단계: API 키 발급

세 사이트 각각에서 키를 받습니다. (한 곳만 받아도 그 사이트의 도구는 사용 가능)

| 사이트 | 발급 URL | 소요 시간 |
|---|---|---|
| 한강홍수통제소 (HRFCO) | <https://www.hrfco.go.kr/web/openapiPage/intro.do> | 회원가입 후 즉시 |
| 국가지하수정보센터 (GIMS) | <https://www.gims.go.kr/apiIntro.do> | 활용신청 1~3영업일 |
| K-water 공공데이터 개방포털 | <https://opendata.kwater.or.kr/main.do> | 사이트 안내 참조 |

### 2단계: 설치 (PyPI 없이도 GitHub에서 바로)

```bash
# 즉시 실행 (uv 필요: https://docs.astral.sh/uv/)
uvx --from git+https://github.com/<USERNAME>/water-api-mcp water-api-mcp --help
```

또는 영구 설치:
```bash
uv tool install git+https://github.com/<USERNAME>/water-api-mcp
```

### 3단계: Claude Desktop 설정

`claude_desktop_config.json` (macOS: `~/Library/Application Support/Claude/`, Windows: `%APPDATA%\Claude\`)에 추가:

```json
{
  "mcpServers": {
    "water-api": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/<USERNAME>/water-api-mcp",
        "water-api-mcp"
      ],
      "env": {
        "HRFCO_API_KEY": "발급받은-HRFCO-키",
        "GIMS_API_KEY": "발급받은-GIMS-키",
        "KWATER_API_KEY": "발급받은-K-water-키"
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
water-api-mcp                # 통합 (3개 사이트 모두, 기본)
water-api-mcp --site all     # 통합 (명시적)
water-api-mcp --site hrfco   # 한강홍수통제소만 (5개 도구)
water-api-mcp --site gims    # 국가지하수정보센터만 (3개 도구)
water-api-mcp --site kwater  # K-water만 (2개 도구)
```

키가 없는 사이트의 도구는 통합 모드에서도 **자동으로 비활성화**됩니다. 예를 들어 GIMS 키만 있으면 GIMS 도구 3개만 노출됩니다.

## 📚 도구 목록 (총 10개)

### 한강홍수통제소 (HRFCO) — 5개

| 도구 | 설명 |
|---|---|
| `hrfco_list_stations` | 관측소 메타데이터 (수위·강수·댐·보) |
| `hrfco_get_waterlevel` | 수위·유량 시계열 |
| `hrfco_get_rainfall` | 강수량 시계열 |
| `hrfco_get_dam` | 댐 저수위·유입·방류 시계열 |
| `hrfco_get_weir` | 보 상·하류 수위·유량 시계열 |

### 국가지하수정보센터 (GIMS) — 3개

| 도구 | 설명 |
|---|---|
| `gims_list_stations` | 지하수 관측망 목록 (지역 필터 가능) |
| `gims_get_groundwater_level` | 지하수위 시계열 |
| `gims_get_water_quality` | 지하수 수질 측정자료 |

### K-water 공공데이터 개방포털 — 2개

| 도구 | 설명 |
|---|---|
| `kwater_search_datasets` | 411건 데이터셋 메타데이터 검색 (질의 + 카테고리 필터) |
| `kwater_get_dataset` | 데이터셋 id로 실제 데이터 조회 |

## 🧭 LLM 활용 흐름 예시

K-water 데이터는 **검색 → 조회 2단계**입니다:

```
사용자: "다목적댐 발전량 자료 있어?"
↓
LLM: kwater_search_datasets(query="다목적댐 발전") 호출
↓
응답에 데이터셋 ID와 description 포함됨
↓
LLM: kwater_get_dataset(dataset_id=...) 호출
↓
실제 데이터 반환
```

## 🚨 트러블슈팅

- **도구가 보이지 않음**: 환경변수가 제대로 전달되었는지 확인. Claude Desktop은 `claude_desktop_config.json`의 `env` 필드만 인식하며 OS 환경변수는 사용하지 않습니다.
- **`KEY_NAME missing → ... tools disabled` 메시지**: 해당 키가 비어 있거나 환경변수가 전달되지 않았습니다.
- **401 Unauthorized**: 키가 만료되었거나 잘못되었습니다. 발급 사이트에서 갱신.
- **GIMS 응답이 비어있음**: 일부 응답 필드는 placeholder입니다. 실제 GIMS API 명세 확인 후 보고해 주세요.

## 🗺️ 로드맵

**Phase 1 (완료)**: HRFCO + GIMS + K-water 자체 OpenAPI 통합

**Phase 2 (계획)**: 공공데이터포털(data.go.kr) 경유로 5개 사이트 추가
- 물환경정보시스템
- 하수도정보시스템
- RIMGIS 하천관리지리정보
- 국가가뭄정보포털
- 국가상수도정보시스템

## 🏗️ 개발

```bash
# 저장소 클론 + 개발 환경
git clone https://github.com/<USERNAME>/water-api-mcp
cd water-api-mcp
uv sync --extra dev

# 테스트 (현재 55개)
uv run pytest -v

# 로컬에서 MCP 서버 실행 (개발용)
$env:HRFCO_API_KEY = "..."
uv run water-api-mcp --site hrfco
```

## 📝 라이선스

MIT (자세한 내용은 [LICENSE](LICENSE) 참조)

## 🙏 데이터 출처

- 한강홍수통제소 (환경부)
- 국가지하수정보센터 (환경부 / K-water)
- K-water 공공데이터 개방포털 (한국수자원공사)

각 사이트의 이용약관과 표시·인용 의무를 준수해 주세요.
