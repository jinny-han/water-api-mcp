# water-api-mcp Phase 2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 6개 사이트(GIMS·K-water·NIER·가뭄·하수도·상수도)를 공통 `DatasetBasedClient` 패턴으로 묶어 search+fetch 도구 12개를 추가하고, Phase 1과 합쳐 통합 모드 총 18개 도구를 제공한다.

**Architecture:** `DatasetBasedClient` 베이스 클래스 + 사이트별 서브클래스(클래스 속성 4개만 override) + `_data/<site>_index.json` 데이터셋 인덱스. MCP 도구는 사이트당 search+fetch 2개씩 공통 helper로 등록. 환경변수는 `GIMS_API_KEY`와 `DATA_GO_KR_API_KEY` 2개 (5개 사이트가 후자를 공유).

**Tech Stack:** Phase 1과 동일 — Python 3.11+, uv, httpx, mcp, xmltodict, pytest, respx, python-dotenv. 추가 의존성 없음.

**Spec:** [docs/superpowers/specs/2026-05-18-water-api-mcp-phase2-design.md](../specs/2026-05-18-water-api-mcp-phase2-design.md)

**Phase 1 spec / plan:** [Phase 1 spec](../specs/2026-05-15-water-api-mcp-design.md), [Phase 1 plan](2026-05-15-water-api-mcp-phase1.md)

---

## File Structure (변경 + 신규)

### 신규 파일
- `src/water_api_mcp/clients/_dataset_based.py` — 공통 베이스 클래스
- `src/water_api_mcp/tools/_dataset_tools.py` — search/fetch 도구 등록 헬퍼
- `src/water_api_mcp/clients/nier.py` — 물환경정보시스템 클라이언트
- `src/water_api_mcp/clients/drought.py` — 가뭄 클라이언트
- `src/water_api_mcp/clients/sewage.py` — 하수도 클라이언트
- `src/water_api_mcp/clients/waterworks.py` — 상수도 클라이언트
- `src/water_api_mcp/tools/nier.py`
- `src/water_api_mcp/tools/drought.py`
- `src/water_api_mcp/tools/sewage.py`
- `src/water_api_mcp/tools/waterworks.py`
- `src/water_api_mcp/_data/gims_index.json` — GIMS 시드 인덱스
- `src/water_api_mcp/_data/nier_index.json`
- `src/water_api_mcp/_data/drought_index.json`
- `src/water_api_mcp/_data/sewage_index.json`
- `src/water_api_mcp/_data/waterworks_index.json`
- `tests/clients/test_dataset_based.py`
- `tests/clients/test_nier_client.py`, `test_drought_client.py`, `test_sewage_client.py`, `test_waterworks_client.py`
- `tests/tools/test_nier_tools.py`, `test_drought_tools.py`, `test_sewage_tools.py`, `test_waterworks_tools.py`

### 재작성 파일 (Phase 1 코드 덮어쓰기)
- `src/water_api_mcp/clients/gims.py` — `DatasetBasedClient` 상속 형태로 재작성
- `src/water_api_mcp/clients/kwater.py` — `DatasetBasedClient` 상속 형태로 재작성
- `src/water_api_mcp/tools/gims.py` — `_dataset_tools` helper 사용
- `src/water_api_mcp/tools/kwater.py` — `_dataset_tools` helper 사용
- `src/water_api_mcp/_data/kwater_index.json` — 인덱스 형식 통일
- `tests/clients/test_gims_client.py`
- `tests/clients/test_kwater_client.py`
- `tests/tools/test_gims_tools.py`
- `tests/tools/test_kwater_tools.py`

### 수정 파일
- `src/water_api_mcp/config.py` — `kwater_api_key` 삭제, `data_go_kr_api_key` 추가
- `src/water_api_mcp/server.py` — 라우팅 확장 (8 site 지원, 5개 사이트가 `DATA_GO_KR_API_KEY` 공유)
- `tests/test_config.py` — Config 마이그레이션 반영
- `tests/test_server_routing.py` — 18 도구·8 site 반영
- `.env.example` — `DATA_GO_KR_API_KEY` 추가, `KWATER_API_KEY` 삭제
- `README.md` — 사이트별 키 발급 절차 + 새 도구 12개 안내

---

## Task 0: 사용자 사전 작업 (BLOCKING — 사이트 가입·활용신청)

각 사이트 단계 시작 전에 사용자가 수행하는 작업이다. **GIMS·data.go.kr 가입은 시간이 걸리니 Task 1·2 진행과 병행해서 미리 진행** 권장.

- [ ] **Step 1: data.go.kr 회원가입**

<https://www.data.go.kr> 회원가입. 한 번만.

- [ ] **Step 2: GIMS는 이미 진행됨**

Phase 1 중 사용자가 이미 GIMS 활용신청 진행. 인증키 확보됨.

- [ ] **Step 3: 5개 사이트 데이터셋 사전 조사**

각 사이트가 어떤 데이터셋을 제공하는지, 어느 데이터셋을 핵심으로 가져갈지 확인. data.go.kr에서 다음 키워드로 검색:

| 사이트 | 검색 키워드 | 운영기관 키워드 |
|---|---|---|
| K-water | "K-water", "한국수자원공사", "다목적댐" | "한국수자원공사" |
| NIER (물환경) | "물환경", "수질측정망", "조류경보" | "국립환경과학원" |
| 가뭄 | "가뭄", "SPI", "가뭄지수" | "한국수자원공사" (가뭄 분야), "행정안전부" |
| 하수도 | "하수도", "하수처리시설", "하수도 보급률" | "한국환경공단" |
| 상수도 | "상수도", "수돗물 수질" | "한국수자원공사" |

각 사이트당 사용해보고 싶은 데이터셋 3~5개의 ID·URL을 메모. 이 정보가 Task 3~8 시작 시점에 필요.

- [ ] **Step 4: 활용신청 (사이트별 적용 단계 직전에 수행)**

사이트별 작업 시작 직전에 사용하려는 데이터셋들의 활용신청 클릭. data.go.kr은 보통 즉시 승인이지만 일부는 1~3영업일 대기.

**완료 조건:** 사용자가 5개 사이트의 사용 데이터셋 후보 목록을 정리했다고 알리면 다음 단계 진행.

---

## Task 1: 공통 골격 — `DatasetBasedClient`

**Files:**
- Create: `src/water_api_mcp/clients/_dataset_based.py`
- Create: `tests/clients/test_dataset_based.py`

- [ ] **Step 1: 테스트 작성 (실패해야 함)**

`tests/clients/test_dataset_based.py`:

```python
import json
from pathlib import Path

import httpx
import pytest
import respx

from water_api_mcp.clients._dataset_based import DatasetBasedClient


SAMPLE_INDEX = [
    {
        "id": "DS001",
        "title": "수질측정망 운영결과",
        "description": "전국 하천·호소 수질측정망 BOD/COD 등 월 측정자료",
        "category": "수질",
        "endpoint_path": "/api/quality/list",
        "required_params": [],
        "optional_params": ["region"],
    },
    {
        "id": "DS002",
        "title": "지하수위 측정자료",
        "description": "국가지하수 관측망 시간별 수위 자료",
        "category": "지하수",
        "endpoint_path": "/api/groundwater/level",
        "required_params": ["station_code"],
        "optional_params": [],
    },
]


class _SampleClient(DatasetBasedClient):
    BASE_URL = "https://example.go.kr"
    KEY_PARAM_NAME = "serviceKey"
    ITEMS_KEY = "items"


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


def test_search_datasets_by_query(index_path: Path) -> None:
    client = _SampleClient(auth_key="k", index_path=index_path)
    results = client.search_datasets(query="수질")
    assert [r["id"] for r in results] == ["DS001"]


def test_search_datasets_multi_token_and(index_path: Path) -> None:
    client = _SampleClient(auth_key="k", index_path=index_path)
    results = client.search_datasets(query="지하수 측정")
    assert [r["id"] for r in results] == ["DS002"]


def test_search_datasets_category_filter(index_path: Path) -> None:
    client = _SampleClient(auth_key="k", index_path=index_path)
    results = client.search_datasets(query="", category="지하수")
    assert [r["id"] for r in results] == ["DS002"]


def test_search_datasets_limit(index_path: Path) -> None:
    client = _SampleClient(auth_key="k", index_path=index_path)
    results = client.search_datasets(query="", limit=1)
    assert len(results) == 1


@respx.mock
def test_get_dataset_builds_url_with_key_and_params(index_path: Path) -> None:
    route = respx.get("https://example.go.kr/api/quality/list").mock(
        return_value=httpx.Response(200, json={"items": [{"k": "v"}]})
    )

    client = _SampleClient(auth_key="my-key", index_path=index_path)
    result = client.get_dataset("DS001", params={"region": "대전"})

    assert result == {"items": [{"k": "v"}]}
    query = route.calls[0].request.url.query.decode()
    assert "serviceKey=my-key" in query
    assert "region=" in query  # 한글 인코딩되어 있을 수 있으므로 키만 체크


def test_get_dataset_raises_on_unknown_id(index_path: Path) -> None:
    client = _SampleClient(auth_key="k", index_path=index_path)
    with pytest.raises(ValueError, match="unknown dataset_id"):
        client.get_dataset("BOGUS")


def test_get_dataset_rejects_empty_id(index_path: Path) -> None:
    client = _SampleClient(auth_key="k", index_path=index_path)
    with pytest.raises(ValueError, match="dataset_id"):
        client.get_dataset("")


@respx.mock
def test_get_dataset_upstream_error_raises(index_path: Path) -> None:
    respx.get("https://example.go.kr/api/quality/list").mock(
        return_value=httpx.Response(500)
    )

    client = _SampleClient(auth_key="k", index_path=index_path)
    with pytest.raises(httpx.HTTPStatusError):
        client.get_dataset("DS001")


@respx.mock
def test_extract_items_can_be_overridden(index_path: Path) -> None:
    """ITEMS_KEY 외에 _extract_items override로 중첩 응답 처리 가능."""

    class NestedClient(_SampleClient):
        def _extract_items(self, raw):
            return raw.get("response", {}).get("body", {}).get("items", [])

    respx.get("https://example.go.kr/api/quality/list").mock(
        return_value=httpx.Response(
            200, json={"response": {"body": {"items": [{"k": "nested"}]}}}
        )
    )

    client = NestedClient(auth_key="k", index_path=index_path)
    raw = client.get_dataset("DS001")
    # raw는 가공 안 된 응답. extract_items는 별도 메서드.
    assert client._extract_items(raw) == [{"k": "nested"}]


def test_context_manager_closes(index_path: Path) -> None:
    with _SampleClient(auth_key="k", index_path=index_path) as client:
        pass
    assert client._client.is_closed
```

