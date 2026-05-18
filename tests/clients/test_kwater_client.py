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
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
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


def test_search_limit_applies(index_path: Path) -> None:
    client = KwaterClient(service_key="k", index_path=index_path)
    results = client.search_datasets(query="", limit=2)
    assert len(results) == 2


def test_search_empty_query_returns_all(index_path: Path) -> None:
    client = KwaterClient(service_key="k", index_path=index_path)
    results = client.search_datasets(query="")
    assert len(results) == 3


@respx.mock
def test_get_dataset_calls_dataset_endpoint(index_path: Path) -> None:
    respx.get("https://opendata.kwater.or.kr/api/dataset/DS002").mock(
        return_value=httpx.Response(200, json={"rows": [{"k": "v"}]})
    )

    client = KwaterClient(service_key="k", index_path=index_path)
    result = client.get_dataset("DS002", params={"foo": "bar"})

    assert result == {"rows": [{"k": "v"}]}


@respx.mock
def test_get_dataset_includes_service_key_in_query(index_path: Path) -> None:
    route = respx.get("https://opendata.kwater.or.kr/api/dataset/DS002").mock(
        return_value=httpx.Response(200, json={})
    )

    client = KwaterClient(service_key="my-key", index_path=index_path)
    client.get_dataset("DS002", params={"foo": "bar"})

    query = route.calls[0].request.url.query.decode()
    assert "serviceKey=my-key" in query
    assert "foo=bar" in query


@respx.mock
def test_get_dataset_upstream_error_raises(index_path: Path) -> None:
    respx.get("https://opendata.kwater.or.kr/api/dataset/DS999").mock(
        return_value=httpx.Response(500)
    )

    client = KwaterClient(service_key="k", index_path=index_path)
    with pytest.raises(httpx.HTTPStatusError):
        client.get_dataset("DS999")


@respx.mock
def test_get_dataset_invalid_key_raises(index_path: Path) -> None:
    respx.get("https://opendata.kwater.or.kr/api/dataset/DS001").mock(
        return_value=httpx.Response(401)
    )

    client = KwaterClient(service_key="bad", index_path=index_path)
    with pytest.raises(httpx.HTTPStatusError):
        client.get_dataset("DS001")


@respx.mock
def test_context_manager_closes_underlying_client(index_path: Path) -> None:
    respx.get("https://opendata.kwater.or.kr/api/dataset/DS001").mock(
        return_value=httpx.Response(200, json={})
    )

    with KwaterClient(service_key="k", index_path=index_path) as client:
        client.get_dataset("DS001")

    assert client._client.is_closed


def test_default_index_path_uses_packaged_data() -> None:
    """When `index_path` is not supplied, the client must locate the packaged
    seed file (`src/water_api_mcp/_data/kwater_index.json`)."""
    client = KwaterClient(service_key="k")
    # Should not raise. The packaged seed file is an empty array.
    results = client.search_datasets(query="")
    assert isinstance(results, list)


def test_search_multi_token_query_uses_all_tokens(index_path: Path) -> None:
    """Multi-token query: all tokens must appear in the haystack."""
    client = KwaterClient(service_key="k", index_path=index_path)

    # Both "다목적댐" and "발전" appear in DS001's title.
    results = client.search_datasets(query="다목적댐 발전")
    assert [r["id"] for r in results] == ["DS001"]

    # "발전" appears only in DS001; "수질" appears only in DS003. No item has both.
    results = client.search_datasets(query="발전 수질")
    assert results == []


def test_search_combined_category_and_query(index_path: Path) -> None:
    client = KwaterClient(service_key="k", index_path=index_path)

    # category="수자원" filters to DS001 + DS002; query="발전" further filters to DS001.
    results = client.search_datasets(query="발전", category="수자원")
    assert [r["id"] for r in results] == ["DS001"]
