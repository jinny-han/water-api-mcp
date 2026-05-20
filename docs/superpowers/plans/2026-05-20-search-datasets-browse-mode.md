# search_datasets Browse Mode Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make `search_datasets` return a slim full-site catalog when `query` is empty, so the LLM can survey every dataset (and what each returns) at once instead of guessing keywords.

**Architecture:** `search_datasets` branches on whether `query` has tokens. Empty → browse mode: every entry mapped to a slim view (id, title, summary, category, operations[name+returns], apply_url), no limit by default. Non-empty → existing detailed keyword search. A static helper extracts Korean return-field names from `response_params_ko`, dropping common pagination/result-code metadata.

**Tech Stack:** Python 3.11+, pytest, respx (existing test deps). No new dependencies.

---

## File Structure

- `src/water_api_mcp/clients/_dataset_based.py` — add `_META_FIELDS`, `_extract_return_fields`, `_to_slim_entry`; branch `search_datasets`. Change `limit` default `20` → `None`.
- `src/water_api_mcp/tools/_dataset_tools.py` — change `_search_datasets` `limit` default to `None`; update `search_description` to document browse mode.
- `tests/clients/test_dataset_based.py` — slim helper + browse/detail branch tests.
- `tests/tools/test_kwater_tools.py` — browse envelope + description test.

---

## Task 1: Slim-view helpers

**Files:**
- Modify: `src/water_api_mcp/clients/_dataset_based.py` (add `import re`; add `_META_FIELDS`, `_extract_return_fields`, `_to_slim_entry`)
- Test: `tests/clients/test_dataset_based.py`

- [ ] **Step 1: Write the failing tests**

Add to `tests/clients/test_dataset_based.py` (after the existing imports, the file already imports `DatasetBasedClient`):

```python
def test_extract_return_fields_strips_meta_and_quotes() -> None:
    raw = '"결과코드","결과메시지","한 페이지 결과 수","페이지번호","전체 결과 수","처리시설코드","처리시설"'
    fields = DatasetBasedClient._extract_return_fields(raw)
    assert fields == ["처리시설코드", "처리시설"]


def test_extract_return_fields_empty_input() -> None:
    assert DatasetBasedClient._extract_return_fields("") == []
    assert DatasetBasedClient._extract_return_fields(None) == []


def test_to_slim_entry_shape() -> None:
    item = {
        "id": "X",
        "title": "T",
        "description": "가" * 200,
        "category": "C",
        "apply_url": "U",
        "operations": [
            {
                "operation_name": "op1",
                "response_params_ko": '"결과코드","유입수BOD","방류량"',
                "request_params_ko": '"인증키"',
                "request_params_en": "serviceKey",
            }
        ],
    }
    slim = DatasetBasedClient._to_slim_entry(item)
    assert slim["id"] == "X"
    assert slim["title"] == "T"
    assert slim["category"] == "C"
    assert slim["apply_url"] == "U"
    assert slim["operations"] == [{"name": "op1", "returns": "유입수BOD, 방류량"}]
    # summary trimmed from the 200-char description
    assert len(slim["summary"]) <= 100
    # heavy request/response raw fields excluded entirely
    assert "request_params_en" not in str(slim)
    assert "response_params_ko" not in str(slim)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m uv run pytest tests/clients/test_dataset_based.py -k "extract_return_fields or to_slim_entry" -v`
Expected: FAIL with `AttributeError: ... has no attribute '_extract_return_fields'`

- [ ] **Step 3: Implement the helpers**

In `src/water_api_mcp/clients/_dataset_based.py`, add `import re` to the import block (alongside `import json`):

```python
import json
import re
import threading
```

Then add this class-level constant and two static/class methods to `DatasetBasedClient` (place them just above `search_datasets`):

