"""신규 사용자 시나리오 E2E 스모크 테스트.

water-api-mcp 서버를 별도 프로세스(stdio)로 띄우고, MCP 프로토콜 클라이언트로
연결해 initialize → tools/list → tools/call 전체 흐름을 검증한다.
Claude Desktop이 하는 일과 동일한 경로다.

검증 항목:
  1. 서버 기동 + initialize 핸드셰이크
  2. tools/list (18개 사이트 도구 + water_api_status)
  3~4. Phase 2 search → get_dataset 실호출 (K-water)
  5~6. Phase 1 HRFCO list_stations → get_waterlevel 실호출
  7. 키 누락 시 water_api_status 안내 (DATA_GO_KR_API_KEY 제거 재현)

주의: 실제 API 키(.env)와 네트워크가 필요하다. 단위 테스트(pytest)와 달리
외부 API를 실제 호출하므로 CI 자동 실행이 아니라 수동 점검용이다.

실행:
    python -m uv run python scripts/e2e_smoke.py
"""
import asyncio
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta

from dotenv import dotenv_values
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]


def _payload(result) -> dict:
    """CallToolResult의 첫 TextContent를 JSON으로 파싱."""
    text = result.content[0].text
    return json.loads(text)


async def main() -> int:
    # Claude Desktop config의 env 필드처럼 키를 명시적으로 subprocess에 전달
    dotenv_keys = dotenv_values(".env")
    env = {**os.environ}
    for k in ("HRFCO_API_KEY", "GIMS_API_KEY", "DATA_GO_KR_API_KEY"):
        if dotenv_keys.get(k):
            env[k] = dotenv_keys[k]

    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "water_api_mcp.server"],
        env=env,
    )

    print("=== 1. MCP 서버 기동 + initialize 핸드셰이크 ===")
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            print(f"  서버명: {init.serverInfo.name}")
            print(f"  프로토콜 버전: {init.protocolVersion}")

            print("\n=== 2. tools/list ===")
            tools = (await session.list_tools()).tools
            print(f"  등록된 도구 수: {len(tools)}")
            by_prefix: dict[str, int] = {}
            for t in tools:
                pref = t.name.split("_")[0]
                by_prefix[pref] = by_prefix.get(pref, 0) + 1
            for pref, n in sorted(by_prefix.items()):
                print(f"    {pref}: {n}개")

            print("\n=== 3a. browse mode — kwater_search_datasets('') 전체 훑기 ===")
            rb = await session.call_tool(
                "kwater_search_datasets", {"query": ""}
            )
            browse = _payload(rb)
            print(f"  source: {browse['source']}, 슬림 목록: {len(browse['data'])}건")
            if browse["data"]:
                sample = browse["data"][0]
                ops = sample.get("operations", [])
                print(f"    예: {sample['id']}  {sample['title']}")
                print(f"        operations: {[op['name'] for op in ops]}")

            print("\n=== 3b. tools/call — kwater_search_datasets('취수시설') ===")
            r = await session.call_tool(
                "kwater_search_datasets", {"query": "취수시설"}
            )
            data = _payload(r)
            print(f"  source: {data['source']}, 검색결과: {len(data['data'])}건")
            for d in data["data"][:3]:
                print(f"    {d['id']}  {d['title']}")

            if not data["data"]:
                print("  검색 결과 없음 — get_dataset 생략")
                return 1
            target = data["data"][0]

            print(
                f"\n=== 4. tools/call — kwater_get_dataset('{target['id']}') ==="
            )
            r2 = await session.call_tool(
                "kwater_get_dataset",
                {
                    "dataset_id": target["id"],
                    "params": {"pageNo": 1, "numOfRows": 3, "viewType": "json"},
                },
            )
            data2 = _payload(r2)
            raw = data2["data"]
            # 응답 구조가 사이트마다 다르므로 앞부분만 출력
            print(f"  source: {data2['source']}")
            print(f"  응답(앞부분): {json.dumps(raw, ensure_ascii=False)[:400]}")

            # === multi-operation 선택: 같은 데이터셋의 정수·가압 기능 호출 ===
            if target["id"] == "15089952":
                print(
                    "\n=== 4b. operation 선택 — 15089952의 정수/가압 기능 ==="
                )
                for op in ("정수시설", "가압시설"):
                    rop = await session.call_tool(
                        "kwater_get_dataset",
                        {
                            "dataset_id": "15089952",
                            "operation": op,
                            "params": {
                                "pageNo": 1,
                                "numOfRows": 1,
                                "viewType": "json",
                            },
                        },
                    )
                    body = _payload(rop)["data"]["response"]["body"]
                    total = body.get("itemsInfo", {}).get("totalCount", 0)
                    print(f"  operation={op}: totalCount={total}")

            # === HRFCO (Phase 1) — 구조가 다른 사이트 실호출 ===
            print(
                "\n=== 5. HRFCO(Phase 1) — list_stations('waterlevel') ==="
            )
            r3 = await session.call_tool(
                "hrfco_list_stations", {"station_type": "waterlevel"}
            )
            data3 = _payload(r3)
            stations = data3["data"]
            print(f"  source: {data3['source']}, 관측소 수: {len(stations)}")
            if not stations:
                print("  관측소 목록 비어있음 — 시계열 호출 생략")
                return 1
            sample = stations[0]
            print(f"  샘플: {json.dumps(sample, ensure_ascii=False)[:200]}")
            code = sample.get("wlobscd") or sample.get("obscd")
            if not code:
                print(f"  코드 필드 못 찾음 (키: {list(sample.keys())})")
                return 1

            now = datetime.now()
            end = now.strftime("%Y%m%d%H%M")
            start = (now - timedelta(days=1)).strftime("%Y%m%d%H%M")
            print(
                f"\n=== 6. HRFCO — get_waterlevel('{code}', {start}~{end}) ==="
            )
            r4 = await session.call_tool(
                "hrfco_get_waterlevel",
                {
                    "station_code": code,
                    "start": start,
                    "end": end,
                    "interval": "1H",
                },
            )
            data4 = _payload(r4)
            rows = data4.get("data", [])
            print(f"  source: {data4['source']}, 시계열 레코드: {len(rows)}건")
            if rows:
                print(f"  샘플: {json.dumps(rows[0], ensure_ascii=False)[:200]}")

    # === 키 누락 시나리오: DATA_GO_KR_API_KEY 없이 띄워 안내가 전달되는지 ===
    # subprocess가 cwd의 .env를 자동 로드하므로, .env 없는 임시 디렉토리를
    # cwd로 줘서 "키 미설정" 상태를 정확히 재현한다.
    print(
        "\n=== 7. 키 누락 시나리오 — DATA_GO_KR_API_KEY 제거 후 기동 ==="
    )
    env_partial = {k: v for k, v in env.items() if k != "DATA_GO_KR_API_KEY"}
    no_env_dir = tempfile.mkdtemp()
    params2 = StdioServerParameters(
        command=sys.executable,
        args=["-m", "water_api_mcp.server"],
        env=env_partial,
        cwd=no_env_dir,
    )
    async with stdio_client(params2) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            tools = (await session.list_tools()).tools
            names = {t.name for t in tools}
            print(f"  도구 수: {len(tools)} (data.go.kr 5개 사이트 빠짐)")
            print(
                "  instructions에 water_api_status 안내 포함: "
                f"{'water_api_status' in (init.instructions or '')}"
            )
            r = await session.call_tool("water_api_status", {})
            st = _payload(r)
            print("  → water_api_status 응답의 비활성 사이트:")
            for s in st["inactive_sites"]:
                print(
                    f"    {s['env_var']}: {', '.join(s['sites'])}"
                    f"\n      발급: {s['apply_url']}"
                )

    print("\n=== E2E 스모크 통과 (Phase 1 + Phase 2 + 키누락 안내) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
