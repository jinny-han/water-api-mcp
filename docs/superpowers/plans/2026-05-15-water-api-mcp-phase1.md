# water-api-mcp Phase 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 한국 물 관련 정부 API 3개(HRFCO·GIMS·K-water)를 묶어, MCP를 통해 LLM이 도구로 호출할 수 있는 Python 패키지를 만든다.

**Architecture:** 단일 Python 패키지 + 다중 진입점. 사이트별 HTTP 클라이언트와 MCP 도구를 분리하고, `server.py`가 `--site` 인자에 따라 도구를 선택적으로 등록한다. 키가 없는 사이트는 도구 등록 시점에 자동 비활성화.

**Tech Stack:** Python 3.11+, uv (패키지 관리), httpx (HTTP), xmltodict (XML 파싱), mcp (공식 SDK), pytest + respx (테스트·HTTP 모킹).

**Spec:** [docs/superpowers/specs/2026-05-15-water-api-mcp-design.md](../specs/2026-05-15-water-api-mcp-design.md)

---

## Task 0: 사전 확인 — 사용자 직접 작업 (BLOCKING)

이 단계는 사용자가 직접 수행해야 한다. Claude는 키를 발급받을 수 없다. 결과를 spec의 5.1·5.2·5.3·10번 섹션에 반영한 뒤 Task 1로 넘어간다.

**Files:**
- Modify: `docs/superpowers/specs/2026-05-15-water-api-mcp-design.md` (확인 결과 반영)

- [ ] **Step 1: HRFCO 키 발급 및 대표 호출**

발급: <https://www.hrfco.go.kr/web/openapiPage/intro.do>

발급된 키로 다음을 호출하여 응답 JSON을 spec에 기록:
```
https://api.hrfco.go.kr/{발급키}/waterlevel/info.json
https://api.hrfco.go.kr/{발급키}/waterlevel/list/1H/{관측소코드}/{시작}/{끝}.json
```
확인 사항: `info` 응답에 좌표(lat/lon) 포함 여부, 응답 최상위 키 이름(`content`인지 다른 이름인지), 시계열 응답의 항목 키 이름.

- [ ] **Step 2: GIMS 활용신청 및 대표 호출**

신청: <https://www.gims.go.kr/apiIntro.do> (승인까지 1~3영업일 소요 가능)

승인 후: 지하수위 조회 API 1건을 호출해 응답 스키마 기록. 특히 `gims_get_water_quality`가 연도 단위인지 기간 단위인지 확정.

- [ ] **Step 3: K-water 인증 방식 확인**

<https://opendata.kwater.or.kr/open/data/list/list.do>에서 "API" 태그 데이터셋 1건을 클릭. 호출 가이드 페이지에서 다음을 기록:
- 인증 헤더/파라미터 이름
- ServiceKey가 자체 발급인지 data.go.kr 위임인지
- 기본 응답 포맷(JSON/XML)

- [ ] **Step 4: K-water 검색 API 존재 확인**

opendata.kwater.or.kr 사이트에서 "데이터셋 검색" 기능이 외부 API로도 호출 가능한지 확인. 검색 API URL이 있으면 spec 5.3에 기록.

검색 API가 없다면 → fallback 경로(정적 인덱스 동봉)로 진행. Task 7에서 스크래핑 단계 추가.

- [ ] **Step 5: spec 갱신 및 커밋**

확인 결과를 [spec](../specs/2026-05-15-water-api-mcp-design.md)의 5.1, 5.2, 5.3, 10번 섹션에 반영 후 커밋:
```bash
git add docs/superpowers/specs/2026-05-15-water-api-mcp-design.md
git commit -m "docs: pre-implementation API verifications recorded"
```

---

## Task 1: 프로젝트 스캐폴딩

**Files:**
- Create: `pyproject.toml`
- Create: `src/water_api_mcp/__init__.py`
- Create: `src/water_api_mcp/server.py`
- Create: `tests/__init__.py`
- Create: `tests/test_server_smoke.py`
- Create: `.gitignore`

- [ ] **Step 1: `pyproject.toml` 작성**

```toml
[project]
name = "water-api-mcp"
version = "0.1.0"
description = "MCP server for Korean water-related government APIs (HRFCO, GIMS, K-water)"
readme = "README.md"
requires-python = ">=3.11"
license = { text = "MIT" }
dependencies = [
    "mcp>=1.0.0",
    "httpx>=0.27",
    "xmltodict>=0.13",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "respx>=0.21",
]

[project.scripts]
water-api-mcp = "water_api_mcp.server:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/water_api_mcp"]

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
```

- [ ] **Step 2: 패키지 골격 파일 생성**

`src/water_api_mcp/__init__.py`:
```python
__version__ = "0.1.0"
```

`src/water_api_mcp/server.py` (현 단계는 최소 스텁):
```python
def main() -> None:
    """water-api-mcp 진입점. Task 9에서 실제 구현."""
    raise NotImplementedError("server entry point not yet implemented")
```

`tests/__init__.py`: 빈 파일.

`.gitignore`:
```
__pycache__/
*.pyc
.venv/
.pytest_cache/
*.egg-info/
dist/
build/
.env
```

- [ ] **Step 3: 스모크 테스트 작성**

`tests/test_server_smoke.py`:
```python
import water_api_mcp


def test_package_version_present() -> None:
    assert isinstance(water_api_mcp.__version__, str)
    assert water_api_mcp.__version__ != ""
```

- [ ] **Step 4: 의존성 동기화 후 테스트 실행 (FAIL 또는 PASS 확인)**

PowerShell에서:
```powershell
uv sync --extra dev
uv run pytest -v
```

기대: `test_package_version_present` PASS 1건.

- [ ] **Step 5: 커밋**

```bash
git add pyproject.toml src tests .gitignore
git commit -m "feat: scaffold water-api-mcp package with uv + pytest"
```

---

## Task 2: Config 모듈 (환경변수 로딩)

**Files:**
- Create: `src/water_api_mcp/config.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: `tests/test_config.py` 작성 (실패하도록)**

```python
import pytest
from water_api_mcp.config import Config


def test_from_env_reads_all_three_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "h-key")
    monkeypatch.setenv("GIMS_API_KEY", "g-key")
    monkeypatch.setenv("KWATER_API_KEY", "k-key")

    config = Config.from_env()

    assert config.hrfco_api_key == "h-key"
    assert config.gims_api_key == "g-key"
    assert config.kwater_api_key == "k-key"