- [ ] **Step 2: 테스트 실패 확인**

```powershell
python -m uv run pytest tests/clients/test_dataset_based.py -v
```

기대: `ModuleNotFoundError: No module named 'water_api_mcp.clients._dataset_based'`

- [ ] **Step 3: 베이스 클래스 구현**

`src/water_api_mcp/clients/_dataset_based.py`:

```python
"""Phase 2 사이트들이 공유하는 베이스 클라이언트.

각 사이트는 이 클래스를 상속하고 클래스 속성 4개(BASE_URL, KEY_PARAM_NAME,
ITEMS_KEY, DEFAULT_FORMAT)만 override한다. 응답 구조가 표준과 다르면
`_extract_items` 메서드를 override한다.

데이터셋 인덱스(JSON)는 인스턴스 생성 시 주입한다. K-water 411건 사례처럼
도구로 모두 노출할 수 없는 대량 데이터셋도 LLM이 search → fetch 2단계로
접근할 수 있게 해 준다.
"""
from __future__ import annotations

import json
import threading
from importlib.resources import files
from pathlib import Path
from typing import Any

import httpx


class DatasetBasedClient:
    BASE_URL: str = ""
    KEY_PARAM_NAME: str = "serviceKey"
    ITEMS_KEY: str = "items"
    DEFAULT_FORMAT: str = "json"

    def __init__(
        self,
        auth_key: str,
        index_path: Path | None = None,
        timeout: float = 10.0,
    ) -> None:
        if not self.BASE_URL:
            raise NotImplementedError(
                f"{type(self).__name__} must set BASE_URL"
            )
        self._auth_key = auth_key
        self._client = httpx.Client(
            timeout=timeout, params={self.KEY_PARAM_NAME: auth_key}
        )
        self._index_path = index_path or self._default_index_path()
        self._index_cache: list[dict[str, Any]] | None = None
        self._index_lock = threading.Lock()

    @classmethod
    def _default_index_path(cls) -> Path:
        """서브클래스가 override해서 자신의 _data/<site>_index.json을 가리킨다."""
        raise NotImplementedError(
            f"{cls.__name__} must override _default_index_path "
            "(or callers must pass index_path explicitly)"
        )

    def _load_index(self) -> list[dict[str, Any]]:
        if self._index_cache is None:
            with self._index_lock:
                if self._index_cache is None:
                    text = self._index_path.read_text(encoding="utf-8")
                    self._index_cache = json.loads(text)
        return self._index_cache

    def search_datasets(
        self,
        query: str,
        category: str | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        items = self._load_index()
        results: list[dict[str, Any]] = []
        tokens = query.strip().lower().split()
        for item in items:
            if category and item.get("category") != category:
                continue
            if tokens:
                haystack = (
                    item.get("title", "") + " " + item.get("description", "")
                ).lower()
                if not all(t in haystack for t in tokens):
                    continue
            results.append(item)
            if len(results) >= limit:
                break
        return results

    def get_dataset(
        self, dataset_id: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if not dataset_id or not dataset_id.strip():
            raise ValueError("dataset_id must be a non-empty string")

        index = self._load_index()
        entry = next((it for it in index if it.get("id") == dataset_id), None)
        if entry is None:
            raise ValueError(
                f"unknown dataset_id {dataset_id!r}; "
                f"call search_datasets first"
            )

        endpoint_path = entry["endpoint_path"]
        url = f"{self.BASE_URL}{endpoint_path}"
        response = self._client.get(url, params=params or {})
        response.raise_for_status()
        return response.json()

    def _extract_items(self, raw: dict[str, Any]) -> list[dict[str, Any]]:
        """기본은 raw[ITEMS_KEY]. 응답이 중첩이면 서브클래스가 override."""
        return raw.get(self.ITEMS_KEY, [])

    def close(self) -> None:
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
```

- [ ] **Step 4: 테스트 통과 확인**

```powershell
python -m uv run pytest tests/clients/test_dataset_based.py -v
```

기대: 9 PASS.

- [ ] **Step 5: 전체 회귀 확인**

```powershell
python -m uv run pytest -v
```

기대: 기존 63 + 새 9 = 72 PASS.

- [ ] **Step 6: 커밋**

```bash
git add src/water_api_mcp/clients/_dataset_based.py tests/clients/test_dataset_based.py
git commit -m "feat: DatasetBasedClient base for Phase 2 sites (search + fetch + index)"
```

---

## Task 2: Config 마이그레이션 — `data_go_kr_api_key` 추가, `kwater_api_key` 삭제

**Files:**
- Modify: `src/water_api_mcp/config.py`
- Modify: `tests/test_config.py`

- [ ] **Step 1: 테스트 수정 — 새 환경변수 검증**

`tests/test_config.py`의 기존 함수들에서 `KWATER_API_KEY`를 모두 `DATA_GO_KR_API_KEY`로 교체. 추가로 새 변수가 5개 사이트(`kwater`, `nier`, `drought`, `sewage`, `waterworks`)에 모두 매핑되는 것을 확인.

`tests/test_config.py` 전체를 다음 내용으로 교체:

```python
import pytest
from water_api_mcp.config import Config


def test_from_env_reads_all_keys(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "h-key")
    monkeypatch.setenv("GIMS_API_KEY", "g-key")
    monkeypatch.setenv("DATA_GO_KR_API_KEY", "d-key")

    config = Config.from_env()

    assert config.hrfco_api_key == "h-key"
    assert config.gims_api_key == "g-key"
    assert config.data_go_kr_api_key == "d-key"


def test_from_env_missing_keys_become_none(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    for var in ("HRFCO_API_KEY", "GIMS_API_KEY", "DATA_GO_KR_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    config = Config.from_env()

    assert config.hrfco_api_key is None
    assert config.gims_api_key is None
    assert config.data_go_kr_api_key is None


def test_available_sites_hrfco_and_gims_only(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "h")
    monkeypatch.setenv("GIMS_API_KEY", "g")
    monkeypatch.delenv("DATA_GO_KR_API_KEY", raising=False)

    config = Config.from_env()

    assert config.available_sites() == {"hrfco", "gims"}


def test_available_sites_data_go_kr_unlocks_five_sites(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    """DATA_GO_KR_API_KEY 하나로 5개 사이트(kwater/nier/drought/sewage/waterworks)
    모두 활성화된다."""
    monkeypatch.delenv("HRFCO_API_KEY", raising=False)
    monkeypatch.delenv("GIMS_API_KEY", raising=False)
    monkeypatch.setenv("DATA_GO_KR_API_KEY", "d")

    config = Config.from_env()

    assert config.available_sites() == {
        "kwater", "nier", "drought", "sewage", "waterworks"
    }


def test_available_sites_all_keys_present(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "h")
    monkeypatch.setenv("GIMS_API_KEY", "g")
    monkeypatch.setenv("DATA_GO_KR_API_KEY", "d")

    config = Config.from_env()

    assert config.available_sites() == {
        "hrfco", "gims", "kwater", "nier", "drought", "sewage", "waterworks"
    }


def test_from_env_empty_string_treated_as_missing(
    monkeypatch: pytest.MonkeyPatch, no_dotenv: None
) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "")
    monkeypatch.delenv("GIMS_API_KEY", raising=False)
    monkeypatch.delenv("DATA_GO_KR_API_KEY", raising=False)

    config = Config.from_env()

    assert config.hrfco_api_key is None


# ---- .env 동작 검증 ----------------------------------------------------------


def test_dotenv_file_is_loaded_from_cwd(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("HRFCO_API_KEY=from-dotenv\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    for var in ("HRFCO_API_KEY", "GIMS_API_KEY", "DATA_GO_KR_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    config = Config.from_env()

    assert config.hrfco_api_key == "from-dotenv"


def test_existing_env_var_wins_over_dotenv(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("HRFCO_API_KEY=from-dotenv\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HRFCO_API_KEY", "from-os-env")

    config = Config.from_env()

    assert config.hrfco_api_key == "from-os-env"


def test_missing_dotenv_is_silently_ignored(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    monkeypatch.chdir(tmp_path)
    for var in ("HRFCO_API_KEY", "GIMS_API_KEY", "DATA_GO_KR_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    config = Config.from_env()

    assert config.hrfco_api_key is None
```

- [ ] **Step 2: 테스트 실행 (실패해야 함)**

```powershell
python -m uv run pytest tests/test_config.py -v
```

기대: `data_go_kr_api_key` 미존재 등으로 실패.

- [ ] **Step 3: `config.py` 수정**

`src/water_api_mcp/config.py`를 다음으로 교체:

```python
"""환경변수 기반 설정. 키가 없는 사이트는 도구 등록 시점에 비활성화된다.

키 로딩 우선순위:
  1. 이미 설정된 OS 환경변수 (가장 우선)
  2. 현재 작업 디렉토리의 `.env` 파일 (있을 경우)
  3. 둘 다 없으면 None (해당 사이트 비활성화)

DATA_GO_KR_API_KEY 하나가 K-water·물환경(NIER)·가뭄(drought)·하수도(sewage)·
상수도(waterworks) 5개 사이트를 동시에 활성화한다. data.go.kr ServiceKey는
하나로 모든 등록 데이터셋을 호출하는 표준이다.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# 한 키가 활성화하는 사이트들의 매핑.
_KEY_TO_SITES: dict[str, frozenset[str]] = {
    "hrfco_api_key": frozenset({"hrfco"}),
    "gims_api_key": frozenset({"gims"}),
    "data_go_kr_api_key": frozenset(
        {"kwater", "nier", "drought", "sewage", "waterworks"}
    ),
}


@dataclass(frozen=True)
class Config:
    hrfco_api_key: str | None
    gims_api_key: str | None
    data_go_kr_api_key: str | None

    @classmethod
    def from_env(cls) -> "Config":
        load_dotenv(Path.cwd() / ".env", override=False)
        return cls(
            hrfco_api_key=os.environ.get("HRFCO_API_KEY") or None,
            gims_api_key=os.environ.get("GIMS_API_KEY") or None,
            data_go_kr_api_key=os.environ.get("DATA_GO_KR_API_KEY") or None,
        )

    def available_sites(self) -> set[str]:
        """매핑 테이블 기반: 각 키가 활성화하는 사이트들을 합친다."""
        sites: set[str] = set()
        for field_name, site_set in _KEY_TO_SITES.items():
            if getattr(self, field_name) is not None:
                sites.update(site_set)
        return sites
```

