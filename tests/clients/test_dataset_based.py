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