def test_from_env_missing_keys_become_none(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ("HRFCO_API_KEY", "GIMS_API_KEY", "KWATER_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    config = Config.from_env()

    assert config.hrfco_api_key is None
    assert config.gims_api_key is None
    assert config.kwater_api_key is None


def test_available_sites_reflects_present_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HRFCO_API_KEY", "h-key")
    monkeypatch.delenv("GIMS_API_KEY", raising=False)
    monkeypatch.setenv("KWATER_API_KEY", "k-key")

    config = Config.from_env()

    assert config.available_sites() == {"hrfco", "kwater"}
```

- [ ] **Step 2: 테스트가 실패하는지 확인**

```powershell
uv run pytest tests/test_config.py -v
```

기대: 3건 FAIL (`ModuleNotFoundError: No module named 'water_api_mcp.config'`)

- [ ] **Step 3: `src/water_api_mcp/config.py` 구현**

```python
"""환경변수 기반 설정. 키가 없는 사이트는 도구 등록 시점에 비활성화된다."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    hrfco_api_key: str | None
    gims_api_key: str | None
    kwater_api_key: str | None

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            hrfco_api_key=os.environ.get("HRFCO_API_KEY") or None,
            gims_api_key=os.environ.get("GIMS_API_KEY") or None,
            kwater_api_key=os.environ.get("KWATER_API_KEY") or None,
        )

    def available_sites(self) -> set[str]:
        sites: set[str] = set()
        if self.hrfco_api_key:
            sites.add("hrfco")
        if self.gims_api_key:
            sites.add("gims")
        if self.kwater_api_key:
            sites.add("kwater")
        return sites
```

- [ ] **Step 4: 테스트 통과 확인**

```powershell
uv run pytest tests/test_config.py -v
```

기대: 3건 PASS.

- [ ] **Step 5: 커밋**

```bash
git add src/water_api_mcp/config.py tests/test_config.py
git commit -m "feat: config module reading API keys from environment"
```

---

## Task 3: HRFCO HTTP 클라이언트

**Files:**
- Create: `src/water_api_mcp/clients/__init__.py`
- Create: `src/water_api_mcp/clients/hrfco.py`
- Create: `tests/clients/__init__.py`
- Create: `tests/clients/test_hrfco_client.py`

> ⚠️ Task 0에서 확인한 실제 응답 키 이름이 spec과 다르면, 아래 코드의 응답 파싱 부분(`content` 필드 등)을 그에 맞게 조정. 응답 스키마 변경은 응답 dict의 키 이름만 바꾸면 되도록 클라이언트는 raw 응답을 그대로 반환한다.

- [ ] **Step 1: 테스트 작성**

`tests/clients/__init__.py`: 빈 파일.

`tests/clients/test_hrfco_client.py`:
```python
import httpx
import pytest
import respx
from water_api_mcp.clients.hrfco import HRFCOClient


BASE = "https://api.hrfco.go.kr"


@respx.mock
def test_list_stations_calls_info_endpoint() -> None:
    respx.get(f"{BASE}/test-key/waterlevel/info.json").mock(
        return_value=httpx.Response(
            200,
            json={"content": [{"wlobscd": "1018640", "obsnm": "한강대교"}]},
        )
    )

    client = HRFCOClient(service_key="test-key")
    result = client.list_stations("waterlevel")

    assert result == {"content": [{"wlobscd": "1018640", "obsnm": "한강대교"}]}


@respx.mock
def test_get_timeseries_builds_correct_url() -> None:
    url = f"{BASE}/test-key/waterlevel/list/1H/1018640/202601010000/202601020000.json"
    respx.get(url).mock(
        return_value=httpx.Response(
            200,
            json={"content": [{"ymdhm": "202601010000", "wl": "1.23"}]},
        )
    )

    client = HRFCOClient(service_key="test-key")
    result = client.get_timeseries(
        type_="waterlevel",
        station_code="1018640",
        start="202601010000",
        end="202601020000",
        interval="1H",
    )

    assert result["content"][0]["wl"] == "1.23"


@respx.mock
def test_upstream_error_raises_httpx_error() -> None:
    respx.get(f"{BASE}/test-key/waterlevel/info.json").mock(
        return_value=httpx.Response(500, text="server error")
    )

    client = HRFCOClient(service_key="test-key")
    with pytest.raises(httpx.HTTPStatusError):
        client.list_stations("waterlevel")
```

- [ ] **Step 2: 테스트 실패 확인**

```powershell
uv run pytest tests/clients/test_hrfco_client.py -v
```

기대: 모두 `ModuleNotFoundError`로 FAIL.

- [ ] **Step 3: `clients/__init__.py` 작성 (빈 파일)**

`src/water_api_mcp/clients/__init__.py`: 빈 파일.

- [ ] **Step 4: HRFCO 클라이언트 구현**

`src/water_api_mcp/clients/hrfco.py`:
```python
"""한강홍수통제소(HRFCO) OpenAPI 클라이언트.

URL 패턴: https://api.hrfco.go.kr/{ServiceKey}/{type}/{kind}/...

`list_stations`는 관측소 메타데이터, `get_timeseries`는 측정 시계열을 반환한다.
응답은 가공 없이 raw JSON dict를 그대로 돌려준다. 도구 계층(`tools/hrfco.py`)
에서 LLM이 보기 좋은 형태로 정리한다.
"""
from __future__ import annotations

from typing import Literal

import httpx

StationType = Literal["waterlevel", "rainfall", "dam", "bo"]
Interval = Literal["10M", "1H", "1D"]


class HRFCOClient:
    BASE_URL = "https://api.hrfco.go.kr"

    def __init__(self, service_key: str, timeout: float = 10.0) -> None:
        self.service_key = service_key
        self._client = httpx.Client(timeout=timeout)

    def list_stations(self, type_: StationType) -> dict:
        url = f"{self.BASE_URL}/{self.service_key}/{type_}/info.json"
        response = self._client.get(url)
        response.raise_for_status()
        return response.json()

    def get_timeseries(
        self,
        type_: StationType,
        station_code: str,
        start: str,
        end: str,
        interval: Interval = "1H",
    ) -> dict:
        url = (
            f"{self.BASE_URL}/{self.service_key}/{type_}/list/"
            f"{interval}/{station_code}/{start}/{end}.json"
        )
        response = self._client.get(url)
        response.raise_for_status()
        return response.json()

    def close(self) -> None:
        self._client.close()
```

- [ ] **Step 5: 테스트 통과 확인**

```powershell
uv run pytest tests/clients/test_hrfco_client.py -v
```

기대: 3건 PASS.

- [ ] **Step 6: 커밋**

```bash
git add src/water_api_mcp/clients/__init__.py src/water_api_mcp/clients/hrfco.py tests/clients/__init__.py tests/clients/test_hrfco_client.py
git commit -m "feat: HRFCO HTTP client with list_stations and get_timeseries"
```

---

## Task 4: HRFCO MCP 도구 (5개)

**Files:**
- Create: `src/water_api_mcp/tools/__init__.py`
- Create: `src/water_api_mcp/tools/hrfco.py`
- Create: `tests/tools/__init__.py`
- Create: `tests/tools/test_hrfco_tools.py`

도구 5개를 정의: `hrfco_list_stations`, `hrfco_get_waterlevel`, `hrfco_get_rainfall`, `hrfco_get_dam`, `hrfco_get_weir`. 각 도구는 클라이언트 메서드를 호출하고 응답에 `truncated` 플래그(limit 초과 시)와 `source: "hrfco"`를 붙인다.

- [ ] **Step 1: 테스트 작성**

`tests/tools/__init__.py`: 빈 파일.

`tests/tools/test_hrfco_tools.py`:
```python
from unittest.mock import MagicMock

import pytest
from mcp.server.fastmcp import FastMCP

from water_api_mcp.tools.hrfco import register_tools


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def fake_client() -> MagicMock:
    client = MagicMock()
    client.list_stations.return_value = {
        "content": [{"wlobscd": "1018640", "obsnm": "한강대교"}]
    }
    client.get_timeseries.return_value = {
        "content": [
            {"ymdhm": "202601010000", "wl": "1.23", "fw": "100"},
            {"ymdhm": "202601010100", "wl": "1.24", "fw": "101"},
        ]
    }
    return client


def test_register_tools_adds_five_tools(mcp: FastMCP, fake_client: MagicMock) -> None:
    register_tools(mcp, fake_client)
    names = {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]
    assert names == {
        "hrfco_list_stations",
        "hrfco_get_waterlevel",
        "hrfco_get_rainfall",
        "hrfco_get_dam",
        "hrfco_get_weir",
    }


async def test_list_stations_passes_type(mcp: FastMCP, fake_client: MagicMock) -> None:
    register_tools(mcp, fake_client)
    tool = mcp._tool_manager.get_tool("hrfco_list_stations")  # type: ignore[attr-defined]

    result = await tool.fn(type="waterlevel")

    fake_client.list_stations.assert_called_once_with("waterlevel")
    assert result["source"] == "hrfco"
    assert result["data"] == {"content": [{"wlobscd": "1018640", "obsnm": "한강대교"}]}


async def test_get_waterlevel_passes_args_and_marks_truncated(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    tool = mcp._tool_manager.get_tool("hrfco_get_waterlevel")  # type: ignore[attr-defined]

    result = await tool.fn(
        station_code="1018640",
        start="202601010000",
        end="202601020000",
        interval="1H",
        limit=1,
    )

    fake_client.get_timeseries.assert_called_once_with(
        type_="waterlevel",
        station_code="1018640",
        start="202601010000",
        end="202601020000",
        interval="1H",
    )
    assert result["truncated"] is True
    assert len(result["data"]) == 1
    assert result["source"] == "hrfco"
```

- [ ] **Step 2: 테스트 실패 확인**

```powershell
uv run pytest tests/tools/test_hrfco_tools.py -v
```

기대: 모두 `ModuleNotFoundError`로 FAIL.

- [ ] **Step 3: 도구 모듈 구현**

`src/water_api_mcp/tools/__init__.py`: 빈 파일.

`src/water_api_mcp/tools/hrfco.py`:
```python
"""HRFCO MCP 도구 정의. `register_tools(mcp, client)`로 5개 도구를 등록한다."""
from __future__ import annotations

from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.hrfco import HRFCOClient


def _shape_timeseries(raw: dict, limit: int) -> dict[str, Any]:
    items = raw.get("content", [])
    truncated = len(items) > limit
    return {
        "source": "hrfco",
        "truncated": truncated,
        "data": items[:limit],
        "last_timestamp": items[limit - 1].get("ymdhm") if truncated else None,
    }


def register_tools(mcp: FastMCP, client: HRFCOClient) -> None:
    @mcp.tool()
    async def hrfco_list_stations(
        type: Literal["waterlevel", "rainfall", "dam", "bo"],
    ) -> dict[str, Any]:
        """관측소 메타데이터 목록을 반환한다.

        Args:
            type: 관측소 종류 (waterlevel=수위, rainfall=강수량, dam=댐, bo=보)
        """
        raw = client.list_stations(type)
        return {"source": "hrfco", "data": raw}

    @mcp.tool()
    async def hrfco_get_waterlevel(
        station_code: str,
        start: str,
        end: str,
        interval: Literal["10M", "1H", "1D"] = "1H",
        limit: int = 1000,
    ) -> dict[str, Any]:
        """수위·유량 시계열 조회. start/end 형식: YYYYMMDDHHMM."""
        raw = client.get_timeseries(
            type_="waterlevel",
            station_code=station_code,
            start=start,
            end=end,
            interval=interval,
        )
        return _shape_timeseries(raw, limit)

    @mcp.tool()
    async def hrfco_get_rainfall(
        station_code: str,
        start: str,
        end: str,
        interval: Literal["10M", "1H", "1D"] = "1H",
        limit: int = 1000,
    ) -> dict[str, Any]:
        """강수량 시계열 조회. start/end 형식: YYYYMMDDHHMM."""
        raw = client.get_timeseries(
            type_="rainfall",
            station_code=station_code,
            start=start,
            end=end,
            interval=interval,
        )
        return _shape_timeseries(raw, limit)

    @mcp.tool()
    async def hrfco_get_dam(
        dam_code: str,
        start: str,
        end: str,
        interval: Literal["10M", "1H", "1D"] = "1H",
        limit: int = 1000,
    ) -> dict[str, Any]:
        """댐 저수위·유입·방류 시계열 조회. start/end 형식: YYYYMMDDHHMM."""
        raw = client.get_timeseries(
            type_="dam",
            station_code=dam_code,
            start=start,
            end=end,
            interval=interval,
        )
        return _shape_timeseries(raw, limit)

    @mcp.tool()
    async def hrfco_get_weir(
        weir_code: str,
        start: str,
        end: str,
        interval: Literal["10M", "1H", "1D"] = "1H",
        limit: int = 1000,
    ) -> dict[str, Any]:
        """보 상·하류 수위·유량 시계열 조회. start/end 형식: YYYYMMDDHHMM."""
        raw = client.get_timeseries(
            type_="bo",
            station_code=weir_code,
            start=start,
            end=end,
            interval=interval,
        )
        return _shape_timeseries(raw, limit)
```

- [ ] **Step 4: 테스트 통과 확인**

```powershell
uv run pytest tests/tools/test_hrfco_tools.py -v
```

기대: 3건 PASS.

- [ ] **Step 5: 커밋**

```bash
git add src/water_api_mcp/tools/__init__.py src/water_api_mcp/tools/hrfco.py tests/tools/__init__.py tests/tools/test_hrfco_tools.py
git commit -m "feat: HRFCO MCP tools (5 tools with truncation and source tagging)"
```

---

## Task 5: GIMS HTTP 클라이언트

**Files:**
- Create: `src/water_api_mcp/clients/gims.py`
- Create: `tests/clients/test_gims_client.py`

> ⚠️ GIMS 실제 URL과 응답은 Task 0에서 확인. 아래 코드의 `BASE_URL`과 엔드포인트 경로는 확인 결과에 따라 수정. 기본 구조(get/raise_for_status/json 반환)는 그대로 유지.

- [ ] **Step 1: 테스트 작성**

`tests/clients/test_gims_client.py`:
```python
import httpx
import pytest
import respx
from water_api_mcp.clients.gims import GIMSClient


BASE = "https://www.gims.go.kr/api"  # Task 0 확인 후 spec에서 확정한 값으로 교체


@respx.mock
def test_list_stations_returns_raw_json() -> None:
    respx.get(f"{BASE}/stations").mock(
        return_value=httpx.Response(
            200, json={"items": [{"code": "GW001", "name": "서울 1호"}]}
        )
    )

    client = GIMSClient(service_key="k")
    result = client.list_stations()

    assert result == {"items": [{"code": "GW001", "name": "서울 1호"}]}


@respx.mock
def test_get_groundwater_level_calls_endpoint_with_params() -> None:
    route = respx.get(f"{BASE}/groundwater-level").mock(
        return_value=httpx.Response(200, json={"items": []})
    )

    client = GIMSClient(service_key="k")
    client.get_groundwater_level("GW001", "20260101", "20260102")

    assert route.called
    request = route.calls[0].request
    assert "GW001" in request.url.query.decode()


@respx.mock
def test_upstream_error_raises() -> None:
    respx.get(f"{BASE}/stations").mock(return_value=httpx.Response(503))
    client = GIMSClient(service_key="k")
    with pytest.raises(httpx.HTTPStatusError):
        client.list_stations()
```

- [ ] **Step 2: 테스트 실패 확인**

```powershell
uv run pytest tests/clients/test_gims_client.py -v
```

기대: `ModuleNotFoundError`로 FAIL.

- [ ] **Step 3: GIMS 클라이언트 구현**

`src/water_api_mcp/clients/gims.py`:
```python
"""국가지하수정보센터(GIMS) OpenAPI 클라이언트.

BASE_URL과 엔드포인트 경로는 Task 0의 활용신청 승인 후 확정된 명세에 맞춰
수정한다. 응답은 raw JSON dict로 반환.
"""
from __future__ import annotations

import httpx


class GIMSClient:
    # Task 0에서 확정한 실제 URL로 교체
    BASE_URL = "https://www.gims.go.kr/api"

    def __init__(self, service_key: str, timeout: float = 10.0) -> None:
        self.service_key = service_key
        self._client = httpx.Client(
            timeout=timeout, params={"serviceKey": service_key}
        )

    def list_stations(self, region: str | None = None) -> dict:
        params = {"region": region} if region else {}
        response = self._client.get(f"{self.BASE_URL}/stations", params=params)
        response.raise_for_status()
        return response.json()

    def get_groundwater_level(
        self, station_code: str, start: str, end: str
    ) -> dict:
        params = {"stationCode": station_code, "start": start, "end": end}
        response = self._client.get(
            f"{self.BASE_URL}/groundwater-level", params=params
        )
        response.raise_for_status()
        return response.json()

    def get_water_quality(self, station_code: str, year: str) -> dict:
        # Task 0 확인 후 year vs start/end 단위 조정
        params = {"stationCode": station_code, "year": year}
        response = self._client.get(
            f"{self.BASE_URL}/water-quality", params=params
        )
        response.raise_for_status()
        return response.json()

    def close(self) -> None:
        self._client.close()
```

- [ ] **Step 4: 테스트 통과 확인**

```powershell
uv run pytest tests/clients/test_gims_client.py -v
```

기대: 3건 PASS.

- [ ] **Step 5: 커밋**

```bash
git add src/water_api_mcp/clients/gims.py tests/clients/test_gims_client.py
git commit -m "feat: GIMS HTTP client with list/level/quality endpoints"
```

---

## Task 6: GIMS MCP 도구 (3개)

**Files:**
- Create: `src/water_api_mcp/tools/gims.py`
- Create: `tests/tools/test_gims_tools.py`

- [ ] **Step 1: 테스트 작성**

`tests/tools/test_gims_tools.py`:
```python
from unittest.mock import MagicMock

import pytest
from mcp.server.fastmcp import FastMCP

from water_api_mcp.tools.gims import register_tools


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def fake_client() -> MagicMock:
    client = MagicMock()
    client.list_stations.return_value = {"items": [{"code": "GW001"}]}
    client.get_groundwater_level.return_value = {
        "items": [
            {"time": "202601010000", "level_m": 5.1},
            {"time": "202601010100", "level_m": 5.2},
        ]
    }
    client.get_water_quality.return_value = {"items": [{"year": "2026"}]}
    return client


def test_register_tools_adds_three_tools(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    names = {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]
    assert names == {
        "gims_list_stations",
        "gims_get_groundwater_level",
        "gims_get_water_quality",
    }


async def test_list_stations_forwards_region(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    tool = mcp._tool_manager.get_tool("gims_list_stations")  # type: ignore[attr-defined]

    result = await tool.fn(region="대전")

    fake_client.list_stations.assert_called_once_with("대전")
    assert result["source"] == "gims"


async def test_groundwater_level_applies_limit(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    tool = mcp._tool_manager.get_tool("gims_get_groundwater_level")  # type: ignore[attr-defined]

    result = await tool.fn(
        station_code="GW001", start="20260101", end="20260102", limit=1
    )

    assert result["truncated"] is True
    assert len(result["data"]) == 1
```

- [ ] **Step 2: 테스트 실패 확인**

```powershell
uv run pytest tests/tools/test_gims_tools.py -v
```

기대: `ModuleNotFoundError`로 FAIL.

- [ ] **Step 3: 도구 모듈 구현**

`src/water_api_mcp/tools/gims.py`:
```python
"""GIMS MCP 도구 정의. `register_tools(mcp, client)`로 3개 도구를 등록한다."""
from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.gims import GIMSClient


def _shape_list(raw: dict, limit: int) -> dict[str, Any]:
    items = raw.get("items", [])
    truncated = len(items) > limit
    return {
        "source": "gims",
        "truncated": truncated,
        "data": items[:limit],
    }


def register_tools(mcp: FastMCP, client: GIMSClient) -> None:
    @mcp.tool()
    async def gims_list_stations(region: str | None = None) -> dict[str, Any]:
        """국가지하수 관측망 목록. region 인자로 지역명 필터링."""
        raw = client.list_stations(region=region)
        return {"source": "gims", "data": raw}

    @mcp.tool()
    async def gims_get_groundwater_level(
        station_code: str, start: str, end: str, limit: int = 1000
    ) -> dict[str, Any]:
        """지하수위 시계열. start/end 형식: YYYYMMDD."""
        raw = client.get_groundwater_level(station_code, start, end)
        return _shape_list(raw, limit)

    @mcp.tool()
    async def gims_get_water_quality(
        station_code: str, year: str
    ) -> dict[str, Any]:
        """지하수 수질 자료. year는 4자리 연도(예: '2026'). 실제 API가 기간 단위를
        쓸 경우 Task 0 확인 결과에 맞춰 파라미터를 수정한다."""
        raw = client.get_water_quality(station_code, year)
        return {"source": "gims", "data": raw}
```

- [ ] **Step 4: 테스트 통과 확인**

```powershell
uv run pytest tests/tools/test_gims_tools.py -v
```

기대: 3건 PASS.

- [ ] **Step 5: 커밋**

```bash
git add src/water_api_mcp/tools/gims.py tests/tools/test_gims_tools.py
git commit -m "feat: GIMS MCP tools (3 tools)"
```

---

## Task 7: K-water HTTP 클라이언트 (검색 + 조회)

**Files:**
- Create: `src/water_api_mcp/clients/kwater.py`
- Create: `tests/clients/test_kwater_client.py`
- Conditionally create: `src/water_api_mcp/_data/kwater_index.json` (정적 인덱스 fallback)

> ⚠️ Task 0의 결과 분기:
> - **검색 API가 있음** → `KwaterClient.search_datasets`는 해당 API를 호출
> - **검색 API가 없음** → 패키지에 `_data/kwater_index.json`을 동봉하고 로컬 필터링. 빌드 시 수집 스크립트를 `scripts/scrape_kwater_index.py`로 별도 작성(이 Task 안에서)

- [ ] **Step 1: 테스트 작성 (정적 인덱스 fallback 가정. API가 있으면 mock URL만 바꾸면 됨)**

`tests/clients/test_kwater_client.py`:
```python
import json
from pathlib import Path

import httpx
import pytest
import respx

from water_api_mcp.clients.kwater import KwaterClient


SAMPLE_INDEX = [
    {
        "id": "DS001",
        "title": "한국수자원공사_다목적댐 발전량",
        "description": "다목적댐의 발전량과 수문운영 데이터",
        "category": "수자원",
        "dataset_type": "FILE",
    },
    {
        "id": "DS002",
        "title": "한국수자원공사_지하수 제원정보",
        "description": "지하수 측정망 종합 제원",
        "category": "수자원",
        "dataset_type": "API",
    },
    {
        "id": "DS003",
        "title": "한국수자원공사_정기수질 시험정보",
        "description": "정기수질 시험 결과",
        "category": "수질",
        "dataset_type": "FILE",
    },
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "kwater_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX), encoding="utf-8")
    return p


def test_search_by_query_returns_matching_items(index_path: Path) -> None:
    client = KwaterClient(service_key="k", index_path=index_path)
    results = client.search_datasets(query="댐 발전")
    ids = [r["id"] for r in results]
    assert "DS001" in ids
    assert "DS002" not in ids


def test_search_by_category_filter(index_path: Path) -> None:
    client = KwaterClient(service_key="k", index_path=index_path)
    results = client.search_datasets(query="", category="수질")
    ids = [r["id"] for r in results]
    assert ids == ["DS003"]


def test_search_by_dataset_type_filter(index_path: Path) -> None:
    client = KwaterClient(service_key="k", index_path=index_path)
    results = client.search_datasets(query="", dataset_type="API")
    assert [r["id"] for r in results] == ["DS002"]


@respx.mock
def test_get_dataset_calls_dataset_endpoint(index_path: Path) -> None:
    respx.get("https://opendata.kwater.or.kr/api/dataset/DS002").mock(
        return_value=httpx.Response(200, json={"rows": [{"k": "v"}]})
    )

    client = KwaterClient(service_key="k", index_path=index_path)
    result = client.get_dataset("DS002", params={"foo": "bar"})

    assert result == {"rows": [{"k": "v"}]}
```

- [ ] **Step 2: 테스트 실패 확인**

```powershell
uv run pytest tests/clients/test_kwater_client.py -v
```

기대: `ModuleNotFoundError`로 FAIL.

- [ ] **Step 3: K-water 클라이언트 구현**

`src/water_api_mcp/clients/kwater.py`:
```python
"""K-water 공공데이터 개방포털 클라이언트.

검색: Task 0 결과에 따라 두 가지 경로 중 하나.
  1) 외부 검색 API가 있으면 그것을 호출
  2) 없으면 패키지에 동봉된 정적 인덱스(JSON)에서 로컬 필터링

