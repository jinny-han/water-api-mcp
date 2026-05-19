import json
from pathlib import Path

import httpx
import pytest
import respx

from water_api_mcp.clients.gims import GIMSClient


SAMPLE_INDEX = [
    {
        "id": "groundwater_level",
        "title": "국가지하수 관측망 시간별 수위",
        "description": "전국 관측망의 시간별 지하수위 측정자료",
        "category": "지하수",
        "endpoint_path": "/api/groundwater/level",
        "required_params": ["station_code"],
        "optional_params": ["start", "end"],
    },
    {
        "id": "well_info",
        "title": "국가지하수 측정망 관정 제원",
        "description": "허가공·신고공·기타공 관정의 위치 구조 장비 시공이력",
        "category": "지하수",
        "endpoint_path": "/api/groundwater/wellInfo",
        "required_params": [],
        "optional_params": ["region"],
    },
]


@pytest.fixture
def index_path(tmp_path: Path) -> Path:
    p = tmp_path / "gims_index.json"
    p.write_text(json.dumps(SAMPLE_INDEX, ensure_ascii=False), encoding="utf-8")
    return p


def test_gims_class_attributes_set() -> None:
    assert GIMSClient.BASE_URL == "https://www.gims.go.kr"
    assert GIMSClient.KEY_PARAM_NAME == "KEY"


@respx.mock
def test_gims_get_dataset_uses_KEY_param(index_path: Path) -> None:
    route = respx.get("https://www.gims.go.kr/api/groundwater/level").mock(
        return_value=httpx.Response(200, json={"items": []})
    )

    client = GIMSClient(auth_key="my-gims-key", index_path=index_path)
    client.get_dataset("groundwater_level", params={"station_code": "GW001"})

    query = route.calls[0].request.url.query.decode()
    assert "KEY=my-gims-key" in query
    assert "station_code=GW001" in query


def test_gims_search_by_query(index_path: Path) -> None:
    client = GIMSClient(auth_key="k", index_path=index_path)
    results = client.search_datasets(query="관정")
    assert [r["id"] for r in results] == ["well_info"]


@respx.mock
def test_gims_get_dataset_raises_on_401(index_path: Path) -> None:
    """GIMS의 KEY 파라미터 경로에서도 표준 raise_for_status가 작동한다."""
    respx.get("https://www.gims.go.kr/api/groundwater/level").mock(
        return_value=httpx.Response(401)
    )
    client = GIMSClient(auth_key="bad-key", index_path=index_path)
    with pytest.raises(httpx.HTTPStatusError):
        client.get_dataset("groundwater_level")