```python
    # response_params_ko에 공통으로 들어가는 페이지네이션·결과코드 메타 필드.
    # 슬림 뷰의 returns에서 노이즈로 제거한다.
    _META_FIELDS: frozenset[str] = frozenset({
        "결과코드", "결과메시지", "한 페이지 결과 수", "페이지번호",
        "전체 결과 수", "데이터 총 개수", "데이터 순번",
    })

    @classmethod
    def _extract_return_fields(cls, response_params_ko: str | None) -> list[str]:
        """response_params_ko('"필드1","필드2",...')에서 한글 필드명만 뽑고
        공통 메타 필드는 제거한다."""
        names = re.findall(r'"([^"]*)"', response_params_ko or "")
        return [n.strip() for n in names if n.strip() and n.strip() not in cls._META_FIELDS]

    @classmethod
    def _to_slim_entry(cls, item: dict[str, Any]) -> dict[str, Any]:
        """전체 훑기 모드용 슬림 뷰. 데이터셋이 '무엇을 반환하는지'를 압축한다."""
        ops: list[dict[str, str]] = []
        for op in item.get("operations", []) or []:
            fields = cls._extract_return_fields(op.get("response_params_ko", ""))
            ops.append({
                "name": op.get("operation_name", ""),
                "returns": ", ".join(fields),
            })
        description = item.get("description", "") or ""
        return {
            "id": item.get("id", ""),
            "title": item.get("title", ""),
            "summary": description[:100],
            "category": item.get("category", ""),
            "operations": ops,
            "apply_url": item.get("apply_url", ""),
        }
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m uv run pytest tests/clients/test_dataset_based.py -k "extract_return_fields or to_slim_entry" -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/water_api_mcp/clients/_dataset_based.py tests/clients/test_dataset_based.py
git commit -m "feat(search): add slim-view helpers for browse mode"
```

---

## Task 2: Branch search_datasets into browse / detail modes

**Files:**
- Modify: `src/water_api_mcp/clients/_dataset_based.py` (`search_datasets` body + signature `limit=20` → `limit=None`)
- Test: `tests/clients/test_dataset_based.py`

- [ ] **Step 1: Write the failing tests**

Add to `tests/clients/test_dataset_based.py`. These reuse the existing `enriched_index_path` fixture (ENRICHED_INDEX has 2 entries: `15089952` category `환경기상`, `NOISE` category `기타`; both have an `operations` list with `operation_name` + `response_params_ko`):

```python
def test_browse_mode_returns_slim_entries(enriched_index_path: Path) -> None:
    """빈 검색은 슬림 형태(operations에 name+returns, 원본 필드 없음)를 반환."""
    client = _SampleClient(auth_key="k", index_path=enriched_index_path)
    results = client.search_datasets(query="")
    assert results, "browse mode should return entries"
    for r in results:
        for op in r["operations"]:
            assert set(op.keys()) == {"name", "returns"}
        assert "summary" in r


def test_browse_mode_returns_all_entries_no_limit(enriched_index_path: Path) -> None:
    """빈 검색은 limit 없이 전체를 반환 (ENRICHED_INDEX 2건)."""
    client = _SampleClient(auth_key="k", index_path=enriched_index_path)
    results = client.search_datasets(query="")
    assert len(results) == 2


def test_browse_mode_respects_explicit_limit(enriched_index_path: Path) -> None:
    """빈 검색이라도 limit을 명시하면 존중한다."""
    client = _SampleClient(auth_key="k", index_path=enriched_index_path)
    results = client.search_datasets(query="", limit=1)
    assert len(results) == 1


def test_browse_mode_applies_category_filter(enriched_index_path: Path) -> None:
    client = _SampleClient(auth_key="k", index_path=enriched_index_path)
    results = client.search_datasets(query="", category="기타")
    assert [r["id"] for r in results] == ["NOISE"]


def test_keyword_mode_returns_detail_entries(enriched_index_path: Path) -> None:
    """키워드 검색은 기존 상세 형태(원본 operations 필드 유지)를 반환."""
    client = _SampleClient(auth_key="k", index_path=enriched_index_path)
    results = client.search_datasets(query="취수시설")
    assert [r["id"] for r in results] == ["15089952"]
    # 상세 모드는 원본 operation dict (response_params_ko 보존)
    assert "response_params_ko" in results[0]["operations"][0]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m uv run pytest tests/clients/test_dataset_based.py -k "browse_mode or keyword_mode" -v`