현재 구현은 (2) 정적 인덱스 fallback 기반. (1)이 가능해지면
`search_datasets` 메서드 본문만 교체.

조회(`get_dataset`)는 데이터셋 ID 기반 단일 GET 호출. 데이터셋마다 호출 URL과
파라미터 구조가 달라서 raw 응답을 그대로 반환한다.
"""
from __future__ import annotations

import json
from importlib.resources import files
from pathlib import Path
from typing import Any, Literal

import httpx

Category = Literal["수자원", "수질", "기타"]
DatasetType = Literal["API", "FILE"]


class KwaterClient:
    BASE_URL = "https://opendata.kwater.or.kr/api"

    def __init__(
        self,
        service_key: str,
        index_path: Path | None = None,
        timeout: float = 10.0,
    ) -> None:
        self.service_key = service_key
        self._client = httpx.Client(timeout=timeout)
        self._index_path = index_path or self._default_index_path()
        self._index_cache: list[dict] | None = None

    @staticmethod
    def _default_index_path() -> Path:
        return Path(str(files("water_api_mcp") / "_data" / "kwater_index.json"))

    def _load_index(self) -> list[dict]:
        if self._index_cache is None:
            self._index_cache = json.loads(
                self._index_path.read_text(encoding="utf-8")
            )
        return self._index_cache

    def search_datasets(
        self,
        query: str,
        category: Category | None = None,
        dataset_type: DatasetType | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        items = self._load_index()
        results = []
        q = query.strip().lower()
        for item in items:
            if category and item.get("category") != category:
                continue
            if dataset_type and item.get("dataset_type") != dataset_type:
                continue
            if q:
                haystack = (
                    item.get("title", "") + " " + item.get("description", "")
                ).lower()
                if q not in haystack:
                    continue
            results.append(item)
            if len(results) >= limit:
                break
        return results

    def get_dataset(self, dataset_id: str, params: dict | None = None) -> dict:
        url = f"{self.BASE_URL}/dataset/{dataset_id}"
        merged_params = {"serviceKey": self.service_key, **(params or {})}
        response = self._client.get(url, params=merged_params)
        response.raise_for_status()
        return response.json()

    def close(self) -> None:
        self._client.close()
```

- [ ] **Step 4: 임시 인덱스 동봉**

`src/water_api_mcp/_data/kwater_index.json` (실제 411건 인덱스는 Task 0/별도 스크래핑 작업에서 채움. 지금은 최소 시드):
```json
[
  {
    "id": "PLACEHOLDER",
    "title": "한국수자원공사_샘플 데이터셋",
    "description": "Task 0 완료 후 411건 메타데이터로 교체",
    "category": "수자원",
    "dataset_type": "FILE"
  }
]
```

`pyproject.toml`에 데이터 파일 포함 설정 추가 (`[tool.hatch.build.targets.wheel]` 아래에):
```toml
[tool.hatch.build.targets.wheel.force-include]
"src/water_api_mcp/_data" = "water_api_mcp/_data"
```

- [ ] **Step 5: 테스트 통과 확인**

```powershell
uv run pytest tests/clients/test_kwater_client.py -v
```

기대: 4건 PASS.

- [ ] **Step 6: 커밋**

```bash
git add src/water_api_mcp/clients/kwater.py src/water_api_mcp/_data/kwater_index.json tests/clients/test_kwater_client.py pyproject.toml
git commit -m "feat: K-water client with local index search and dataset fetch"
```

---

## Task 8: K-water MCP 도구 (2개)

**Files:**
- Create: `src/water_api_mcp/tools/kwater.py`
- Create: `tests/tools/test_kwater_tools.py`

- [ ] **Step 1: 테스트 작성**

`tests/tools/test_kwater_tools.py`:
```python
from unittest.mock import MagicMock

import pytest
from mcp.server.fastmcp import FastMCP

from water_api_mcp.tools.kwater import register_tools


@pytest.fixture
def mcp() -> FastMCP:
    return FastMCP("test")


@pytest.fixture
def fake_client() -> MagicMock:
    client = MagicMock()
    client.search_datasets.return_value = [
        {"id": "DS001", "title": "댐 발전량", "category": "수자원"}
    ]
    client.get_dataset.return_value = {"rows": [{"k": "v"}]}
    return client


def test_register_tools_adds_two_tools(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    names = {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]
    assert names == {"kwater_search_datasets", "kwater_get_dataset"}


async def test_search_forwards_all_params(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    tool = mcp._tool_manager.get_tool("kwater_search_datasets")  # type: ignore[attr-defined]

    result = await tool.fn(
        query="댐", category="수자원", dataset_type="API", limit=5
    )

    fake_client.search_datasets.assert_called_once_with(
        query="댐", category="수자원", dataset_type="API", limit=5
    )
    assert result["source"] == "kwater"
    assert result["data"][0]["id"] == "DS001"


async def test_get_dataset_forwards_id_and_params(
    mcp: FastMCP, fake_client: MagicMock
) -> None:
    register_tools(mcp, fake_client)
    tool = mcp._tool_manager.get_tool("kwater_get_dataset")  # type: ignore[attr-defined]

    result = await tool.fn(dataset_id="DS001", params={"region": "대전"})

    fake_client.get_dataset.assert_called_once_with(
        "DS001", params={"region": "대전"}
    )
    assert result["source"] == "kwater"
    assert result["data"] == {"rows": [{"k": "v"}]}
```

- [ ] **Step 2: 테스트 실패 확인**

```powershell
uv run pytest tests/tools/test_kwater_tools.py -v
```

기대: `ModuleNotFoundError`로 FAIL.

- [ ] **Step 3: 도구 모듈 구현**

`src/water_api_mcp/tools/kwater.py`:
```python
"""K-water MCP 도구 정의 (검색 + 조회 2단계)."""
from __future__ import annotations

from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.kwater import KwaterClient


def register_tools(mcp: FastMCP, client: KwaterClient) -> None:
    @mcp.tool()
    async def kwater_search_datasets(
        query: str,
        category: Literal["수자원", "수질", "기타"] | None = None,
        dataset_type: Literal["API", "FILE"] | None = None,
        limit: int = 20,
    ) -> dict[str, Any]:
        """K-water 공공데이터 411건 메타데이터 검색.

        query에 자연어를 넣고, 필요하면 category/dataset_type으로 좁힌다.
        결과의 `id`를 가지고 `kwater_get_dataset`을 호출해 실제 데이터를 받는다.
        """
        results = client.search_datasets(
            query=query, category=category, dataset_type=dataset_type, limit=limit
        )
        return {"source": "kwater", "data": results}

    @mcp.tool()
    async def kwater_get_dataset(
        dataset_id: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """특정 데이터셋(dataset_id)의 실제 데이터를 조회한다.

        `params`는 데이터셋별로 다르다. `kwater_search_datasets` 결과의 fields
        정보에서 파라미터 이름을 확인.
        """
        raw = client.get_dataset(dataset_id, params=params)
        return {"source": "kwater", "data": raw}
```

- [ ] **Step 4: 테스트 통과 확인**

```powershell
uv run pytest tests/tools/test_kwater_tools.py -v
```

기대: 3건 PASS.

- [ ] **Step 5: 커밋**

```bash
git add src/water_api_mcp/tools/kwater.py tests/tools/test_kwater_tools.py
git commit -m "feat: K-water MCP tools (search + get_dataset)"
```

---

## Task 9: 서버 진입점 + `--site` 라우팅 + graceful degradation

**Files:**
- Modify: `src/water_api_mcp/server.py`
- Create: `tests/test_server_routing.py`

- [ ] **Step 1: 테스트 작성**

`tests/test_server_routing.py`:
```python
import pytest

from water_api_mcp.config import Config
from water_api_mcp.server import build_mcp


def test_all_keys_present_registers_ten_tools() -> None:
    config = Config(
        hrfco_api_key="h",
        gims_api_key="g",
        kwater_api_key="k",
    )
    mcp = build_mcp(config, site="all")
    names = {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]
    assert len(names) == 10
    assert {n for n in names if n.startswith("hrfco_")} == {
        "hrfco_list_stations",
        "hrfco_get_waterlevel",
        "hrfco_get_rainfall",
        "hrfco_get_dam",
        "hrfco_get_weir",
    }


def test_site_hrfco_only_registers_five() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", kwater_api_key="k")
    mcp = build_mcp(config, site="hrfco")
    names = {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]
    assert len(names) == 5
    assert all(n.startswith("hrfco_") for n in names)


def test_missing_gims_key_skips_gims_tools(
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = Config(hrfco_api_key="h", gims_api_key=None, kwater_api_key="k")
    mcp = build_mcp(config, site="all")
    names = {t.name for t in mcp._tool_manager.list_tools()}  # type: ignore[attr-defined]
    assert not any(n.startswith("gims_") for n in names)
    stderr = capsys.readouterr().err
    assert "GIMS_API_KEY" in stderr


def test_unknown_site_raises() -> None:
    config = Config(hrfco_api_key="h", gims_api_key="g", kwater_api_key="k")
    with pytest.raises(ValueError, match="unknown site"):
        build_mcp(config, site="bogus")
```

- [ ] **Step 2: 테스트 실패 확인**

```powershell
uv run pytest tests/test_server_routing.py -v
```

기대: `ImportError`로 FAIL (`build_mcp` 미구현).

- [ ] **Step 3: `server.py` 재작성**

`src/water_api_mcp/server.py`:
```python
"""water-api-mcp 진입점.

