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
        "description": "표준강수지수(SPI) 기반 가뭄 분석 정보. 지역·연도별 SPI 값.",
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
    assert DroughtClient.BASE_URL == "https://apis.data.go.kr"
    assert DroughtClient.KEY_PARAM_NAME == "serviceKey"  # inherited from base


@respx.mock
def test_drought_get_dataset_uses_serviceKey(index_path: Path) -> None:
    route = respx.get("https://apis.data.go.kr/openapi/drought/spi/list").mock(
        return_value=httpx.Response(200, json={"items": [{"k": "v"}]})
    )

    client = DroughtClient(auth_key="data-key", index_path=index_path)
    result = client.get_dataset("spi_index")

    assert result == {"items": [{"k": "v"}]}
    query = route.calls[0].request.url.query.decode()
    assert "serviceKey=data-key" in query


def test_drought_search_by_query(index_path: Path) -> None:
    client = DroughtClient(auth_key="k", index_path=index_path)
    results = client.search_datasets(query="SPI")
    assert results[0]["id"] == "spi_index"


@respx.mock
def test_drought_get_dataset_raises_on_401(index_path: Path) -> None:
    respx.get("https://apis.data.go.kr/openapi/drought/spi/list").mock(
        return_value=httpx.Response(401)
    )
    client = DroughtClient(auth_key="bad", index_path=index_path)
    with pytest.raises(httpx.HTTPStatusError):
        client.get_dataset("spi_index")
