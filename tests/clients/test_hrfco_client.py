import httpx
import pytest
import respx
from water_api_mcp.clients.hrfco import HRFCOClient


BASE = "https://api.hrfco.go.kr"


@respx.mock
def test_list_stations_calls_info_endpoint() -> None:
    respx.get(f"{BASE}/test-key/waterlevel/info.json").mock(
        return_value=httpx.Response(
            200,
            json={"content": [{"wlobscd": "1018640", "obsnm": "한강대교"}]},
        )
    )

    client = HRFCOClient(service_key="test-key")
    result = client.list_stations("waterlevel")

    assert result == {"content": [{"wlobscd": "1018640", "obsnm": "한강대교"}]}


@respx.mock
def test_get_timeseries_builds_correct_url() -> None:
    url = f"{BASE}/test-key/waterlevel/list/1H/1018640/202601010000/202601020000.json"
    respx.get(url).mock(
        return_value=httpx.Response(
            200,
            json={"content": [{"ymdhm": "202601010000", "wl": "1.23"}]},
        )
    )

    client = HRFCOClient(service_key="test-key")
    result = client.get_timeseries(
        type_="waterlevel",
        station_code="1018640",
        start="202601010000",
        end="202601020000",
        interval="1H",
    )

    assert result["content"][0]["wl"] == "1.23"


@respx.mock
def test_upstream_error_raises_httpx_error() -> None:
    respx.get(f"{BASE}/test-key/waterlevel/info.json").mock(
        return_value=httpx.Response(500, text="server error")
    )

    client = HRFCOClient(service_key="test-key")
    with pytest.raises(httpx.HTTPStatusError):
        client.list_stations("waterlevel")


@respx.mock
def test_invalid_key_raises_httpx_error() -> None:
    respx.get(f"{BASE}/bad-key/waterlevel/info.json").mock(
        return_value=httpx.Response(401)
    )

    client = HRFCOClient(service_key="bad-key")
    with pytest.raises(httpx.HTTPStatusError):
        client.list_stations("waterlevel")


@respx.mock
def test_context_manager_closes_underlying_client() -> None:
    respx.get(f"{BASE}/test-key/waterlevel/info.json").mock(
        return_value=httpx.Response(200, json={"content": []})
    )

    with HRFCOClient(service_key="test-key") as client:
        client.list_stations("waterlevel")

    # After __exit__, the underlying httpx.Client should be closed.
    assert client._client.is_closed


# ---- 홍수예보발령 (fldfct) ---------------------------------------------------


@respx.mock
def test_get_floodforecast_without_edt_uses_default_url() -> None:
    respx.get(f"{BASE}/test-key/fldfct/list.json").mock(
        return_value=httpx.Response(
            200,
            json={
                "content": [
                    {"ANCDT": "202605181200", "OBSNM": "한강대교", "KIND": "주의보"}
                ]
            },
        )
    )

    client = HRFCOClient(service_key="test-key")
    result = client.get_floodforecast()

    assert result["content"][0]["KIND"] == "주의보"


@respx.mock
def test_get_floodforecast_with_edt_includes_date_in_path() -> None:
    respx.get(f"{BASE}/test-key/fldfct/list/20260518.json").mock(
        return_value=httpx.Response(200, json={"content": []})
    )

    client = HRFCOClient(service_key="test-key")
    result = client.get_floodforecast(edt="20260518")

    assert result == {"content": []}


@respx.mock
def test_get_floodforecast_upstream_error_raises() -> None:
    respx.get(f"{BASE}/test-key/fldfct/list.json").mock(
        return_value=httpx.Response(500)
    )

    client = HRFCOClient(service_key="test-key")
    with pytest.raises(httpx.HTTPStatusError):
        client.get_floodforecast()