`--site` 옵션에 따라 HRFCO/GIMS/K-water 도구를 선택적으로 등록한다. 키가 없는
사이트의 도구는 등록 시점에 자동으로 제외되고 stderr에 비활성 로그가 출력된다.
"""
from __future__ import annotations

import argparse
import sys
from typing import Literal

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.gims import GIMSClient
from water_api_mcp.clients.hrfco import HRFCOClient
from water_api_mcp.clients.kwater import KwaterClient
from water_api_mcp.config import Config
from water_api_mcp.tools import gims as gims_tools
from water_api_mcp.tools import hrfco as hrfco_tools
from water_api_mcp.tools import kwater as kwater_tools

Site = Literal["all", "hrfco", "gims", "kwater"]
_VALID_SITES: set[str] = {"all", "hrfco", "gims", "kwater"}


def build_mcp(config: Config, site: str = "all") -> FastMCP:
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
                "HRFCO_API_KEY missing → 5 HRFCO tools disabled",
                file=sys.stderr,
            )

    if _enabled("gims"):
        if config.gims_api_key:
            gims_tools.register_tools(
                mcp, GIMSClient(service_key=config.gims_api_key)
            )
        else:
            print(
                "GIMS_API_KEY missing → 3 GIMS tools disabled",
                file=sys.stderr,
            )

    if _enabled("kwater"):
        if config.kwater_api_key:
            kwater_tools.register_tools(
                mcp, KwaterClient(service_key=config.kwater_api_key)
            )
        else:
            print(
                "KWATER_API_KEY missing → 2 K-water tools disabled",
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
    mcp.run()


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: 테스트 통과 확인 + 기존 스모크 테스트 확인**

```powershell
uv run pytest -v
```

기대: 모든 테스트(약 20+건) PASS.

- [ ] **Step 5: 커밋**

```bash
git add src/water_api_mcp/server.py tests/test_server_routing.py
git commit -m "feat: server entry point with --site routing and graceful degradation"
```

---

## Task 10: README 문서화

**Files:**
- Create: `README.md`

- [ ] **Step 1: README 작성**

`README.md`:
````markdown
# water-api-mcp

한국 물 관련 정부 API(한강홍수통제소·국가지하수정보센터·K-water 공공데이터 개방포털)를 MCP로 묶어 Claude 같은 LLM이 도구로 호출할 수 있게 해주는 Python 패키지.

## 지원 사이트 (Phase 1)

| 사이트 | 운영 | 도구 수 |
|---|---|---|
| 한강홍수통제소 (HRFCO) | 환경부 | 5 |
| 국가지하수정보센터 (GIMS) | 환경부/K-water | 3 |
| K-water 공공데이터 개방포털 | K-water | 2 (검색 + 조회) |

총 10개 도구. WAMIS는 HRFCO에 통합되어 자동 커버.

## 사전 준비 — API 키 발급

### HRFCO
1. <https://www.hrfco.go.kr/web/openapiPage/intro.do> 접속
2. 회원가입 후 인증키 신청 → 즉시 발급

### GIMS
1. <https://www.gims.go.kr/apiIntro.do> 접속
2. 활용신청서 작성 → 1~3영업일 승인 후 키 발급

### K-water 공공데이터 개방포털
1. <https://opendata.kwater.or.kr/main.do> 접속
2. 회원가입 후 키 신청 (인증 방식은 사이트 안내에 따름)

## 설치

```bash
uv tool install water-api-mcp
```

또는 즉시 실행:
```bash
uvx water-api-mcp --help
```

## Claude Desktop 설정

`claude_desktop_config.json`에 추가:
```json
{
  "mcpServers": {
    "water-api": {
      "command": "uvx",
      "args": ["water-api-mcp"],
      "env": {
        "HRFCO_API_KEY": "발급키",
        "GIMS_API_KEY": "발급키",
        "KWATER_API_KEY": "발급키"
      }
    }
  }
}
```

## 사용 모드

```
water-api-mcp                # 통합 (모든 사이트 도구)
water-api-mcp --site all     # 통합 (명시적)
water-api-mcp --site hrfco   # HRFCO 도구만 (5개)
water-api-mcp --site gims    # GIMS 도구만 (3개)
water-api-mcp --site kwater  # K-water 도구만 (2개)
```

키가 없는 사이트의 도구는 자동으로 비활성화된다.

## 도구 목록

### HRFCO (한강홍수통제소)
- `hrfco_list_stations(type)` — 관측소 메타데이터 목록
- `hrfco_get_waterlevel(station_code, start, end, interval, limit)` — 수위·유량 시계열
- `hrfco_get_rainfall(station_code, start, end, interval, limit)` — 강수량 시계열
- `hrfco_get_dam(dam_code, start, end, interval, limit)` — 댐 저수위·유입·방류
- `hrfco_get_weir(weir_code, start, end, interval, limit)` — 보 상·하류 수위·유량

### GIMS (국가지하수정보센터)
- `gims_list_stations(region)` — 지하수 관측망 목록
- `gims_get_groundwater_level(station_code, start, end, limit)` — 지하수위 시계열
- `gims_get_water_quality(station_code, year)` — 지하수 수질

### K-water 공공데이터 개방포털
- `kwater_search_datasets(query, category, dataset_type, limit)` — 411건 데이터셋 검색
- `kwater_get_dataset(dataset_id, params)` — 특정 데이터셋 조회

## 개발

```bash
uv sync --extra dev
uv run pytest -v
```

## 로드맵 (Phase 2)

공공데이터포털(data.go.kr) 경유로 다음 5개 사이트 추가 예정: 물환경정보시스템·하수도정보시스템·RIMGIS·국가가뭄정보포털·국가상수도정보시스템.

## 라이선스

MIT
````

- [ ] **Step 2: 커밋**

```bash
git add README.md
git commit -m "docs: add README with installation, configuration, and tool reference"
```

---

## Task 11: 통합 점검 (수동, 실제 키 필요)

이 단계는 자동화되지 않은 사용자 검증. 모든 키가 발급된 뒤 진행.

**Files:**
- 변경 없음. 결과만 확인.

- [ ] **Step 1: 패키지 로컬 설치 후 도구 노출 확인**

```powershell
$env:HRFCO_API_KEY = "실제 키"
$env:GIMS_API_KEY = "실제 키"
$env:KWATER_API_KEY = "실제 키"

uv run water-api-mcp --site all
```

별도 터미널에서 MCP Inspector(`npx @modelcontextprotocol/inspector uvx water-api-mcp`)로 접속해 10개 도구가 모두 보이는지 확인.

- [ ] **Step 2: 대표 도구 1개씩 실제 호출**

MCP Inspector의 Tools 탭에서:
- `hrfco_list_stations` with `type="waterlevel"` → 비어 있지 않은 응답
- `gims_list_stations` → 비어 있지 않은 응답
- `kwater_search_datasets` with `query="댐"` → 1건 이상의 dataset

- [ ] **Step 3: 키 누락 시나리오 확인**

```powershell
Remove-Item env:GIMS_API_KEY
uv run water-api-mcp --site all
```

stderr에 `GIMS_API_KEY missing → 3 GIMS tools disabled` 출력 + MCP Inspector에서 GIMS 도구 3개가 사라진 것 확인.

- [ ] **Step 4: spec 12번 성공 기준 모두 체크**

[spec](../specs/2026-05-15-water-api-mcp-design.md)의 12번 섹션을 열고 1~8번 항목을 모두 ✓ 처리.

- [ ] **Step 5: 최종 커밋 (있다면)**

수동 점검 중 발견된 미세 조정사항을 반영 후:
```bash
git add -A
git commit -m "chore: phase 1 manual verification adjustments"
```

---

## Plan Self-Review

작성 후 자가 점검 결과:

**1. Spec coverage**:
- §2 범위 → Task 0(사전 확인), 1~9(Phase 1 구현). Phase 2는 본 계획 밖이므로 별도 계획.
- §3 기술 스택 → Task 1 pyproject에 모두 반영.
- §4 아키텍처 → Task 1(디렉토리), 9(라우팅), 4·6·8(prefix 네이밍).
- §5 도구 정의 → Task 4(HRFCO 5), 6(GIMS 3), 8(K-water 2).
- §6 환경 설정 → Task 2(Config), 9(graceful degradation).
- §7 에러/캐싱 → Task 4·6·8에 `truncated`/`source`, Task 3·5·7에 `raise_for_status`. 캐싱은 비목표.
- §8 통합 MCP → Task 9 `build_mcp(site="all")`.
- §9 Phase 2 → 본 계획 밖, 별도 plan 필요.
- §10 사전 확인 → Task 0.
- §11 비목표 → 시각화·정규화·자동 키 발급 등 모두 미구현(의도된 누락).
- §12 성공 기준 → Task 11 체크리스트로 매핑.

**2. Placeholder scan**: "TBD"/"TODO"/"implement later" 없음. K-water 인덱스 시드(Task 7 Step 4)는 placeholder가 아니라 명시적으로 "실제 411건은 사전 확인 단계에서 채움" 안내.

**3. Type consistency**: `register_tools(mcp, client)` 시그니처는 Task 4/6/8 모두 동일. `build_mcp(config, site)`는 Task 9 정의·테스트·main 진입점에서 일관. `_shape_timeseries`/`_shape_list` 두 헬퍼는 각각 자기 모듈 안에서만 사용되어 이름 충돌 없음.

---

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-05-15-water-api-mcp-phase1.md`. Two execution options:

**1. Subagent-Driven (recommended)** — Task별로 새 subagent를 띄워서 작업하고, 그 사이에 리뷰. 빠른 반복.

**2. Inline Execution** — 현재 세션에서 그대로 실행. 체크포인트마다 사용자 검토.

어떤 방식으로 진행할까요?
