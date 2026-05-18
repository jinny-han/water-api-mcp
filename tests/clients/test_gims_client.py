import httpx
import pytest
import respx
from water_api_mcp.clients.gims import GIMSClient


BASE = "https://www.gims.go.kr/api"  # Task 0 확인 후 spec에서 확정한 값으로 교체


@respx.mock
def test_list_stations_returns_raw_json() -> None:
    respx.get(f"{BASE}/stations").mock(
        return_value=httpx.Response(
            200, json={"items": [{"code": "GW001", "name": "서울 1호"}]}
        )
    )

    client = GIMSClient(service_key="k")
    result = client.list_stations()

    assert result == {"items": [{"code": "GW001", "name": "서울 1호"}]}


@respx.mock
def test_list_stations_passes_region_filter() -> None:
    route = respx.get(f"{BASE}/stations").mock(
        return_value=httpx.Response(200, json={"items": []})
    )

    client = GIMSClient(service_key="k")
    client.list_stations(region="대전")

    assert route.called
    request = route.calls[0].request
    query = request.url.query.decode()
    assert "region=" in query
    # encoded form of "대전"
    assert "%EB%8C%80%EC%A0%84" in query or "대전" in query


@respx.mock
def test_get_groundwater_level_calls_endpoint_with_params() -> None:
    route = respx.get(f"{BASE}/groundwater-level").mock(
        return_value=httpx.Response(200, json={"items": []})
    )

    client = GIMSClient(service_key="k")
    client.get_groundwater_level("GW001", "20260101", "20260102")

    assert route.called
    request = route.calls[0].request
    query = request.url.query.decode()
    assert "GW001" in query
    assert "20260101" in query
    assert "20260102" in query


@respx.mock
def test_get_water_quality_calls_endpoint_with_year() -> None:
    route = respx.get(f"{BASE}/water-quality").mock(
        return_value=httpx.Response(200, json={"items": []})
    )

    client = GIMSClient(service_key="k")
    client.get_water_quality("GW001", "2026")

    assert route.called
    query = route.calls[0].request.url.query.decode()
    assert "GW001" in query
    assert "2026" in query


@respx.mock
def test_upstream_error_raises_httpx_error() -> None:
    respx.get(f"{BASE}/stations").mock(return_value=httpx.Response(503))
    client = GIMSClient(service_key="k")
    with pytest.raises(httpx.HTTPStatusError):
        client.list_stations()


@respx.mock
def test_invalid_key_raises_httpx_error() -> None:
    respx.get(f"{BASE}/stations").mock(return_value=httpx.Response(401))
    client = GIMSClient(service_key="bad")
    with pytest.raises(httpx.HTTPStatusError):
        client.list_stations()


@respx.mock
def test_context_manager_closes_underlying_client() -> None:
    respx.get(f"{BASE}/stations").mock(
        return_value=httpx.Response(200, json={"items": []})
    )

    with GIMSClient(service_key="k") as client:
        client.list_stations()

    assert client._client.is_closed


@respx.mock
def test_service_key_is_included_in_query() -> None:
    route = respx.get(f"{BASE}/stations").mock(
        return_value=httpx.Response(200, json={"items": []})
    )

    client = GIMSClient(service_key="k")
    client.list_stations()

    query = route.calls[0].request.url.query.decode()
    assert "serviceKey=k" in query
