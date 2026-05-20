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


def test_get_dataset_rejects_auth_key_in_params(index_path: Path) -> None:
    """클라이언트가 주입하는 auth key를 호출자가 params에도 넣으면 거부."""
    client = _SampleClient(auth_key="k", index_path=index_path)
    with pytest.raises(ValueError, match="serviceKey"):
        client.get_dataset("DS001", params={"serviceKey": "different-key"})


def test_default_index_path_resolves_when_subclass_overrides(
    tmp_path: Path,
) -> None:
    """서브클래스가 _default_index_path를 override하면 index_path 생략 가능."""
    index_file = tmp_path / "subclass_index.json"
    index_file.write_text(
        json.dumps([{"id": "X", "title": "x", "description": "x",
                     "category": "x", "endpoint_path": "/x"}],
                    ensure_ascii=False),
        encoding="utf-8",
    )

    class _OverridingClient(_SampleClient):
        @classmethod
        def _default_index_path(cls):
            return index_file

    client = _OverridingClient(auth_key="k")  # index_path 생략
    results = client.search_datasets(query="")
    assert [r["id"] for r in results] == ["X"]


def test_load_index_raises_runtime_error_on_missing_file(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist.json"
    client = _SampleClient(auth_key="k", index_path=missing)
    with pytest.raises(RuntimeError, match="데이터셋 인덱스 파일을 찾을 수 없"):
        client.search_datasets(query="anything")


def test_load_index_raises_runtime_error_on_malformed_json(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("not valid json {{", encoding="utf-8")
    client = _SampleClient(auth_key="k", index_path=bad)
    with pytest.raises(RuntimeError, match="JSON 파싱 실패"):
        client.search_datasets(query="anything")


# === 검색 범위 확장 회귀 (보강 후): title+description 외에도 keywords +
# operations[].operation_name + operations[].response_params_ko 까지 검색 ===

ENRICHED_INDEX = [
    {
        # 실제 사례: 15089952 한국수자원공사_상수도시설정보 — title/description엔
        # "수원시설"/"제원"이 없지만 operation_name·response_params_ko엔 있다.
        # 사용자 자연어 검색이 이 데이터셋을 찾도록 해야 한다.
        "id": "15089952",
        "title": "한국수자원공사_상수도시설정보",
        "description": "지방·광역수도사업자의 시설정보 조회.",
        "category": "환경기상",
        "keywords": "상수도,수도시설,취수정수",
        "operations": [
            {
                "operation_name": "지방/광역 수도사업자가 운영하는 취수시설정보 조회",
                "response_params_ko": (
                    '"결과코드","수도사업자","취수장명","취수장주소",'
                    '"대표수계","취수원형태","시설용량"'
                ),
            },
        ],
        "endpoint_path": "/B500001/fcltySvc/getItkFclty",
    },
    {
        # 노이즈 데이터셋 — title/desc/keywords/operations 어디에도 "취수" 없음.
        # 토큰 AND 조건이 False positive 안 만드는지 확인.
        "id": "NOISE",
        "title": "전혀 다른 데이터셋",
        "description": "관계 없는 설명",
        "category": "기타",
        "keywords": "noise",
        "operations": [
            {"operation_name": "그냥 조회", "response_params_ko": '"필드"'}
        ],
        "endpoint_path": "/noise",
    },
]


@pytest.fixture
def enriched_index_path(tmp_path: Path) -> Path:
    p = tmp_path / "enriched_index.json"
    p.write_text(json.dumps(ENRICHED_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


def test_search_matches_token_in_operation_name(enriched_index_path: Path) -> None:
    """'취수시설' — title/desc에 없지만 operation_name에 있다."""
    client = _SampleClient(auth_key="k", index_path=enriched_index_path)
    results = client.search_datasets(query="취수시설")
    assert [r["id"] for r in results] == ["15089952"]


def test_search_matches_token_in_response_params_ko(
    enriched_index_path: Path,
) -> None:
    """'시설용량' — response_params_ko에만 등장. 사용자가 응답 필드 이름으로 검색."""
    client = _SampleClient(auth_key="k", index_path=enriched_index_path)
    results = client.search_datasets(query="시설용량")
    assert [r["id"] for r in results] == ["15089952"]


def test_search_matches_token_in_keywords(enriched_index_path: Path) -> None:
    """'취수정수' — keywords에만 등장."""
    client = _SampleClient(auth_key="k", index_path=enriched_index_path)
    results = client.search_datasets(query="취수정수")
    assert [r["id"] for r in results] == ["15089952"]


def test_search_multi_token_and_across_fields(enriched_index_path: Path) -> None:
    """'상수도' (title/keywords) + '취수장명' (response_params_ko) AND."""
    client = _SampleClient(auth_key="k", index_path=enriched_index_path)
    results = client.search_datasets(query="상수도 취수장명")
    assert [r["id"] for r in results] == ["15089952"]


def test_search_no_false_positive_on_unrelated_tokens(
    enriched_index_path: Path,
) -> None:
    """매치되는 entry 없는 검색어는 빈 결과."""
    client = _SampleClient(auth_key="k", index_path=enriched_index_path)
    results = client.search_datasets(query="존재하지않는단어")
    assert results == []


# === multi-operation 데이터셋: get_dataset(operation=...) 으로 호출할
# operation(=endpoint)을 선택 ===

MULTIOP_INDEX = [
    {
        # 실제 15089952 상수도시설정보처럼 한 데이터셋에 endpoint가 여럿.
        "id": "MULTI",
        "title": "상수도시설정보",
        "description": "취수·정수·가압 시설 제원",
        "category": "수도",
        "endpoint_path": "/api/getItk",  # 대표값(첫 operation = 취수)
        "operations": [
            {"operation_name": "취수시설정보 조회", "endpoint_path": "/api/getItk"},
            {"operation_name": "정수시설정보 조회", "endpoint_path": "/api/getCwp"},
            {"operation_name": "가압시설정보 조회", "endpoint_path": "/api/getPress"},
        ],
    },
    {
        # operation은 있지만 endpoint가 비어있는(메타데이터 누락) 케이스.
        "id": "NOEP",
        "title": "엔드포인트 없는 기능 데이터셋",
        "description": "x",
        "category": "x",
        "endpoint_path": "/api/main",
        "operations": [
            {"operation_name": "엔드포인트 미등록 기능", "endpoint_path": ""},
        ],
    },
]


@pytest.fixture
def multiop_index_path(tmp_path: Path) -> Path:
    p = tmp_path / "multiop_index.json"
    p.write_text(json.dumps(MULTIOP_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


@respx.mock
def test_get_dataset_default_uses_entry_endpoint(multiop_index_path: Path) -> None:
    """operation 미지정이면 기존처럼 대표 endpoint(취수)를 호출한다 (하위호환)."""
    route = respx.get("https://example.go.kr/api/getItk").mock(
        return_value=httpx.Response(200, json={"items": ["취수"]})
    )
    client = _SampleClient(auth_key="k", index_path=multiop_index_path)
    result = client.get_dataset("MULTI")
    assert result == {"items": ["취수"]}
    assert route.called


@respx.mock
def test_get_dataset_operation_selects_endpoint(multiop_index_path: Path) -> None:
    """operation 이름(부분 매칭)으로 정수·가압 endpoint를 골라 호출한다."""
    respx.get("https://example.go.kr/api/getCwp").mock(
        return_value=httpx.Response(200, json={"items": ["정수"]})
    )
    respx.get("https://example.go.kr/api/getPress").mock(
        return_value=httpx.Response(200, json={"items": ["가압"]})
    )
    client = _SampleClient(auth_key="k", index_path=multiop_index_path)
    assert client.get_dataset("MULTI", operation="정수") == {"items": ["정수"]}
    assert client.get_dataset("MULTI", operation="가압") == {"items": ["가압"]}


def test_get_dataset_unknown_operation_lists_available(
    multiop_index_path: Path,
) -> None:
    """없는 operation을 주면 사용 가능한 operation 이름을 안내하며 실패한다."""
    client = _SampleClient(auth_key="k", index_path=multiop_index_path)
    with pytest.raises(ValueError, match="취수시설정보 조회"):
        client.get_dataset("MULTI", operation="없는기능")


def test_get_dataset_ambiguous_operation_raises(multiop_index_path: Path) -> None:
    """여러 operation에 매칭되는 모호한 검색어는 거부한다."""
    client = _SampleClient(auth_key="k", index_path=multiop_index_path)
    with pytest.raises(ValueError, match="모호|ambiguous"):
        client.get_dataset("MULTI", operation="시설")  # 취수·정수·가압 모두 포함


def test_get_dataset_operation_without_endpoint_raises(
    multiop_index_path: Path,
) -> None:
    """선택한 operation의 endpoint가 비어있으면 명확히 거부한다."""
    client = _SampleClient(auth_key="k", index_path=multiop_index_path)
    with pytest.raises(ValueError, match="endpoint"):
        client.get_dataset("NOEP", operation="엔드포인트 미등록")


# === 403/401(미신청) 시 활용신청 링크 안내 ===

APPLY_INDEX = [
    {
        "id": "AUTH",
        "title": "활용신청 필요 데이터셋",
        "description": "d",
        "category": "c",
        "endpoint_path": "/api/auth/list",
        "apply_url": "https://www.data.go.kr/data/15133574/openapi.do",
    },
    {
        # apply_url 없는 데이터셋 — 링크 없이 안내 메시지만 떠야 한다.
        "id": "NOURL",
        "title": "apply_url 없는 데이터셋",
        "description": "d",
        "category": "c",
        "endpoint_path": "/api/nourl/list",
    },
]


@pytest.fixture
def apply_index_path(tmp_path: Path) -> Path:
    p = tmp_path / "apply_index.json"
    p.write_text(json.dumps(APPLY_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


@respx.mock
def test_get_dataset_403_raises_with_apply_url(apply_index_path: Path) -> None:
    """403이면 활용신청 안내 + apply_url을 담은 PermissionError를 던진다."""
    respx.get("https://example.go.kr/api/auth/list").mock(
        return_value=httpx.Response(403)
    )
    client = _SampleClient(auth_key="k", index_path=apply_index_path)
    with pytest.raises(PermissionError, match="활용신청") as exc:
        client.get_dataset("AUTH")
    assert "data.go.kr/data/15133574" in str(exc.value)


@respx.mock
def test_get_dataset_401_raises_with_apply_url(apply_index_path: Path) -> None:
    """401도 동일하게 활용신청 안내로 변환한다."""
    respx.get("https://example.go.kr/api/auth/list").mock(
        return_value=httpx.Response(401)
    )
    client = _SampleClient(auth_key="k", index_path=apply_index_path)
    with pytest.raises(PermissionError, match="활용신청"):
        client.get_dataset("AUTH")


@respx.mock
def test_get_dataset_403_without_apply_url(apply_index_path: Path) -> None:
    """apply_url이 없으면 링크 없이 안내 메시지만 (URL 미포함)."""
    respx.get("https://example.go.kr/api/nourl/list").mock(
        return_value=httpx.Response(403)
    )
    client = _SampleClient(auth_key="k", index_path=apply_index_path)
    with pytest.raises(PermissionError, match="활용신청") as exc:
        client.get_dataset("NOURL")
    assert "http" not in str(exc.value)


@respx.mock
def test_get_dataset_403_hints_propagation_delay(apply_index_path: Path) -> None:
    """403 메시지에 '승인 직후 전파 지연 → 잠시 후 재시도' 힌트가 포함된다."""
    respx.get("https://example.go.kr/api/auth/list").mock(
        return_value=httpx.Response(403)
    )
    client = _SampleClient(auth_key="k", index_path=apply_index_path)
    with pytest.raises(PermissionError, match="잠시 후"):
        client.get_dataset("AUTH")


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


def test_browse_mode_summary_is_description_prefix(enriched_index_path: Path) -> None:
    """슬림 summary가 description 앞부분과 일치 (Task1 코드리뷰 보강)."""
    client = _SampleClient(auth_key="k", index_path=enriched_index_path)
    results = client.search_datasets(query="")
    entry = next(r for r in results if r["id"] == "15089952")
    assert entry["summary"] == "지방·광역수도사업자의 시설정보 조회."


@pytest.mark.parametrize("client_cls,expected_filename", [
    ("water_api_mcp.clients.gims.GIMSClient", "gims_index.json"),
    ("water_api_mcp.clients.kwater.KwaterClient", "kwater_index.json"),
    ("water_api_mcp.clients.nier.NierClient", "nier_index.json"),
    ("water_api_mcp.clients.drought.DroughtClient", "drought_index.json"),
    ("water_api_mcp.clients.sewage.SewageClient", "sewage_index.json"),
    ("water_api_mcp.clients.waterworks.WaterworksClient", "waterworks_index.json"),
])
def test_slug_convention_resolves_index_path_for_real_clients(
    client_cls: str, expected_filename: str
) -> None:
    """`_default_index_path`의 slug 규약이 6개 실제 클래스에 모두 일관되게 작동."""
    import importlib
    module_name, class_name = client_cls.rsplit(".", 1)
    cls = getattr(importlib.import_module(module_name), class_name)
    path = cls._default_index_path()
    assert str(path).endswith(expected_filename), (
        f"{class_name}._default_index_path() returned {path}, "
        f"expected to end with {expected_filename}"
    )
