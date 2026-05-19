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


@respx.mock
def test_kwater_get_dataset_raises_on_401(index_path: Path) -> None:
    respx.get(
        "https://opendata.kwater.or.kr/openapi-data/service/pubd/dam/list"
    ).mock(return_value=httpx.Response(401))
    client = KwaterClient(auth_key="bad-key", index_path=index_path)
    with pytest.raises(httpx.HTTPStatusError):
        client.get_dataset("multipurpose_dam_power")