- [ ] **Step 4: 테스트 통과 확인**

```powershell
python -m uv run pytest tests/test_config.py -v
```

기대: 9 PASS (5 신규 + 4 기존 .env).

- [ ] **Step 5: 다른 테스트 회귀 확인 (server routing 깨질 것)**

```powershell
python -m uv run pytest -v
```

기대: `test_server_routing.py`가 `kwater_api_key` 참조로 실패. server.py와 그 테스트는 Task 9에서 정리하므로 지금은 이 실패가 예상됨.

- [ ] **Step 6: 커밋**

```bash
git add src/water_api_mcp/config.py tests/test_config.py
git commit -m "refactor(config): DATA_GO_KR_API_KEY replaces KWATER_API_KEY (5 sites share)"
```

(server.py 깨진 상태로 commit한다. Task 9에서 함께 고친다. 사이트별 적용 단계 Task 3~8 동안은 직접 클라이언트 단위 테스트만 돌리므로 문제 없음.)

---

## Task 3: GIMS 적용

**Files:**
- Modify: `src/water_api_mcp/clients/gims.py` (재작성)
- Modify: `src/water_api_mcp/tools/gims.py` (재작성)
- Create: `src/water_api_mcp/_data/gims_index.json` (시드)
- Create: `src/water_api_mcp/tools/_dataset_tools.py` (공통 helper, 이 태스크에서 처음 생성)
- Modify: `tests/clients/test_gims_client.py` (재작성)
- Modify: `tests/tools/test_gims_tools.py` (재작성)

> **사전 확인 필요 (사용자):** GIMS에서 받은 인증키로 핵심 데이터셋 1~3개의 호출 URL·응답 구조를 확인. 사용자가 알려준 정보로 시드 인덱스를 채운다. 본 태스크 코드는 사용자가 확인한 다음 값을 가정한다:
> - BASE_URL = `https://www.gims.go.kr`
> - KEY_PARAM_NAME = `KEY`
> - 응답 최상위 구조 = `{"items": [...]}`
> 만약 사전 확인 결과가 다르면 본 태스크의 첫 단계에서 클래스 속성을 조정.

- [ ] **Step 1: 공통 도구 helper 생성**

`src/water_api_mcp/tools/_dataset_tools.py`:

```python
"""6개 Phase 2 사이트가 공유하는 search/fetch 도구 등록 helper.

각 사이트의 tools/<site>.py는 이 함수를 호출하기만 한다.
"""
from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients._dataset_based import DatasetBasedClient


def register_dataset_tools(
    mcp: FastMCP,
    client: DatasetBasedClient,
    prefix: str,
    source: str,
    site_description_ko: str,
) -> None:
    """search/fetch 도구 2개를 등록한다.

    Args:
        mcp: FastMCP 인스턴스
        client: DatasetBasedClient 서브클래스 인스턴스
        prefix: 도구 이름 prefix (예: "gims", "nier")
        source: 응답 envelope의 source 필드 값
        site_description_ko: 도구 docstring에 들어갈 사이트 한국어 설명
    """
    search_name = f"{prefix}_search_datasets"
    get_name = f"{prefix}_get_dataset"

    @mcp.tool(name=search_name)
    def _search_datasets(
        query: str,
        category: str | None = None,
        limit: int = 20,
    ) -> dict[str, Any]:
        results = client.search_datasets(
            query=query, category=category, limit=limit
        )
        return {"source": source, "data": results}

    _search_datasets.__doc__ = (
        f"{site_description_ko}의 데이터셋 메타정보를 검색한다.\n\n"
        "검색어는 공백으로 토큰화되어 모든 토큰이 제목·설명에 포함된 데이터셋만\n"
        "반환된다(대소문자 무시). 결과의 `id`를 사용해 같은 사이트의\n"
        f"`{get_name}`을 호출하면 실제 데이터를 받을 수 있다.\n\n"
        "Args:\n"
        "    query: 검색어. 빈 문자열이면 카테고리 필터만 적용.\n"
        "    category: 카테고리 필터 (사이트별로 다름).\n"
        "    limit: 반환할 최대 데이터셋 수. 기본 20.\n"
    )

    @mcp.tool(name=get_name)
    def _get_dataset(
        dataset_id: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        raw = client.get_dataset(dataset_id, params=params)
        return {"source": source, "data": raw}

    _get_dataset.__doc__ = (
        f"{site_description_ko}의 특정 데이터셋의 실제 데이터를 조회한다.\n\n"
        f"먼저 `{search_name}`로 데이터셋을 검색해 id와 필요 파라미터를\n"
        "확인한 뒤 호출한다.\n\n"
        "Args:\n"
        "    dataset_id: 검색 결과의 `id` 필드.\n"
        "    params: 데이터셋별 쿼리 파라미터 (검색 결과의\n"
        "        `required_params`/`optional_params` 참고).\n"
    )
```

- [ ] **Step 2: GIMS 클라이언트 테스트 작성**

`tests/clients/test_gims_client.py`를 다음으로 교체:

```python
import json
from pathlib import Path

import httpx
import pytest
import respx

from water_api_mcp.clients.gims import GIMSClient


SAMPLE_INDEX = [
    {
        "id": "groundwater_level",
        "title": "국가지하수 관측망 시간별 수위",
        "description": "전국 관측망의 시간별 지하수위 측정자료",
        "category": "지하수",
        "endpoint_path": "/api/groundwater/level",
        "required_params": ["station_code"],
        "optional_params": ["start", "end"],
    },
    {
        "id": "well_info",
        "title": "국가지하수 측정망 관정 제원",
        "description": "허가공·신고공·기타공 관정의 위치 구조 장비 시공이력",
        "category": "지하수",
        "endpoint_path": "/api/groundwater/wellInfo",
        "required_params": [],
        "optional_params": ["region"],
    },
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "gims_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


def test_gims_class_attributes_set() -> None:
    assert GIMSClient.BASE_URL == "https://www.gims.go.kr"
    assert GIMSClient.KEY_PARAM_NAME == "KEY"


@respx.mock
def test_gims_get_dataset_uses_KEY_param(index_path: Path) -> None:
    route = respx.get("https://www.gims.go.kr/api/groundwater/level").mock(
        return_value=httpx.Response(200, json={"items": []})
    )

    client = GIMSClient(auth_key="my-gims-key", index_path=index_path)
    client.get_dataset("groundwater_level", params={"station_code": "GW001"})

    query = route.calls[0].request.url.query.decode()
    assert "KEY=my-gims-key" in query
    assert "station_code=GW001" in query


def test_gims_search_by_query(index_path: Path) -> None:
    client = GIMSClient(auth_key="k", index_path=index_path)
    results = client.search_datasets(query="관정")
    assert [r["id"] for r in results] == ["well_info"]
```

- [ ] **Step 3: 테스트 실패 확인**

```powershell
python -m uv run pytest tests/clients/test_gims_client.py -v
```

기대: 새 테스트들이 ImportError 또는 AttributeError로 실패 (이전 GIMSClient API와 다름).

- [ ] **Step 4: GIMS 클라이언트 재작성**

`src/water_api_mcp/clients/gims.py`를 다음으로 교체:

```python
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
```

- [ ] **Step 5: 시드 인덱스 생성**

`src/water_api_mcp/_data/gims_index.json`:

```json
[
  {
    "id": "PLACEHOLDER",
    "title": "GIMS 시드 데이터셋",
    "description": "GIMS 활용신청 결과를 보고 사용자가 채워야 하는 placeholder. 실제 데이터셋의 id, title, description, endpoint_path, params를 입력하세요.",
    "category": "지하수",
    "endpoint_path": "/api/PLACEHOLDER",
    "required_params": [],
    "optional_params": [],
    "notes": "실제 GIMS endpoint는 활용신청 승인 후 마이페이지 또는 활용가이드에서 확인. 사용자가 알려준 정보로 이 항목을 교체."
  }
]
```

- [ ] **Step 6: 테스트 통과 확인**

```powershell
python -m uv run pytest tests/clients/test_gims_client.py -v
```

기대: 3 PASS.

- [ ] **Step 7: GIMS 도구 테스트 작성**

`tests/tools/test_gims_tools.py`를 다음으로 교체:

```python
import json
from pathlib import Path

import httpx
import pytest
import respx
from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.gims import GIMSClient
from water_api_mcp.tools.gims import register_tools


SAMPLE_INDEX = [
    {
        "id": "groundwater_level",
        "title": "국가지하수 관측망 시간별 수위",
        "description": "전국 관측망의 시간별 지하수위",
        "category": "지하수",
        "endpoint_path": "/api/groundwater/level",
        "required_params": ["station_code"],
        "optional_params": [],
    }
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "gims_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def client(index_path: Path) -> GIMSClient:
    return GIMSClient(auth_key="k", index_path=index_path)


def _get_tool_fn(mcp: FastMCP, name: str):
    # direct .fn() bypasses FastMCP dispatch to unit-test the shaping logic.
    return mcp._tool_manager.get_tool(name).fn  # type: ignore[attr-defined]


async def test_register_tools_adds_two_tools(
    mcp: FastMCP, client: GIMSClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    names = {t.name for t in tools}
    assert names == {"gims_search_datasets", "gims_get_dataset"}


def test_search_wraps_results_with_source(
    mcp: FastMCP, client: GIMSClient
) -> None:
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "gims_search_datasets")

    result = fn(query="수위")

    assert result["source"] == "gims"
    assert result["data"][0]["id"] == "groundwater_level"


@respx.mock
def test_get_dataset_wraps_raw_with_source(
    mcp: FastMCP, client: GIMSClient
) -> None:
    respx.get("https://www.gims.go.kr/api/groundwater/level").mock(
        return_value=httpx.Response(200, json={"items": [{"k": "v"}]})
    )
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "gims_get_dataset")

    result = fn(dataset_id="groundwater_level", params={"station_code": "GW001"})

    assert result == {"source": "gims", "data": {"items": [{"k": "v"}]}}
```