Expected: FAIL — `test_browse_mode_returns_slim_entries` fails because current code returns full entries (op keys include `response_params_ko`), and `test_browse_mode_returns_all_entries_no_limit` fails because the current default `limit=20` still returns 2 here but the slim shape assertion fails first.

- [ ] **Step 3: Rewrite `search_datasets`**

Replace the existing `search_datasets` method in `src/water_api_mcp/clients/_dataset_based.py` with:

```python
    def search_datasets(
        self,
        query: str,
        category: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """데이터셋 카탈로그를 검색/탐색한다.

        - query 비었으면(공백 포함): 전체 훑기 모드 — 사이트 전체를 슬림 뷰로
          반환(기본 limit 없음).
        - query에 키워드가 있으면: 토큰 AND 검색 — 매칭 데이터셋을 상세(원본)
          형태로 반환(기본 limit 20).
        - limit을 명시하면 두 모드 모두 그 값으로 자른다.
        """
        items = self._load_index()
        tokens = query.strip().lower().split()
        browse_mode = not tokens
        effective_limit = limit if limit is not None else (None if browse_mode else 20)

        results: list[dict[str, Any]] = []
        for item in items:
            if category and item.get("category") != category:
                continue
            if tokens:
                haystack = self._build_search_haystack(item)
                if not all(t in haystack for t in tokens):
                    continue
            results.append(self._to_slim_entry(item) if browse_mode else item)
            if effective_limit is not None and len(results) >= effective_limit:
                break
        return results
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m uv run pytest tests/clients/test_dataset_based.py -v`
Expected: PASS (all dataset_based tests, including the existing `test_search_datasets_*` which check by `id` and still hold — slim entries keep `id`)

- [ ] **Step 5: Commit**

```bash
git add src/water_api_mcp/clients/_dataset_based.py tests/clients/test_dataset_based.py
git commit -m "feat(search): browse mode on empty query (slim full-site catalog)"
```

---

## Task 3: Tool layer — limit default + browse-mode description

**Files:**
- Modify: `src/water_api_mcp/tools/_dataset_tools.py` (`_search_datasets` `limit` default → `None`; `search_description` text)
- Test: `tests/tools/test_kwater_tools.py`

- [ ] **Step 1: Write the failing tests**

Add to `tests/tools/test_kwater_tools.py`. Note the existing `SAMPLE_INDEX` in that file has a single entry `dam_power` with no `operations` key, so browse mode yields one slim entry with `operations == []`:

```python
def test_search_tool_browse_mode_returns_envelope(
    mcp: FastMCP, client: KwaterClient
) -> None:
    """빈 검색이 도구 envelope로 슬림 목록을 반환한다."""
    register_tools(mcp, client)
    fn = _get_tool_fn(mcp, "kwater_search_datasets")
    result = fn(query="")
    assert result["source"] == "kwater"
    assert isinstance(result["data"], list)
    assert result["data"][0]["id"] == "dam_power"
    assert "summary" in result["data"][0]


async def test_search_description_documents_browse_mode(
    mcp: FastMCP, client: KwaterClient
) -> None:
    register_tools(mcp, client)
    tools = await mcp.list_tools()
    search_tool = next(t for t in tools if t.name == "kwater_search_datasets")
    assert 'query=""' in search_tool.description
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m uv run pytest tests/tools/test_kwater_tools.py -k "browse_mode or documents_browse" -v`
Expected: FAIL — `test_search_description_documents_browse_mode` fails (description lacks `query=""`). `test_search_tool_browse_mode_returns_envelope` may already pass if Task 2 is merged, but keep it as a guard.

- [ ] **Step 3: Update the tool**

In `src/water_api_mcp/tools/_dataset_tools.py`, change the `_search_datasets` signature default from `limit: int = 20` to `limit: int | None = None`:

```python
    @mcp.tool(name=search_name, description=search_description)
    def _search_datasets(
        query: str,
        category: str | None = None,
        limit: int | None = None,
    ) -> dict[str, Any]:
        results = client.search_datasets(
            query=query, category=category, limit=limit
        )
        return {"source": source, "data": results}
```

Then replace the `search_description` assignment with:

