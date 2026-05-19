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
        "description": "전국 시군구별 하수도 보급률 통계 (한국환경공단)",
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
    assert SewageClient.BASE_URL == "https://apis.data.go.kr"
    assert SewageClient.KEY_PARAM_NAME == "serviceKey"


@respx.mock
def test_sewage_get_dataset_uses_serviceKey(index_path: Path) -> None:
    route = respx.get("https://apis.data.go.kr/openapi/sewage/coverage").mock(
        return_value=httpx.Response(200, json={"items": [{"k": "v"}]})
    )

    client = SewageClient(auth_key="data-key", index_path=index_path)
    result = client.get_dataset("sewage_coverage", params={"year": "2024"})

    assert result == {"items": [{"k": "v"}]}
    query = route.calls[0].request.url.query.decode()
    assert "serviceKey=data-key" in query


def test_sewage_search_by_query(index_path: Path) -> None:
    client = SewageClient(auth_key="k", index_path=index_path)
    results = client.search_datasets(query="보급률")
    assert results[0]["id"] == "sewage_coverage"


@respx.mock
def test_sewage_get_dataset_raises_on_401(index_path: Path) -> None:
    respx.get("https://apis.data.go.kr/openapi/sewage/coverage").mock(
        return_value=httpx.Response(401)
    )
    client = SewageClient(auth_key="bad", index_path=index_path)
    with pytest.raises(httpx.HTTPStatusError):
        client.get_dataset("sewage_coverage")