- [ ] **Step 8: GIMS 도구 재작성**

`src/water_api_mcp/tools/gims.py`를 다음으로 교체:

```python
"""GIMS MCP 도구 등록. 공통 helper를 호출하기만 한다."""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.gims import GIMSClient
from water_api_mcp.tools._dataset_tools import register_dataset_tools


def register_tools(mcp: FastMCP, client: GIMSClient) -> None:
    register_dataset_tools(
        mcp,
        client,
        prefix="gims",
        source="gims",
        site_description_ko="국가지하수정보센터(GIMS)",
    )
```

- [ ] **Step 9: 테스트 통과 확인**

```powershell
python -m uv run pytest tests/tools/test_gims_tools.py -v
```

기대: 3 PASS.

- [ ] **Step 10: 커밋**

```bash
git add src/water_api_mcp/clients/gims.py src/water_api_mcp/tools/gims.py src/water_api_mcp/tools/_dataset_tools.py src/water_api_mcp/_data/gims_index.json tests/clients/test_gims_client.py tests/tools/test_gims_tools.py
git commit -m "refactor(gims): rewrite on DatasetBasedClient (Phase 2 pattern)"
```

- [ ] **Step 11: 사용자 실호출 검증 (BLOCKING)**

사용자가 `gims_index.json`의 PLACEHOLDER를 실제 데이터셋 정보로 교체한 뒤:

```powershell
$env:GIMS_API_KEY = "실제 키"
python -m uv run python -c "from water_api_mcp.config import Config; from water_api_mcp.clients.gims import GIMSClient; import json; c = GIMSClient(auth_key=Config.from_env().gims_api_key); results = c.search_datasets(''); print(json.dumps(results, ensure_ascii=False, indent=2)); print(json.dumps(c.get_dataset(results[0]['id']), ensure_ascii=False, indent=2)[:1500])"
```

결과를 사용자가 확인. 실패 시 인덱스 교체 또는 클래스 속성(`BASE_URL`/`KEY_PARAM_NAME`/`ITEMS_KEY`) 조정 후 재시도.

---

## Task 4: K-water 적용

**Files:**
- Modify: `src/water_api_mcp/clients/kwater.py` (재작성)
- Modify: `src/water_api_mcp/tools/kwater.py` (재작성)
- Modify: `src/water_api_mcp/_data/kwater_index.json` (인덱스 형식 통일)
- Modify: `tests/clients/test_kwater_client.py` (재작성)
- Modify: `tests/tools/test_kwater_tools.py` (재작성)

> **사전 확인 필요 (사용자):** K-water 데이터셋 1개를 활용신청하고 호출 가이드에서 (a) endpoint_path 형식, (b) 응답 최상위 키, (c) 인증이 `serviceKey` 파라미터인지 확인. Phase 1 작업 중 사용자가 본 사례에서는 BASE_URL = `https://opendata.kwater.or.kr`, endpoint = `/openapi-data/service/...`, KEY_PARAM_NAME = `serviceKey`가 확인됨.

- [ ] **Step 1: K-water 클라이언트 테스트 작성**

`tests/clients/test_kwater_client.py`를 다음으로 교체:

```python
import json
from pathlib import Path

import httpx
import pytest
import respx

from water_api_mcp.clients.kwater import KwaterClient


SAMPLE_INDEX = [
    {
        "id": "multipurpose_dam_power",
        "title": "다목적댐 발전량 및 수문운영 데이터",
        "description": "다목적댐 발전량과 수문운영 시간자료",
        "category": "수자원",
        "endpoint_path": "/openapi-data/service/pubd/dam/list",
        "required_params": [],
        "optional_params": ["damcd"],
    }
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "kwater_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


def test_kwater_class_attributes_set() -> None:
    assert KwaterClient.BASE_URL == "https://opendata.kwater.or.kr"
    assert KwaterClient.KEY_PARAM_NAME == "serviceKey"


@respx.mock
def test_kwater_get_dataset_uses_serviceKey_param(index_path: Path) -> None:
    route = respx.get(
        "https://opendata.kwater.or.kr/openapi-data/service/pubd/dam/list"
    ).mock(return_value=httpx.Response(200, json={"items": []}))

    client = KwaterClient(auth_key="my-data-go-kr-key", index_path=index_path)
    client.get_dataset("multipurpose_dam_power")

    query = route.calls[0].request.url.query.decode()
    assert "serviceKey=my-data-go-kr-key" in query


def test_kwater_search_by_query(index_path: Path) -> None:
    client = KwaterClient(auth_key="k", index_path=index_path)
    results = client.search_datasets(query="다목적댐 발전")
    assert results[0]["id"] == "multipurpose_dam_power"
```

- [ ] **Step 2: 테스트 실패 확인**

```powershell
python -m uv run pytest tests/clients/test_kwater_client.py -v
```

기대: 실패 (이전 KwaterClient API와 다름).

- [ ] **Step 3: K-water 클라이언트 재작성**

`src/water_api_mcp/clients/kwater.py`를 다음으로 교체:

```python
"""K-water 공공데이터 개방포털 클라이언트.

호출 도메인은 `opendata.kwater.or.kr` 자체이지만 인증은 data.go.kr에서 발급
받은 ServiceKey를 사용한다. data.go.kr 경유 5개 사이트(K-water·NIER·가뭄·
하수도·상수도)는 모두 같은 키를 공유한다.
"""
from __future__ import annotations

from importlib.resources import files
from pathlib import Path

from water_api_mcp.clients._dataset_based import DatasetBasedClient


class KwaterClient(DatasetBasedClient):
    BASE_URL = "https://opendata.kwater.or.kr"
    KEY_PARAM_NAME = "serviceKey"
    ITEMS_KEY = "items"

    @classmethod
    def _default_index_path(cls) -> Path:
        return Path(
            str(files("water_api_mcp") / "_data" / "kwater_index.json")
        )
```

- [ ] **Step 4: K-water 인덱스 형식 통일**

`src/water_api_mcp/_data/kwater_index.json`을 새 인덱스 형식(`endpoint_path`, `required_params` 등 포함)으로 교체:

```json
[
  {
    "id": "PLACEHOLDER",
    "title": "K-water 시드 데이터셋",
    "description": "사용자가 K-water 데이터셋 활용신청 후 받은 endpoint·파라미터로 교체. opendata.kwater.or.kr/openapi-data/service/... 형태의 path를 endpoint_path에 적는다.",
    "category": "수자원",
    "endpoint_path": "/openapi-data/service/PLACEHOLDER",
    "required_params": [],
    "optional_params": [],
    "notes": "데이터셋별 활용신청 필요. 자세한 호출 가이드는 opendata.kwater.or.kr의 각 데이터셋 페이지 참고."
  }
]
```

- [ ] **Step 5: 테스트 통과 확인**

```powershell
python -m uv run pytest tests/clients/test_kwater_client.py -v
```

기대: 3 PASS.

- [ ] **Step 6: K-water 도구 테스트 작성**

`tests/tools/test_kwater_tools.py`를 다음으로 교체:

```python
import json
from pathlib import Path

import httpx
import pytest
import respx
from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.kwater import KwaterClient
from water_api_mcp.tools.kwater import register_tools


SAMPLE_INDEX = [
    {
        "id": "dam_power",
        "title": "다목적댐 발전량",
        "description": "다목적댐 시간별 발전량",
        "category": "수자원",
        "endpoint_path": "/openapi-data/service/pubd/dam/list",
        "required_params": [],
        "optional_params": [],
    }
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "kwater_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def client(index_path: Path) -> KwaterClient:
    return KwaterClient(auth_key="k", index_path=index_path)


def _get_tool_fn(mcp: FastMCP, name: str):
    return mcp._tool_manager.get_tool(name).fn  # type: ignore[attr-defined]


async def test_register_adds_two_kwater_tools(
    mcp: FastMCP, client: KwaterClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    names = {t.name for t in tools}
    assert names == {"kwater_search_datasets", "kwater_get_dataset"}


def test_search_returns_kwater_source(
    mcp: FastMCP, client: KwaterClient
) -> None:
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "kwater_search_datasets")

    result = fn(query="발전")

    assert result["source"] == "kwater"
    assert result["data"][0]["id"] == "dam_power"


@respx.mock
def test_get_dataset_returns_kwater_source(
    mcp: FastMCP, client: KwaterClient
) -> None:
    respx.get(
        "https://opendata.kwater.or.kr/openapi-data/service/pubd/dam/list"
    ).mock(return_value=httpx.Response(200, json={"items": [{"k": "v"}]}))
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "kwater_get_dataset")

    result = fn(dataset_id="dam_power")

    assert result == {"source": "kwater", "data": {"items": [{"k": "v"}]}}
```

- [ ] **Step 7: K-water 도구 재작성**

`src/water_api_mcp/tools/kwater.py`를 다음으로 교체:

```python
"""K-water MCP 도구 등록."""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.kwater import KwaterClient
from water_api_mcp.tools._dataset_tools import register_dataset_tools


def register_tools(mcp: FastMCP, client: KwaterClient) -> None:
    register_dataset_tools(
        mcp,
        client,
        prefix="kwater",
        source="kwater",
        site_description_ko="K-water 공공데이터 개방포털",
    )
```

- [ ] **Step 8: 테스트 통과 확인**

```powershell
python -m uv run pytest tests/tools/test_kwater_tools.py -v
```

기대: 3 PASS.

- [ ] **Step 9: 커밋**

```bash
git add src/water_api_mcp/clients/kwater.py src/water_api_mcp/tools/kwater.py src/water_api_mcp/_data/kwater_index.json tests/clients/test_kwater_client.py tests/tools/test_kwater_tools.py
git commit -m "refactor(kwater): rewrite on DatasetBasedClient (Phase 2 pattern)"
```

