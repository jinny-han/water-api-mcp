"""HRFCO 키로 실제 API를 한 번씩 호출해 응답 스키마를 확인하는 스크립트.

사용법 (PowerShell):
    $env:HRFCO_API_KEY = "발급키"
    python -m uv run python scripts/verify_hrfco.py

세 가지를 한 번씩 호출하고 응답의 최상위 키와 첫 항목을 출력한다.
출력을 그대로 복사해서 보고하면 코드의 가정과 실제가 일치하는지 판단할 수 있다.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta

from water_api_mcp.clients.hrfco import HRFCOClient
from water_api_mcp.config import Config


def _dump(label: str, payload: dict) -> None:
    print(f"\n{'=' * 60}")
    print(f"[{label}]")
    print(f"최상위 키: {list(payload.keys())}")
    # 컨텐츠 일부 미리보기
    content = payload.get("content")
    if isinstance(content, list) and content:
        first = content[0]
        print(f"항목 개수: {len(content)}")
        print(f"첫 항목 키: {list(first.keys()) if isinstance(first, dict) else type(first).__name__}")
        print(f"첫 항목 내용:")
        print(json.dumps(first, ensure_ascii=False, indent=2))
    else:
        # content가 없거나 비어 있으면 응답 전체 일부 출력
        print("content 키가 없거나 비어 있음. 응답 일부:")
        print(json.dumps(payload, ensure_ascii=False, indent=2)[:1500])


def main() -> int:
    # Config.from_env()를 거치면 .env 파일이 자동으로 로드된다 (cwd 기준).
    config = Config.from_env()
    if not config.hrfco_api_key:
        print(
            "ERROR: HRFCO_API_KEY가 비어 있습니다. .env 파일 또는 환경변수에 설정해 주세요.",
            file=sys.stderr,
        )
        return 1

    client = HRFCOClient(service_key=config.hrfco_api_key)

    # 1. 관측소 목록 (수위)
    try:
        stations = client.list_stations("waterlevel")
        _dump("1. list_stations(waterlevel)", stations)
    except Exception as e:
        print(f"\n[1. list_stations] 실패: {type(e).__name__}: {e}")
        client.close()
        return 1

    # 첫 관측소 코드 자동 추출
    content = stations.get("content")
    if not (isinstance(content, list) and content):
        print("\n관측소 목록이 비어 있어 시계열 호출을 건너뜁니다.")
        client.close()
        return 0

    first = content[0]
    if not isinstance(first, dict):
        print(f"\n첫 항목이 dict가 아님: {type(first).__name__}. 시계열 호출 건너뜀.")
        client.close()
        return 0

    # 관측소 코드 필드 후보 (실제 필드명을 모르므로 여러 개 시도)
    code_field_candidates = ["wlobscd", "obscd", "stationCode", "code", "stnCd"]
    station_code = None
    for cand in code_field_candidates:
        if cand in first:
            station_code = first[cand]
            print(f"\n→ 시계열 호출에 사용할 코드: {cand} = {station_code!r}")
            break

    if not station_code:
        print(f"\n관측소 코드 필드를 찾지 못했습니다. 첫 항목 키: {list(first.keys())}")
        print("시계열 호출은 건너뜁니다.")
        client.close()
        return 0

    # 2. 수위 시계열 (최근 6시간)
    now = datetime.now()
    end = now.strftime("%Y%m%d%H%M")
    start = (now - timedelta(hours=6)).strftime("%Y%m%d%H%M")
    try:
        wl = client.get_timeseries(
            type_="waterlevel",
            station_code=str(station_code),
            start=start,
            end=end,
            interval="1H",
        )
        _dump(f"2. get_timeseries(waterlevel, {station_code}, last 6h)", wl)
    except Exception as e:
        print(f"\n[2. get_timeseries] 실패: {type(e).__name__}: {e}")

    # 3. 강수량 관측소 1건 (스키마가 다를 수 있는지 확인)
    try:
        rain_stations = client.list_stations("rainfall")
        _dump("3. list_stations(rainfall)", rain_stations)
    except Exception as e:
        print(f"\n[3. list_stations(rainfall)] 실패: {type(e).__name__}: {e}")

    client.close()
    print(f"\n{'=' * 60}")
    print("완료. 위 출력을 복사해서 보고해 주세요.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