```python
    search_description = (
        f"{site_description_ko}의 데이터셋을 검색/탐색한다.\n\n"
        '먼저 query를 비워(query="") 전체 목록을 훑어보라. 각 데이터셋의 제목·\n'
        "요약과 함께 어떤 조회 기능(operations)이 있고 무슨 필드를 반환하는지\n"
        "(returns)가 슬림하게 나오므로, 원하는 데이터가 어디 있는지 빠짐없이\n"
        "파악할 수 있다. 후보를 찾으면 키워드로 검색해 상세(요청 파라미터 등)를\n"
        f"확인하거나, 바로 `{get_name}`(dataset_id, operation)으로 호출한다.\n\n"
        '  - query="": 사이트 전체를 슬림 목록으로 (탐색용, 기본 전체 반환)\n'
        '  - query="키워드": 매칭 데이터셋을 상세 형태로 (확인용)\n\n'
        "검색 팁: 데이터는 공공기관 공식 용어로 등록되어 있다. 키워드 검색이\n"
        "0건이면 일상어를 공식 용어로 바꾸거나 토큰을 줄여 재시도하라.\n"
        "  예) 수원시설 → 취수시설 / 취수장,  수돗물 → 상수도,\n"
        "      제원 → 시설정보 / 시설용량,  보(洑) → 수문\n\n"
        "Args:\n"
        "    query: 검색어. 빈 문자열이면 전체 슬림 목록(전체 훑기).\n"
        "    category: 카테고리 필터 (사이트별로 다름).\n"
        "    limit: 반환 최대 수. 미지정 시 전체 훑기는 무제한, 키워드는 20.\n"
    )
```

- [ ] **Step 4: Run the full suite to verify pass + no regression**

Run: `python -m uv run pytest -q`
Expected: PASS (all tests; the existing `test_search_tool_description_guides_synonym_retry` still holds because the synonym example block with "재시도" and "취수시설" is retained)

- [ ] **Step 5: Commit**

```bash
git add src/water_api_mcp/tools/_dataset_tools.py tests/tools/test_kwater_tools.py
git commit -m "feat(search): document browse mode in tool, default limit to None"
```

---

## Task 4: End-to-end verification on the real index

**Files:**
- None (verification only)

- [ ] **Step 1: Confirm browse mode surfaces the previously-missed dataset**

Run:
```bash
python -m uv run python -c "
import sys, os; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from dotenv import load_dotenv; load_dotenv()
from water_api_mcp.clients.sewage import SewageClient
c = SewageClient(auth_key=os.environ['DATA_GO_KR_API_KEY'])
rows = c.search_datasets(query='')
print('browse rows:', len(rows))
hit = next((r for r in rows if r['id']=='15099046'), None)
print('15099046 operations:', hit['operations'] if hit else 'MISSING')
"
```
Expected: `browse rows: 76` and the `15099046` operations list shows the `하수도 처리시설 정보 조회 서비스` op with `returns` listing fields (no 결과코드/페이지번호). This proves the LLM can now see, in one survey, what each dataset returns.

- [ ] **Step 2: Confirm keyword mode still returns detail**

Run:
```bash
python -m uv run python -c "
import sys, os; sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from dotenv import load_dotenv; load_dotenv()
from water_api_mcp.clients.kwater import KwaterClient
c = KwaterClient(auth_key=os.environ['DATA_GO_KR_API_KEY'])
rows = c.search_datasets(query='취수시설')
print('keyword rows:', len(rows))
print('has response_params_ko:', 'response_params_ko' in rows[0]['operations'][0])
"
```
Expected: `keyword rows: 1` and `has response_params_ko: True` (detail mode preserved).

---

## Self-Review Notes

- **Spec coverage:** §1 동작 분기 → Task 2. §2 슬림 스키마 → Task 1 + Task 2. §3 슬림 변환 로직 (summary 100자, returns 메타 제외) → Task 1. §4 도구 description → Task 3. 테스트 계획 → Tasks 1–3. All covered.
- **No placeholders:** every step has concrete code/commands.
- **Type consistency:** `_to_slim_entry` / `_extract_return_fields` / `_META_FIELDS` names used identically across Tasks 1–2; `limit: int | None` consistent across client (Task 2) and tool (Task 3).