- [ ] **Step 10: 사용자 실호출 검증 (BLOCKING)**

사용자가 K-water 데이터셋 1개를 활용신청·인덱스 채움 후:

```powershell
$env:DATA_GO_KR_API_KEY = "실제 ServiceKey"
python -m uv run python -c "from water_api_mcp.config import Config; from water_api_mcp.clients.kwater import KwaterClient; import json; c = KwaterClient(auth_key=Config.from_env().data_go_kr_api_key); results = c.search_datasets(''); print(json.dumps(results, ensure_ascii=False, indent=2)); print(json.dumps(c.get_dataset(results[0]['id']), ensure_ascii=False, indent=2)[:1500])"
```

실호출 성공 시 다음 단계로.

---

## Task 5: 물환경정보시스템(NIER) 적용

**Files:**
- Create: `src/water_api_mcp/clients/nier.py`
- Create: `src/water_api_mcp/tools/nier.py`
- Create: `src/water_api_mcp/_data/nier_index.json`
- Create: `tests/clients/test_nier_client.py`
- Create: `tests/tools/test_nier_tools.py`

> **사전 확인 필요 (사용자):** 물환경정보시스템 데이터셋 1개를 data.go.kr에서 활용신청. 호출 URL의 도메인 부분(`apis.data.go.kr` 또는 `water.nier.go.kr` 또는 다른 도메인)을 확인해 BASE_URL을 결정. 다음은 `apis.data.go.kr` 패턴 가정 — 실제 도메인이 다르면 본 태스크의 클래스 속성과 테스트의 mock URL을 조정.

- [ ] **Step 1: NIER 클라이언트 테스트 작성**

`tests/clients/test_nier_client.py`:

```python
import json
from pathlib import Path

import httpx
import pytest
import respx

from water_api_mcp.clients.nier import NierClient


SAMPLE_INDEX = [
    {
        "id": "water_quality_network",
        "title": "수질측정망 운영결과",
        "description": "전국 하천·호소 수질측정망의 월별 BOD COD T-N T-P 측정자료",
        "category": "수질",
        "endpoint_path": "/B500001/waterQualityNet/list",
        "required_params": [],
        "optional_params": ["region", "year"],
    }
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "nier_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


def test_nier_class_attributes() -> None:
    assert NierClient.BASE_URL == "http://apis.data.go.kr"
    assert NierClient.KEY_PARAM_NAME == "serviceKey"


@respx.mock
def test_nier_get_dataset(index_path: Path) -> None:
    respx.get("http://apis.data.go.kr/B500001/waterQualityNet/list").mock(
        return_value=httpx.Response(200, json={"items": [{"k": "v"}]})
    )

    client = NierClient(auth_key="k", index_path=index_path)
    result = client.get_dataset("water_quality_network", params={"region": "대전"})

    assert result == {"items": [{"k": "v"}]}
```

- [ ] **Step 2: 테스트 실패 확인**

```powershell
python -m uv run pytest tests/clients/test_nier_client.py -v
```

기대: ModuleNotFoundError.

- [ ] **Step 3: NIER 클라이언트 구현**

`src/water_api_mcp/clients/nier.py`:

```python
"""물환경정보시스템(NIER) 클라이언트.

data.go.kr ServiceKey를 사용해 국립환경과학원이 등록한 수질측정망·자동측정망·
조류경보제 등 데이터셋을 호출한다. 호출 도메인은 apis.data.go.kr 표준 게이트
웨이를 가정한다. (실제 도메인이 다르면 BASE_URL을 조정.)
"""
from __future__ import annotations

from importlib.resources import files
from pathlib import Path

from water_api_mcp.clients._dataset_based import DatasetBasedClient


class NierClient(DatasetBasedClient):
    BASE_URL = "http://apis.data.go.kr"
    KEY_PARAM_NAME = "serviceKey"
    ITEMS_KEY = "items"

    @classmethod
    def _default_index_path(cls) -> Path:
        return Path(
            str(files("water_api_mcp") / "_data" / "nier_index.json")
        )
```

- [ ] **Step 4: 시드 인덱스**

`src/water_api_mcp/_data/nier_index.json`:

```json
[
  {
    "id": "PLACEHOLDER",
    "title": "NIER 시드 데이터셋",
    "description": "사용자가 물환경정보(NIER) 활용신청 후 받은 endpoint·파라미터로 교체.",
    "category": "수질",
    "endpoint_path": "/B500001/PLACEHOLDER/list",
    "required_params": [],
    "optional_params": [],
    "notes": "data.go.kr에서 '국립환경과학원' 또는 '물환경' 키워드로 검색."
  }
]
```

- [ ] **Step 5: 클라이언트 테스트 통과 확인**

```powershell
python -m uv run pytest tests/clients/test_nier_client.py -v
```

기대: 2 PASS.

- [ ] **Step 6: NIER 도구 테스트 작성**

`tests/tools/test_nier_tools.py`:

```python
import json
from pathlib import Path

import httpx
import pytest
import respx
from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.nier import NierClient
from water_api_mcp.tools.nier import register_tools


SAMPLE_INDEX = [
    {
        "id": "wq_network",
        "title": "수질측정망",
        "description": "월별 수질 측정 자료",
        "category": "수질",
        "endpoint_path": "/B500001/wq/list",
        "required_params": [],
        "optional_params": [],
    }
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "nier_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def client(index_path: Path) -> NierClient:
    return NierClient(auth_key="k", index_path=index_path)


def _get_tool_fn(mcp: FastMCP, name: str):
    return mcp._tool_manager.get_tool(name).fn  # type: ignore[attr-defined]


async def test_register_adds_two_nier_tools(
    mcp: FastMCP, client: NierClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    names = {t.name for t in tools}
    assert names == {"nier_search_datasets", "nier_get_dataset"}


def test_nier_search_returns_nier_source(
    mcp: FastMCP, client: NierClient
) -> None:
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "nier_search_datasets")
    result = fn(query="수질")
    assert result["source"] == "nier"
    assert result["data"][0]["id"] == "wq_network"
```

- [ ] **Step 7: NIER 도구 구현**

`src/water_api_mcp/tools/nier.py`:

```python
"""NIER (물환경정보시스템) MCP 도구 등록."""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.nier import NierClient
from water_api_mcp.tools._dataset_tools import register_dataset_tools


def register_tools(mcp: FastMCP, client: NierClient) -> None:
    register_dataset_tools(
        mcp,
        client,
        prefix="nier",
        source="nier",
        site_description_ko="물환경정보시스템(국립환경과학원)",
    )
```

- [ ] **Step 8: 도구 테스트 통과 확인**

```powershell
python -m uv run pytest tests/tools/test_nier_tools.py -v
```

기대: 2 PASS.

- [ ] **Step 9: 커밋**

```bash
git add src/water_api_mcp/clients/nier.py src/water_api_mcp/tools/nier.py src/water_api_mcp/_data/nier_index.json tests/clients/test_nier_client.py tests/tools/test_nier_tools.py
git commit -m "feat(nier): water environment site via DatasetBasedClient"
```

- [ ] **Step 10: 사용자 실호출 검증 (BLOCKING)**

사용자가 NIER 데이터셋 1개를 인덱스에 채우고 실호출. K-water Step 10과 같은 한 줄 명령(`KwaterClient` → `NierClient`로 교체).

---

## Task 6: 국가가뭄정보포털(drought) 적용

**Files:**
- Create: `src/water_api_mcp/clients/drought.py`
- Create: `src/water_api_mcp/tools/drought.py`
- Create: `src/water_api_mcp/_data/drought_index.json`
- Create: `tests/clients/test_drought_client.py`
- Create: `tests/tools/test_drought_tools.py`

> **사전 확인 필요 (사용자):** data.go.kr에서 "가뭄" 키워드로 검색해 핵심 데이터셋 1개를 활용신청. SPI 지수·저수율 등 시계열 가뭄지표가 핵심.

- [ ] **Step 1: 클라이언트 테스트**

`tests/clients/test_drought_client.py`:

```python
import json
from pathlib import Path

import httpx
import pytest
import respx

from water_api_mcp.clients.drought import DroughtClient


SAMPLE_INDEX = [
    {
        "id": "spi_index",
        "title": "SPI 가뭄지수",
        "description": "표준강수지수(SPI) 기반 가뭄 분석 정보",
        "category": "가뭄지수",
        "endpoint_path": "/openapi/drought/spi/list",
        "required_params": [],
        "optional_params": ["region", "year"],
    }
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "drought_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


def test_drought_class_attributes() -> None:
    assert DroughtClient.BASE_URL == "http://apis.data.go.kr"
    assert DroughtClient.KEY_PARAM_NAME == "serviceKey"


@respx.mock
def test_drought_get_dataset(index_path: Path) -> None:
    respx.get("http://apis.data.go.kr/openapi/drought/spi/list").mock(
        return_value=httpx.Response(200, json={"items": []})
    )

    client = DroughtClient(auth_key="k", index_path=index_path)
    client.get_dataset("spi_index")
```

- [ ] **Step 2: 테스트 실패 확인**

```powershell
python -m uv run pytest tests/clients/test_drought_client.py -v
```

기대: ModuleNotFoundError.

- [ ] **Step 3: 클라이언트 구현**

`src/water_api_mcp/clients/drought.py`:

```python
"""국가가뭄정보포털 클라이언트.

data.go.kr ServiceKey를 사용해 K-water/행정안전부/농어촌공사가 등록한 가뭄
관련 데이터셋(SPI 지수·저수율·가뭄 예경보 등)을 호출한다.
"""
from __future__ import annotations

from importlib.resources import files
from pathlib import Path

from water_api_mcp.clients._dataset_based import DatasetBasedClient


class DroughtClient(DatasetBasedClient):
    BASE_URL = "http://apis.data.go.kr"
    KEY_PARAM_NAME = "serviceKey"
    ITEMS_KEY = "items"

    @classmethod
    def _default_index_path(cls) -> Path:
        return Path(
            str(files("water_api_mcp") / "_data" / "drought_index.json")
        )
```

