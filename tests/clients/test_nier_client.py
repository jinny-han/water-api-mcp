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
    assert NierClient.BASE_URL == "https://apis.data.go.kr"
    # KEY_PARAM_NAME comes from base default ("serviceKey")
    assert NierClient.KEY_PARAM_NAME == "serviceKey"


@respx.mock
def test_nier_get_dataset_uses_serviceKey(index_path: Path) -> None:
    route = respx.get("https://apis.data.go.kr/B500001/waterQualityNet/list").mock(
        return_value=httpx.Response(200, json={"items": [{"k": "v"}]})
    )

    client = NierClient(auth_key="data-go-kr-key", index_path=index_path)
    result = client.get_dataset("water_quality_network", params={"region": "대전"})

    assert result == {"items": [{"k": "v"}]}
    query = route.calls[0].request.url.query.decode()
    assert "serviceKey=data-go-kr-key" in query


def test_nier_search_by_query(index_path: Path) -> None:
    client = NierClient(auth_key="k", index_path=index_path)
    results = client.search_datasets(query="수질")
    assert results[0]["id"] == "water_quality_network"


@respx.mock
def test_nier_get_dataset_raises_on_401(index_path: Path) -> None:
    respx.get("https://apis.data.go.kr/B500001/waterQualityNet/list").mock(
        return_value=httpx.Response(401)
    )
    client = NierClient(auth_key="bad", index_path=index_path)
    with pytest.raises(httpx.HTTPStatusError):
        client.get_dataset("water_quality_network")
