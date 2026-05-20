# search_datasets 전체 훑기(browse) 모드 설계

날짜: 2026-05-20

## 배경 / 문제

`water-api-mcp`의 Phase 2 사이트(GIMS·K-water·NIER·가뭄·하수도·상수도)는
데이터셋 카탈로그(인덱스)를 `search_datasets`(키워드 검색) → `get_dataset`(호출)
2단계로 사용한다. 이번 실전 테스트에서 Claude가 인덱스를 **키워드 검색으로만,
표면적으로** 접근해 "인덱스에 있는 데이터를 정확히 제공하지 못하는" 실패가
반복됐다. 두 가지 원인:

1. **검색 놓침 (0건)** — 검색어가 인덱스 표현과 다르면 빈 결과가 된다.
   - "수원시설" 검색 → 0건. 실제 데이터는 "취수시설"(15089952)이라는 다른 말로 존재.
   - "하수도 보급률" 검색 → 0건.
2. **내부 미파악** — 검색돼도 데이터셋 안의 operation·반환 필드를 안 봐서
   적합 여부를 잘못 판단한다.
   - 15099046은 "하수처리" 검색 결과에 있었지만, 그 안의
     "하수도 처리시설 정보 조회" operation을 놓쳤다.
   - 그 operation은 이름만 보면 "시설 제원" 같지만 실제 반환은
     "처리시설코드, 처리시설명"뿐(제원 아님)이라, 반환 필드를 봐야 알 수 있다.

두 문제의 공통 뿌리: **Claude가 사이트 전체를 한눈에 훑어보지 못하고,
데이터셋이 "무엇을 반환하는지"를 가볍게 확인할 수단이 없다.**

## 목표

- Claude가 사이트 전체 데이터셋을 한 번에 훑어 후보를 빠짐없이 파악한다(검색 놓침 해결).
- 각 데이터셋이 "어떤 기능(operation)으로 무슨 값(필드)을 반환하는지"를 슬림하게
  보여 내부를 파악한다(내부 미파악 해결).
- 도구 개수를 늘리지 않는다.

## 비목표 (YAGNI)

- 전용 `list_datasets`/`browse`/`describe` 도구 추가 (도구가 19→25개로 비대해짐).
- data.go.kr 메타데이터 API 실시간 외부 검색 (인덱스 밖 데이터 탐색).
- 동의어 사전 (LLM 유연성 + 기존 동의어 재시도 가이드로 충분).

## 설계

### 1. 동작 분기 — `search_datasets`

`query` 유무로 두 모드로 분기한다.

| query | 모드 | 반환 | limit 기본 |
|---|---|---|---|
| 빈 문자열/공백 | 전체 훑기 | 사이트 전체를 **슬림 목록**으로 | 무제한(전체) |
| 키워드 있음 | 상세 검색 (기존) | 토큰 매칭 + **상세**(operations 필드 전체) | 20 |

- `limit`을 호출자가 명시하면 두 모드 모두 그 값으로 자른다. 빈 검색은 기본이
  무제한일 뿐이며, 명시적 `limit`은 존중한다.
- `category` 필터는 두 모드 모두 적용(기존 유지).
- 검색 토큰 매칭 범위(title·description·keywords·operation_name·response_params_ko)는
  기존대로 유지.

### 2. 슬림 뷰 스키마 (전체 훑기 모드)

각 항목은 "무엇을 주는지"를 압축한 헤더 역할:

```json
{
  "id": "15099046",
  "title": "한국수자원공사_하수처리장 일일 수질",
  "summary": "위탁 운영 하수처리장의 유입·방류수 일일 수질현황",
  "category": "환경기상",
  "operations": [
    {
      "name": "하수도 일일 수질 정보 조회 서비스",
      "returns": "처리시설코드, 처리시설명, 수온, 유입수BOD, 유입량, 방류수BOD, 방류량 ..."
    },
    {
      "name": "하수도 처리시설 정보 조회 서비스",
      "returns": "처리시설코드, 처리시설"
    }
  ],
  "apply_url": "https://www.data.go.kr/data/15099046/openapi.do"
}
```

**포함/제외 규칙:**

- 포함: `id`, `title`, `summary`, `category`, `operations[].name`,
  `operations[].returns`, `apply_url`
- 제외: 요청 파라미터, 영문 필드명, 공통 메타 필드(결과코드·결과메시지·
  한 페이지 결과 수·페이지번호·전체 결과 수 등 노이즈), 긴 원본 설명

### 3. 슬림 변환 로직

`search_datasets` 내부에 슬림 변환 헬퍼를 추가한다.

- `summary`: `description` 앞부분(~100자)을 잘라 사용.
- `operations[].name`: 기존 `operation_name`.
- `operations[].returns`: `response_params_ko`에서 한글 필드명만 추출하고,
  공통 메타 필드(아래 집합)는 제거한 뒤 **전체를 콤마로 연결**(개수 상한 없음 —
  한글 필드명이라 20개여도 ~100자로 짧다). 스키마 예시의 `...`는 지면 생략 표시일
  뿐 실제로는 생략하지 않는다.
  - 메타 필드 제거 집합(예): `결과코드`, `결과메시지`, `한 페이지 결과 수`,
    `페이지번호`, `전체 결과 수`, `데이터 총 개수`, `데이터 순번`.

### 4. 도구 description 변경 — `_dataset_tools.py`

`search_datasets` 설명에 전체 훑기 흐름을 명시한다(기존 동의어 재시도 가이드는 유지):

> 먼저 `query=""`로 전체 목록을 훑어보라. 각 데이터셋의 제목·요약과 함께 어떤
> 조회 기능(operations)이 있고 무슨 필드를 반환하는지(returns)가 슬림하게 나오므로
> 원하는 데이터를 빠짐없이 파악할 수 있다. 후보를 찾으면 키워드로 검색해 상세를
> 확인하거나 바로 `get_dataset(id, operation)`으로 호출한다.
> - `query=""`: 사이트 전체 슬림 목록(탐색용)
> - `query="키워드"`: 매칭 데이터셋 상세(확인용)

## 영향 받는 파일

- `src/water_api_mcp/clients/_dataset_based.py` — `search_datasets` 분기 + 슬림 변환 헬퍼
- `src/water_api_mcp/tools/_dataset_tools.py` — 도구 description
- `tests/clients/test_dataset_based.py` — 슬림/상세 분기 테스트
- `tests/tools/test_kwater_tools.py` — 슬림 응답 envelope 테스트

## 테스트 계획

`test_dataset_based.py`:
- 빈 검색(`query=""`) → 슬림 형태: 각 항목에 `operations[].name`+`returns` 있고
  요청 파라미터·영문 필드는 없음.
- 빈 검색 → 전체 반환(limit 무시, 샘플 인덱스 전부).
- `returns`에 공통 메타 필드(결과코드/페이지번호 등) 제외 확인.
- `summary`가 원본 description보다 짧게 잘림.
- 키워드 검색(`query="..."`) → 상세 형태(기존 operations 필드 그대로) 회귀 확인.
- `category` 필터가 빈 검색에도 적용.

`test_kwater_tools.py`:
- 빈 검색 시 슬림 응답이 `{source, data}` envelope로 감싸지는지 1개.