- [ ] **Step 4: 시드 인덱스**

`src/water_api_mcp/_data/drought_index.json`:

```json
[
  {
    "id": "PLACEHOLDER",
    "title": "가뭄 시드 데이터셋",
    "description": "사용자가 data.go.kr에서 '가뭄' 키워드로 찾은 데이터셋 정보로 교체.",
    "category": "가뭄지수",
    "endpoint_path": "/openapi/drought/PLACEHOLDER",
    "required_params": [],
    "optional_params": [],
    "notes": "data.go.kr에서 'SPI', '가뭄', '저수율' 키워드로 검색."
  }
]
```

- [ ] **Step 5: 클라이언트 테스트 통과**

```powershell
python -m uv run pytest tests/clients/test_drought_client.py -v
```

기대: 2 PASS.

- [ ] **Step 6: 도구 테스트**

`tests/tools/test_drought_tools.py`:

```python
import json
from pathlib import Path

import pytest
from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.drought import DroughtClient
from water_api_mcp.tools.drought import register_tools


SAMPLE_INDEX = [
    {
        "id": "spi",
        "title": "SPI 가뭄지수",
        "description": "표준강수지수",
        "category": "가뭄지수",
        "endpoint_path": "/openapi/drought/spi",
        "required_params": [],
        "optional_params": [],
    }
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "drought_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def client(index_path: Path) -> DroughtClient:
    return DroughtClient(auth_key="k", index_path=index_path)


async def test_register_adds_two_drought_tools(
    mcp: FastMCP, client: DroughtClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    names = {t.name for t in tools}
    assert names == {"drought_search_datasets", "drought_get_dataset"}


def test_search_returns_drought_source(
    mcp: FastMCP, client: DroughtClient
) -> None:
    register_tools(mcp, client)
    fn = mcp._tool_manager.get_tool("drought_search_datasets").fn  # type: ignore[attr-defined]
    result = fn(query="SPI")
    assert result["source"] == "drought"
    assert result["data"][0]["id"] == "spi"
```

- [ ] **Step 7: 도구 구현**

`src/water_api_mcp/tools/drought.py`:

```python
"""국가가뭄정보포털 MCP 도구 등록."""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.drought import DroughtClient
from water_api_mcp.tools._dataset_tools import register_dataset_tools


def register_tools(mcp: FastMCP, client: DroughtClient) -> None:
    register_dataset_tools(
        mcp,
        client,
        prefix="drought",
        source="drought",
        site_description_ko="국가가뭄정보포털",
    )
```

- [ ] **Step 8: 도구 테스트 통과**

```powershell
python -m uv run pytest tests/tools/test_drought_tools.py -v
```

기대: 2 PASS.

- [ ] **Step 9: 커밋**

```bash
git add src/water_api_mcp/clients/drought.py src/water_api_mcp/tools/drought.py src/water_api_mcp/_data/drought_index.json tests/clients/test_drought_client.py tests/tools/test_drought_tools.py
git commit -m "feat(drought): national drought portal via DatasetBasedClient"
```

- [ ] **Step 10: 사용자 실호출 검증 (BLOCKING)**

사용자가 가뭄 데이터셋 1개를 인덱스에 채우고 실호출 검증.

---

## Task 7: 하수도정보시스템(sewage) 적용

**Files:**
- Create: `src/water_api_mcp/clients/sewage.py`
- Create: `src/water_api_mcp/tools/sewage.py`
- Create: `src/water_api_mcp/_data/sewage_index.json`
- Create: `tests/clients/test_sewage_client.py`
- Create: `tests/tools/test_sewage_tools.py`

> **사전 확인 필요 (사용자):** data.go.kr에서 "하수도" 키워드로 핵심 데이터셋 1개 활용신청. 한국환경공단 운영. 하수도 보급률·공공하수처리시설 통계 등.

- [ ] **Step 1: 클라이언트 테스트**

`tests/clients/test_sewage_client.py`:

```python
import json
from pathlib import Path

import httpx
import pytest
import respx

from water_api_mcp.clients.sewage import SewageClient


SAMPLE_INDEX = [
    {
        "id": "sewage_coverage",
        "title": "하수도 보급률",
        "description": "전국 시군구 하수도 보급률 통계",
        "category": "하수도",
        "endpoint_path": "/openapi/sewage/coverage",
        "required_params": [],
        "optional_params": ["year"],
    }
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "sewage_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


def test_sewage_class_attributes() -> None:
    assert SewageClient.BASE_URL == "http://apis.data.go.kr"
    assert SewageClient.KEY_PARAM_NAME == "serviceKey"


@respx.mock
def test_sewage_get_dataset(index_path: Path) -> None:
    respx.get("http://apis.data.go.kr/openapi/sewage/coverage").mock(
        return_value=httpx.Response(200, json={"items": []})
    )

    client = SewageClient(auth_key="k", index_path=index_path)
    client.get_dataset("sewage_coverage")
```

- [ ] **Step 2~10: Task 6과 동일한 패턴**

위 Task 6의 Steps 2~10을 그대로 따라하되 `drought` → `sewage`로 치환. 구현 코드:

`src/water_api_mcp/clients/sewage.py`:

```python
"""하수도정보시스템 클라이언트.

한국환경공단이 data.go.kr에 등록한 하수도 보급률·공공하수처리시설·하수도
요금 등 통계 데이터를 호출한다.
"""
from __future__ import annotations

from importlib.resources import files
from pathlib import Path

from water_api_mcp.clients._dataset_based import DatasetBasedClient


class SewageClient(DatasetBasedClient):
    BASE_URL = "http://apis.data.go.kr"
    KEY_PARAM_NAME = "serviceKey"
    ITEMS_KEY = "items"

    @classmethod
    def _default_index_path(cls) -> Path:
        return Path(
            str(files("water_api_mcp") / "_data" / "sewage_index.json")
        )
```

`src/water_api_mcp/_data/sewage_index.json`:

```json
[
  {
    "id": "PLACEHOLDER",
    "title": "하수도 시드 데이터셋",
    "description": "사용자가 data.go.kr 하수도 활용신청 결과로 교체.",
    "category": "하수도",
    "endpoint_path": "/openapi/sewage/PLACEHOLDER",
    "required_params": [],
    "optional_params": [],
    "notes": "data.go.kr에서 '한국환경공단' 또는 '하수도' 키워드로 검색."
  }
]
```

`src/water_api_mcp/tools/sewage.py`:

```python
"""하수도정보시스템 MCP 도구 등록."""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.sewage import SewageClient
from water_api_mcp.tools._dataset_tools import register_dataset_tools


def register_tools(mcp: FastMCP, client: SewageClient) -> None:
    register_dataset_tools(
        mcp,
        client,
        prefix="sewage",
        source="sewage",
        site_description_ko="하수도정보시스템",
    )
```

`tests/tools/test_sewage_tools.py`: Task 6의 `test_drought_tools.py`와 동일 구조, `Drought→Sewage`, `drought→sewage`, `spi→sewage_coverage` 치환.

커밋:
```bash
git add src/water_api_mcp/clients/sewage.py src/water_api_mcp/tools/sewage.py src/water_api_mcp/_data/sewage_index.json tests/clients/test_sewage_client.py tests/tools/test_sewage_tools.py
git commit -m "feat(sewage): sewage info system via DatasetBasedClient"
```

- [ ] **Step 11: 사용자 실호출 검증 (BLOCKING)**

---

## Task 8: 국가상수도정보시스템(waterworks) 적용

**Files:**
- Create: `src/water_api_mcp/clients/waterworks.py`
- Create: `src/water_api_mcp/tools/waterworks.py`
- Create: `src/water_api_mcp/_data/waterworks_index.json`
- Create: `tests/clients/test_waterworks_client.py`
- Create: `tests/tools/test_waterworks_tools.py`

> **사전 확인 필요 (사용자):** data.go.kr에서 K-water 운영 상수도법정수질정보 서비스(`15090339`) 등 핵심 데이터셋 1개 활용신청.

- [ ] **Step 1: 클라이언트 테스트**

`tests/clients/test_waterworks_client.py`:

```python
import json
from pathlib import Path

import httpx
import pytest
import respx

from water_api_mcp.clients.waterworks import WaterworksClient


SAMPLE_INDEX = [
    {
        "id": "tapwater_quality",
        "title": "상수도법정수질정보",
        "description": "K-water 운영 광역상수도 법정 수질검사 결과",
        "category": "상수도",
        "endpoint_path": "/openapi/waterworks/quality",
        "required_params": [],
        "optional_params": ["year"],
    }
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "waterworks_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


def test_waterworks_class_attributes() -> None:
    assert WaterworksClient.BASE_URL == "http://apis.data.go.kr"
    assert WaterworksClient.KEY_PARAM_NAME == "serviceKey"


@respx.mock
def test_waterworks_get_dataset(index_path: Path) -> None:
    respx.get("http://apis.data.go.kr/openapi/waterworks/quality").mock(
        return_value=httpx.Response(200, json={"items": []})
    )

    client = WaterworksClient(auth_key="k", index_path=index_path)
    client.get_dataset("tapwater_quality")
```

- [ ] **Step 2~10: Task 7과 동일 패턴**

`src/water_api_mcp/clients/waterworks.py`:

```python
"""국가상수도정보시스템 클라이언트.

data.go.kr ServiceKey로 K-water가 등록한 상수도법정수질정보 등 상수도 관련
데이터셋을 호출한다.
"""
from __future__ import annotations

from importlib.resources import files
from pathlib import Path

from water_api_mcp.clients._dataset_based import DatasetBasedClient


class WaterworksClient(DatasetBasedClient):
    BASE_URL = "http://apis.data.go.kr"
    KEY_PARAM_NAME = "serviceKey"
    ITEMS_KEY = "items"

    @classmethod
    def _default_index_path(cls) -> Path:
        return Path(
            str(files("water_api_mcp") / "_data" / "waterworks_index.json")
        )
```

`src/water_api_mcp/_data/waterworks_index.json`:

