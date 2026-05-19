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
        "description": "K-water 운영 광역상수도 법정 수질검사 결과 (data.go.kr 15090339)",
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
    assert WaterworksClient.BASE_URL == "https://apis.data.go.kr"
    assert WaterworksClient.KEY_PARAM_NAME == "serviceKey"


@respx.mock
def test_waterworks_get_dataset_uses_serviceKey(index_path: Path) -> None:
    route = respx.get("https://apis.data.go.kr/openapi/waterworks/quality").mock(
        return_value=httpx.Response(200, json={"items": [{"k": "v"}]})
    )

    client = WaterworksClient(auth_key="data-key", index_path=index_path)
    result = client.get_dataset("tapwater_quality")

    assert result == {"items": [{"k": "v"}]}
    query = route.calls[0].request.url.query.decode()
    assert "serviceKey=data-key" in query


def test_waterworks_search_by_query(index_path: Path) -> None:
    client = WaterworksClient(auth_key="k", index_path=index_path)
    results = client.search_datasets(query="수질")
    assert results[0]["id"] == "tapwater_quality"


@respx.mock
def test_waterworks_get_dataset_raises_on_401(index_path: Path) -> None:
    respx.get("https://apis.data.go.kr/openapi/waterworks/quality").mock(
        return_value=httpx.Response(401)
    )
    client = WaterworksClient(auth_key="bad", index_path=index_path)
    with pytest.raises(httpx.HTTPStatusError):
        client.get_dataset("tapwater_quality")
