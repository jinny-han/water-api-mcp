"""HRFCO Phase 1 종합 검증 스크립트.

클라이언트 5종 + MCP 도구 5종 + 다양한 시나리오(interval, truncation)를 한 번에
호출해 응답 스키마와 도구 envelope(source/truncated/data/last_timestamp)이
실제와 일치하는지 확인한다.

사용법 (PowerShell):
    python -m uv run python scripts/verify_hrfco_full.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta

# PowerShell의 기본 cp949가 일부 유니코드(em-dash 등)를 처리 못 하는 경우 대비
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
except Exception:
    pass

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.hrfco import HRFCOClient
from water_api_mcp.config import Config
from water_api_mcp.tools.hrfco import register_tools


def _print_header(title: str) -> None:
    print(f"\n{'=' * 70}\n[{title}]\n{'-' * 70}")


def _print_short_dict(d: dict, max_len: int = 600) -> None:
    text = json.dumps(d, ensure_ascii=False, indent=2)
    if len(text) > max_len:
        text = text[:max_len] + " ... (잘림)"
    print(text)


def _now_window(hours: int = 6) -> tuple[str, str]:
    now = datetime.now()
    return (
        (now - timedelta(hours=hours)).strftime("%Y%m%d%H%M"),
        now.strftime("%Y%m%d%H%M"),
    )


# 각 station 종류별 코드 필드명 (실제 응답에서 확인됨)
CODE_FIELDS = {
    "waterlevel": "wlobscd",
    "rainfall": "rfobscd",
    "dam": "dmobscd",
    "bo": "boobscd",
}


def _first_station_code(stations: dict, station_type: str) -> str | None:
    items = stations.get("content") or []
    if not items:
        return None
    first = items[0]
    if not isinstance(first, dict):
        return None
    # 알려진 필드명 우선
    preferred = CODE_FIELDS.get(station_type)
    if preferred and preferred in first:
        return str(first[preferred])
    # 폴백: 코드처럼 보이는 필드 찾기
    for key, val in first.items():
        if "cd" in key.lower() and isinstance(val, str) and val.strip():
            return val
    return None


def verify_client_layer(client: HRFCOClient) -> dict[str, dict]:
    """클라이언트 layer 5종 호출, 결과 dict로 반환 (station 코드 추출에 사용)."""
    summary: dict[str, dict] = {}

    for station_type in ("waterlevel", "rainfall", "dam", "bo"):
        _print_header(f"클라이언트: list_stations({station_type})")
        try:
            resp = client.list_stations(station_type)
            top_keys = list(resp.keys())
            items = resp.get("content") or []
            print(f"최상위 키: {top_keys}")
            print(f"항목 수: {len(items)}")
            if items and isinstance(items[0], dict):
                print(f"첫 항목 필드: {list(items[0].keys())}")
                print("첫 항목 (요약):")
                _print_short_dict(items[0])
            else:
                print("(항목이 비어있거나 dict가 아님)")
            summary[station_type] = resp
        except Exception as e:
            print(f"❌ 실패: {type(e).__name__}: {e}")
            summary[station_type] = {}

    # 시계열 4종 호출 (각 type의 첫 관측소 코드 사용)
    start, end = _now_window(hours=6)
    for station_type, stations in summary.items():
        code = _first_station_code(stations, station_type)
        _print_header(
            f"클라이언트: get_timeseries({station_type}, code={code}, 최근 6h, 1H)"
        )
        if not code:
            print("(관측소 코드 추출 실패, 건너뜀)")
            continue
        try:
            resp = client.get_timeseries(
                type_=station_type, station_code=code, start=start, end=end, interval="1H"
            )
            items = resp.get("content") or []
            print(f"항목 수: {len(items)}")
            if items and isinstance(items[0], dict):
                print(f"첫 항목 필드: {list(items[0].keys())}")
                print("첫 2개 항목:")
                _print_short_dict(items[:2])
        except Exception as e:
            print(f"❌ 실패: {type(e).__name__}: {e}")

    return summary


def verify_tool_layer(client: HRFCOClient, summary: dict[str, dict]) -> None:
    """MCP 도구 layer 5종을 등록한 뒤 .fn 직접 호출. envelope 검증."""
    mcp = FastMCP("verify")
    register_tools(mcp, client)
    tool = lambda name: mcp._tool_manager.get_tool(name).fn  # type: ignore[attr-defined]

    _print_header("도구: hrfco_list_stations(station_type='dam')")
    result = tool("hrfco_list_stations")(station_type="dam")
    print(f"envelope 키: {list(result.keys())}")
    print(f"source: {result.get('source')!r}")
    data = result.get("data") or []
    print(f"unwrapped data 길이: {len(data)} (content 키가 제거되어 list로 펼쳐졌는지 확인)")

    start, end = _now_window(hours=24)
    code = _first_station_code(summary.get("waterlevel", {}), "waterlevel")

    if code:
        _print_header(
            f"도구: hrfco_get_waterlevel(code={code}, last 24h, 1H, limit=5)"
        )
        result = tool("hrfco_get_waterlevel")(
            station_code=code, start=start, end=end, interval="1H", limit=5
        )
        print(f"envelope: {list(result.keys())}")
        print(f"source: {result.get('source')}")
        print(f"truncated: {result.get('truncated')}")
        print(f"data 길이: {len(result.get('data') or [])}")
        print(f"last_timestamp: {result.get('last_timestamp')!r}")
        if result.get("data"):
            print("첫 데이터 항목:")
            _print_short_dict(result["data"][0])

        # limit이 충분히 큰 경우 (truncated=False 확인)
        _print_header(
            f"도구: hrfco_get_waterlevel(같은 인자, limit=1000) - 자르지 않음 케이스"
        )
        result = tool("hrfco_get_waterlevel")(
            station_code=code, start=start, end=end, interval="1H", limit=1000
        )
        print(f"truncated: {result.get('truncated')}")
        print(f"data 길이: {len(result.get('data') or [])}")
        print(f"last_timestamp: {result.get('last_timestamp')!r}  (None이어야 함)")

    # rainfall, dam, bo도 같은 패턴으로 1회씩
    for type_name, tool_name, code_field in (
        ("rainfall", "hrfco_get_rainfall", "rfobscd"),
        ("dam", "hrfco_get_dam", "damcd"),
        ("bo", "hrfco_get_weir", "bocd"),
    ):
        code = _first_station_code(summary.get(type_name, {}), type_name)
        _print_header(f"도구: {tool_name}(code={code}, last 24h, 1H, limit=3)")
        if not code:
            print("(코드 없음, 건너뜀)")
            continue
        try:
            # tool 시그니처는 station_code/dam_code/weir_code로 다름
            kwargs = {"start": start, "end": end, "interval": "1H", "limit": 3}
            if tool_name == "hrfco_get_dam":
                kwargs["dam_code"] = code
            elif tool_name == "hrfco_get_weir":
                kwargs["weir_code"] = code
            else:
                kwargs["station_code"] = code
            result = tool(tool_name)(**kwargs)
            print(f"source: {result.get('source')}")
            print(f"truncated: {result.get('truncated')}")
            print(f"data 길이: {len(result.get('data') or [])}")
            print(f"last_timestamp: {result.get('last_timestamp')!r}")
            if result.get("data"):
                print("첫 데이터 항목:")
                _print_short_dict(result["data"][0])
        except Exception as e:
            print(f"❌ 실패: {type(e).__name__}: {e}")


def main() -> int:
    config = Config.from_env()
    if not config.hrfco_api_key:
        print("ERROR: HRFCO_API_KEY가 비어 있습니다.", file=sys.stderr)
        return 1

    client = HRFCOClient(service_key=config.hrfco_api_key)
    try:
        summary = verify_client_layer(client)
        verify_tool_layer(client, summary)
    finally:
        client.close()

    print(f"\n{'=' * 70}\n검증 완료.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