```json
[
  {
    "id": "PLACEHOLDER",
    "title": "상수도 시드 데이터셋",
    "description": "사용자가 data.go.kr 상수도 활용신청 결과로 교체.",
    "category": "상수도",
    "endpoint_path": "/openapi/waterworks/PLACEHOLDER",
    "required_params": [],
    "optional_params": [],
    "notes": "data.go.kr에서 '상수도' 또는 '한국수자원공사' 키워드로 검색. 대표 데이터셋: 15090339(상수도법정수질정보)."
  }
]
```

`src/water_api_mcp/tools/waterworks.py`:

```python
"""국가상수도정보시스템 MCP 도구 등록."""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.waterworks import WaterworksClient
from water_api_mcp.tools._dataset_tools import register_dataset_tools


def register_tools(mcp: FastMCP, client: WaterworksClient) -> None:
    register_dataset_tools(
        mcp,
        client,
        prefix="waterworks",
        source="waterworks",
        site_description_ko="국가상수도정보시스템",
    )
```

`tests/tools/test_waterworks_tools.py`: Task 7의 `test_sewage_tools.py`와 동일 구조, `Sewage→Waterworks`, `sewage→waterworks`, `sewage_coverage→tapwater_quality` 치환.

커밋:
```bash
git add src/water_api_mcp/clients/waterworks.py src/water_api_mcp/tools/waterworks.py src/water_api_mcp/_data/waterworks_index.json tests/clients/test_waterworks_client.py tests/tools/test_waterworks_tools.py
git commit -m "feat(waterworks): national tapwater info system via DatasetBasedClient"
```

- [ ] **Step 11: 사용자 실호출 검증 (BLOCKING)**

---

## Task 9: 서버 라우팅 확장 — `--site` 8개 지원

**Files:**
- Modify: `src/water_api_mcp/server.py`
- Modify: `tests/test_server_routing.py`

- [ ] **Step 1: 테스트 작성 (실패해야 함)**

`tests/test_server_routing.py`를 다음으로 교체:

```python
import pytest

from water_api_mcp.config import Config
from water_api_mcp.server import build_mcp
from tests.conftest import tool_names


def test_all_keys_present_registers_eighteen_tools() -> None:
    config = Config(
        hrfco_api_key="h",
        gims_api_key="g",
        data_go_kr_api_key="d",
    )
    mcp = build_mcp(config, site="all")
    names = tool_names(mcp)
    assert len(names) == 18

    # HRFCO 6 (Phase 1 + fldfct)
    assert {n for n in names if n.startswith("hrfco_")} == {
        "hrfco_list_stations",
        "hrfco_get_waterlevel",
        "hrfco_get_rainfall",
        "hrfco_get_dam",
        "hrfco_get_weir",
        "hrfco_get_floodforecast",
    }
    # Phase 2 6 사이트 × 2 = 12
    for prefix in ("gims", "kwater", "nier", "drought", "sewage", "waterworks"):
        assert {n for n in names if n.startswith(prefix + "_")} == {
            f"{prefix}_search_datasets",
            f"{prefix}_get_dataset",
        }


def test_no_site_arg_is_same_as_all() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", data_go_kr_api_key="d")
    mcp = build_mcp(config)
    assert len(tool_names(mcp)) == 18


def test_site_gims_only_two_tools() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", data_go_kr_api_key="d")
    mcp = build_mcp(config, site="gims")
    names = tool_names(mcp)
    assert names == {"gims_search_datasets", "gims_get_dataset"}


def test_site_nier_only_two_tools() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", data_go_kr_api_key="d")
    mcp = build_mcp(config, site="nier")
    names = tool_names(mcp)
    assert names == {"nier_search_datasets", "nier_get_dataset"}


def test_site_hrfco_only_registers_six() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", data_go_kr_api_key="d")
    mcp = build_mcp(config, site="hrfco")
    names = tool_names(mcp)
    assert len(names) == 6
    assert all(n.startswith("hrfco_") for n in names)


def test_missing_data_go_kr_key_skips_five_sites(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """DATA_GO_KR_API_KEY 누락 시 K-water/NIER/가뭄/하수도/상수도 모두 비활성."""
    config = Config(hrfco_api_key="h", gims_api_key="g", data_go_kr_api_key=None)
    mcp = build_mcp(config, site="all")
    names = tool_names(mcp)
    for prefix in ("kwater", "nier", "drought", "sewage", "waterworks"):
        assert not any(n.startswith(prefix + "_") for n in names)
    # HRFCO 6 + GIMS 2 = 8 남음
    assert len(names) == 8
    stderr = capsys.readouterr().err
    assert "DATA_GO_KR_API_KEY" in stderr


def test_missing_gims_key_skips_gims(
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = Config(hrfco_api_key="h", gims_api_key=None, data_go_kr_api_key="d")
    mcp = build_mcp(config, site="all")
    names = tool_names(mcp)
    assert not any(n.startswith("gims_") for n in names)
    stderr = capsys.readouterr().err
    assert "GIMS_API_KEY" in stderr


def test_missing_all_keys_yields_empty_mcp(
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = Config(hrfco_api_key=None, gims_api_key=None, data_go_kr_api_key=None)
    mcp = build_mcp(config, site="all")
    assert tool_names(mcp) == set()
    stderr = capsys.readouterr().err
    assert "HRFCO_API_KEY" in stderr
    assert "GIMS_API_KEY" in stderr
    assert "DATA_GO_KR_API_KEY" in stderr


def test_unknown_site_raises() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", data_go_kr_api_key="d")
    with pytest.raises(ValueError, match="unknown site"):
        build_mcp(config, site="bogus")
```

- [ ] **Step 2: 테스트 실행 (실패 확인)**

```powershell
python -m uv run pytest tests/test_server_routing.py -v
```

기대: 실패 (server.py 미수정 상태).

- [ ] **Step 3: `server.py` 교체**

`src/water_api_mcp/server.py`를 다음으로 교체:

```python
"""water-api-mcp 진입점.

`--site` 옵션에 따라 8개 사이트 도구를 선택적으로 등록한다.
인증 키 매핑:
  - HRFCO_API_KEY → hrfco
  - GIMS_API_KEY → gims
  - DATA_GO_KR_API_KEY → kwater, nier, drought, sewage, waterworks (5 사이트 공유)

키가 없는 사이트의 도구는 등록 시점에 자동으로 제외되고 stderr에 비활성 로그가
출력된다.
"""
from __future__ import annotations

import argparse
import sys

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.drought import DroughtClient
from water_api_mcp.clients.gims import GIMSClient
from water_api_mcp.clients.hrfco import HRFCOClient
from water_api_mcp.clients.kwater import KwaterClient
from water_api_mcp.clients.nier import NierClient
from water_api_mcp.clients.sewage import SewageClient
from water_api_mcp.clients.waterworks import WaterworksClient
from water_api_mcp.config import Config
from water_api_mcp.tools import drought as drought_tools
from water_api_mcp.tools import gims as gims_tools
from water_api_mcp.tools import hrfco as hrfco_tools
from water_api_mcp.tools import kwater as kwater_tools
from water_api_mcp.tools import nier as nier_tools
from water_api_mcp.tools import sewage as sewage_tools
from water_api_mcp.tools import waterworks as waterworks_tools

_VALID_SITES: frozenset[str] = frozenset({
    "all", "hrfco", "gims", "kwater", "nier", "drought", "sewage", "waterworks"
})

# data.go.kr ServiceKey를 공유하는 5개 사이트
_DATA_GO_KR_SITES: tuple[tuple[str, type, object, str], ...] = (
    ("kwater", KwaterClient, kwater_tools, "2 K-water"),
    ("nier", NierClient, nier_tools, "2 NIER"),
    ("drought", DroughtClient, drought_tools, "2 drought"),
    ("sewage", SewageClient, sewage_tools, "2 sewage"),
    ("waterworks", WaterworksClient, waterworks_tools, "2 waterworks"),
)


def build_mcp(config: Config, site: str = "all") -> FastMCP:
    """주어진 Config와 site 옵션으로 MCP 인스턴스를 구성한다."""
    # argparse `choices=` covers the CLI path, but this guard protects
    # programmatic callers (e.g., embedders, tests) that call build_mcp directly.
    if site not in _VALID_SITES:
        raise ValueError(
            f"unknown site: {site!r} (expected one of {sorted(_VALID_SITES)})"
        )

    mcp = FastMCP("water-api-mcp")

    def _enabled(target: str) -> bool:
        return site in ("all", target)

    if _enabled("hrfco"):
        if config.hrfco_api_key:
            hrfco_tools.register_tools(
                mcp, HRFCOClient(service_key=config.hrfco_api_key)
            )
        else:
            print(
                "HRFCO_API_KEY missing → 6 HRFCO tools disabled",
                file=sys.stderr,
            )

    if _enabled("gims"):
        if config.gims_api_key:
            gims_tools.register_tools(
                mcp, GIMSClient(auth_key=config.gims_api_key)
            )
        else:
            print(
                "GIMS_API_KEY missing → 2 GIMS tools disabled",
                file=sys.stderr,
            )

    # 5개 사이트가 DATA_GO_KR_API_KEY 공유
    if config.data_go_kr_api_key:
        for site_name, client_cls, tool_module, _ in _DATA_GO_KR_SITES:
            if _enabled(site_name):
                tool_module.register_tools(
                    mcp, client_cls(auth_key=config.data_go_kr_api_key)
                )
    else:
        any_data_site_enabled = any(
            _enabled(s) for s, *_ in _DATA_GO_KR_SITES
        )
        if any_data_site_enabled:
            print(
                "DATA_GO_KR_API_KEY missing → 10 tools disabled "
                "(K-water/NIER/drought/sewage/waterworks)",
                file=sys.stderr,
            )

    return mcp


def main() -> None:
    parser = argparse.ArgumentParser(prog="water-api-mcp")
    parser.add_argument(
        "--site",
        default="all",
        choices=sorted(_VALID_SITES),
        help="Which site's tools to expose. Default: all",
    )
    args = parser.parse_args()

    config = Config.from_env()
    mcp = build_mcp(config, site=args.site)
    # PHASE2-TODO: clients created inside build_mcp are not closed on shutdown.
    # OK for stdio (process exits, OS cleans up sockets). When adding non-stdio
    # transports (HTTP/SSE) or embedding build_mcp in a long-lived process,
    # either:
    #   (a) return (FastMCP, list[Closeable]) from build_mcp so callers close
    #       clients explicitly, or
    #   (b) use FastMCP lifespan hooks to register client.close() callbacks.
    mcp.run()


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: 테스트 통과 확인**

```powershell
python -m uv run pytest tests/test_server_routing.py -v
```

기대: 9 PASS.

- [ ] **Step 5: 전체 회귀**

```powershell
python -m uv run pytest -v
```

기대: 모든 테스트 PASS.

- [ ] **Step 6: 커밋**

```bash
git add src/water_api_mcp/server.py tests/test_server_routing.py
git commit -m "feat(server): route 8 sites; 5 share DATA_GO_KR_API_KEY"
```

---

## Task 10: README + `.env.example` + 마무리

**Files:**
- Modify: `README.md`
- Modify: `.env.example`

- [ ] **Step 1: `.env.example` 업데이트**

`.env.example`을 다음으로 교체:

```
# water-api-mcp 환경변수 예시
#
# 사용법:
#   1. 이 파일을 `.env`로 복사
#   2. 발급받은 키 값을 채워 넣기
#   3. `.env`는 .gitignore에 포함되어 있어 커밋되지 않음

# Phase 1: 한강홍수통제소 (HRFCO)
# 발급: https://www.hrfco.go.kr/web/openapiPage/intro.do
HRFCO_API_KEY=

# Phase 2-1: 국가지하수정보센터 (GIMS) — 자체 인증키
# 발급: https://www.gims.go.kr/apiIntro.do
GIMS_API_KEY=

# Phase 2-2: data.go.kr ServiceKey (5개 사이트 공유)
#   - K-water 공공데이터 개방포털
#   - 물환경정보시스템 (NIER)
#   - 국가가뭄정보포털
#   - 하수도정보시스템
#   - 국가상수도정보시스템
# 발급: https://www.data.go.kr 회원가입 후 사용할 데이터셋마다 활용신청
DATA_GO_KR_API_KEY=
```

- [ ] **Step 2: README 업데이트**

`README.md`에서 다음 변경:

(a) Phase 1·Phase 2 안내 갱신
(b) "API 키 발급" 섹션을 GIMS + data.go.kr 안내로 교체
(c) "Phase 1 도구 목록" + "Phase 2 도구 목록" 명시
(d) `--site` 옵션을 8개로 갱신

README의 변경분이 큼. 다음 내용을 README.md 전체 본문에 반영(전체 교체):

(분량 제한으로 README 전체는 commit 시 `git diff`로 확인. 핵심 섹션만 표시.)

```markdown
# water-api-mcp

한국 물 관련 정부 OpenAPI 7개를 MCP(Model Context Protocol)로 묶어, Claude 같은 LLM이 도구로 직접 호출할 수 있게 해주는 Python 패키지입니다.

**Phase 1 (사용 가능)**: HRFCO 한강홍수통제소 — 자체 서비스키, 5개 카테고리(수위·강수·댐·보·홍수예보) + 관측소 메타데이터. 도구 6개.

**Phase 2 (사용 가능)**: GIMS · K-water · 물환경(NIER) · 가뭄 · 하수도 · 상수도 — 공통 `DatasetBasedClient` 패턴, 사이트당 search+fetch 2개 도구. 도구 12개. 총 18개 도구.

## API 키 발급

| 사이트 | 발급 위치 | 환경변수 |
|---|---|---|
| HRFCO | https://www.hrfco.go.kr/web/openapiPage/intro.do | `HRFCO_API_KEY` |
| GIMS | https://www.gims.go.kr/apiIntro.do | `GIMS_API_KEY` |
| 그 외 5개 사이트 | https://www.data.go.kr (회원가입 + 사용할 데이터셋마다 활용신청) | `DATA_GO_KR_API_KEY` |

(README의 나머지 섹션은 Phase 1 작업 결과를 유지하면서 6 도구 → 18 도구로 표 갱신)
```

위 README 변경의 정확한 텍스트는 다음 명령으로 현재 README를 읽고 그 위에 sed/edit으로 적용:

1. "Phase 1 (현재 사용 가능)" 줄을 "Phase 1 (사용 가능)" 로 변경
2. "Phase 2 (개발 중, placeholder 코드만 존재)" 부분 전체를 "Phase 2 (사용 가능)" 로 변경하고 위 내용으로 교체
3. "Phase 1 도구 목록 (총 6개)" 표 아래에 "Phase 2 도구 목록 (총 12개)" 표 추가
4. "🛠 사이트 일부만 사용하고 싶다면" 섹션의 `--site` 옵션 8개로 갱신
5. "🚧 Phase 2 도구 (placeholder, 미완성)" 섹션 삭제 (이제 완성됨)
6. "🗺️ 로드맵" 섹션의 Phase 2를 "완료"로 갱신

- [ ] **Step 3: 전체 테스트**

```powershell
python -m uv run pytest -v
```

기대: 모든 테스트 PASS.

- [ ] **Step 4: 커밋**

```bash
git add README.md .env.example
git commit -m "docs: README/env example for Phase 2 (18 tools, 8 sites, 3 env vars)"
```

---

## Task 11: 통합 점검 (수동, 실제 키 필요) — BLOCKING

**Files:** 없음 (사용자 검증)

- [ ] **Step 1: 환경 준비**

`.env`에 3개 키 모두 채움:
```
HRFCO_API_KEY=...
GIMS_API_KEY=...
DATA_GO_KR_API_KEY=...
```

각 사이트 인덱스(`_data/*.json`)의 PLACEHOLDER를 실제 데이터셋으로 교체 (Task 3~8 사용자 검증 단계에서 이미 일부 채워졌어야 함).

- [ ] **Step 2: 통합 모드 실행**

```powershell
cd "D:\Users\KEI\Desktop\water-api-mcp"
python -m uv run water-api-mcp
```

별도 터미널에서 MCP Inspector로 도구 18개 노출 확인:

```powershell
npx @modelcontextprotocol/inspector python -m uv run water-api-mcp
```

- [ ] **Step 3: 각 사이트 대표 호출 1회씩**

MCP Inspector에서:
- `hrfco_list_stations(type="waterlevel")` → 1414건
- `gims_search_datasets(query="")` → 인덱스 항목들
- `kwater_search_datasets(query="댐")` → 인덱스 매칭
- `nier_search_datasets(query="수질")` → 매칭
- `drought_search_datasets(query="SPI")` → 매칭
- `sewage_search_datasets(query="")` → 인덱스 항목들
- `waterworks_search_datasets(query="")` → 인덱스 항목들

- [ ] **Step 4: 키 누락 시나리오**

```powershell
Remove-Item env:DATA_GO_KR_API_KEY
python -m uv run water-api-mcp --site all
```

stderr에 `DATA_GO_KR_API_KEY missing → 10 tools disabled (K-water/NIER/drought/sewage/waterworks)` 출력 + MCP Inspector에서 5개 사이트 10개 도구가 사라진 것 확인.

- [ ] **Step 5: 사이트별 모드**

```powershell
python -m uv run water-api-mcp --site nier      # 2개 도구
python -m uv run water-api-mcp --site drought   # 2개 도구
```

- [ ] **Step 6: spec §12 성공 기준 모두 체크 + 마지막 커밋**

[Phase 2 spec § 12](../specs/2026-05-18-water-api-mcp-phase2-design.md) 항목 1~7번 모두 ✓ 처리.

```bash
git add -A
git commit -m "chore: Phase 2 manual integration verified" || echo "no changes"
```

---

## Plan Self-Review

**1. Spec coverage:**

- §2 범위 (6개 사이트) → Task 3~8
- §3 기술 스택 (추가 의존성 없음) → 변경 없음 ✓
- §4 아키텍처 (DatasetBasedClient + 사이트별 서브클래스 + helper) → Task 1, 3~8
- §5 데이터셋 인덱스 형식 (id/title/description/category/endpoint_path/required_params/optional_params) → Task 1·3~8의 시드 JSON
- §6 환경변수 (`GIMS_API_KEY` + `DATA_GO_KR_API_KEY`) → Task 2 (Config) + Task 9 (server)
- §7 에러 처리 (httpx 예외 그대로 propagate) → Task 1의 `get_dataset` raise_for_status
- §8 통합 MCP (`--site` 8 사이트) → Task 9
- §9 단계 분할 → Task 1~11 매핑
- §10 사이트별 사전 확인 → Task 0 + Task 3~8 each have BLOCKING 검증 게이트
- §11 비목표 (자동 스크래핑 안 함, 통합 스키마 안 만듦, WMS/WFS 제외) → 명시되어 있음
- §12 종료 정의 → Task 11
- §13 마이그레이션 (Phase 1 코드 재작성) → Task 3 (gims), Task 4 (kwater)

모두 매핑됨.

**2. Placeholder scan:**

본 plan에 등장하는 "PLACEHOLDER"는 `_data/<site>_index.json` 안의 시드 데이터 placeholder다. 이는 의도된 것으로, 사용자가 사이트 활용신청 후 채우도록 안내. 코드/도구/테스트의 placeholder는 없음.

Task 7·8 Step 2에서 "Task 6과 동일한 패턴"으로 줄인 부분이 있다. 코드는 모두 본문에 제시되어 있으므로 "다른 태스크 참조"가 아니라 "치환 가이드"로 봐도 무방. 안전을 위해 Task 7/8의 모든 코드 블록을 명시적으로 제공.

**3. Type consistency:**

- `DatasetBasedClient.__init__(auth_key, index_path, timeout)` — 모든 서브클래스가 동일 인자
- `register_dataset_tools(mcp, client, prefix, source, site_description_ko)` — 6개 사이트가 동일 인자
- `Config(hrfco_api_key, gims_api_key, data_go_kr_api_key)` — 일관

서로 시그니처 충돌 없음.

---

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-05-18-water-api-mcp-phase2.md`. Two execution options:

**1. Subagent-Driven (recommended)** — Task별로 새 subagent를 띄워서 작업하고, 그 사이에 리뷰. Phase 1 때와 같은 흐름.

**2. Inline Execution** — 현재 세션에서 그대로 실행.

어떤 방식으로 진행할까요?
