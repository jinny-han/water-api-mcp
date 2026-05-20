"""water-api-mcp 진입점.

`--site` 옵션에 따라 8개 사이트 도구를 선택적으로 등록한다.
인증 키 매핑:
  - HRFCO_API_KEY → hrfco
  - GIMS_API_KEY → gims
  - DATA_GO_KR_API_KEY → kwater, nier, drought, sewage, waterworks
    (5개 사이트가 같은 키 공유 — data.go.kr 표준 ServiceKey)

키가 없는 사이트의 도구는 등록 시점에 자동으로 제외되고 stderr에 비활성 로그가
출력된다.
"""
from __future__ import annotations

import argparse
import sys
from typing import Any

from mcp.server.fastmcp import FastMCP

from water_api_mcp.clients.drought import DroughtClient
from water_api_mcp.clients.gims import GIMSClient
from water_api_mcp.clients.hrfco import HRFCOClient
from water_api_mcp.clients.kwater import KwaterClient
from water_api_mcp.clients.nier import NierClient
from water_api_mcp.clients.sewage import SewageClient
from water_api_mcp.clients.waterworks import WaterworksClient
from water_api_mcp.config import Config
from water_api_mcp.tools import drought as drought_tools
from water_api_mcp.tools import gims as gims_tools
from water_api_mcp.tools import hrfco as hrfco_tools
from water_api_mcp.tools import kwater as kwater_tools
from water_api_mcp.tools import nier as nier_tools
from water_api_mcp.tools import sewage as sewage_tools
from water_api_mcp.tools import waterworks as waterworks_tools

_VALID_SITES: frozenset[str] = frozenset({
    "all", "hrfco", "gims", "kwater", "nier", "drought", "sewage", "waterworks"
})

# data.go.kr ServiceKey를 공유하는 5개 사이트 (site_name, client_cls, tool_module)
_DATA_GO_KR_SITES: tuple[tuple[str, type, object], ...] = (
    ("kwater", KwaterClient, kwater_tools),
    ("nier", NierClient, nier_tools),
    ("drought", DroughtClient, drought_tools),
    ("sewage", SewageClient, sewage_tools),
    ("waterworks", WaterworksClient, waterworks_tools),
)


def _split_key_status(config: Config) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Config.key_status()를 활성/비활성 두 리스트로 나눈다."""
    active: list[dict[str, Any]] = []
    inactive: list[dict[str, Any]] = []
    for ks in config.key_status():
        entry = {
            "env_var": ks["env_var"],
            "sites": list(ks["sites"].values()),  # type: ignore[union-attr]
            "apply_url": ks["apply_url"],
        }
        (active if ks["configured"] else inactive).append(entry)
    return active, inactive


def _build_instructions(config: Config) -> str:
    """서버 instructions. 비활성 사이트가 있으면 status 도구 안내를 덧붙인다."""
    base = (
        "한국 물 관련 정부 OpenAPI를 묶은 MCP입니다. HRFCO(한강홍수통제소)는 "
        "관측소→시계열 흐름, 나머지 6개 사이트는 search_datasets→get_dataset "
        "흐름으로 데이터를 조회합니다."
    )
    _, inactive = _split_key_status(config)
    if inactive:
        base += (
            "\n\n⚠️ 일부 사이트가 API 키 미설정으로 비활성 상태입니다. "
            "사용자가 어떤 데이터를 요청했는데 해당 사이트 도구가 보이지 않으면, "
            "`water_api_status` 도구를 호출해 어떤 키를 어디서 발급받아야 하는지 "
            "확인하고 사용자에게 발급 링크와 함께 안내하세요."
        )
    return base


def build_mcp(config: Config, site: str = "all") -> FastMCP:
    """주어진 Config와 site 옵션으로 MCP 인스턴스를 구성한다.

    Args:
        config: API 키들이 담긴 Config 객체.
        site: "all"(기본) 또는 _VALID_SITES 중 하나.

    Returns:
        도구가 등록된 FastMCP 인스턴스.

    Raises:
        ValueError: site가 _VALID_SITES에 없을 때.
    """
    # argparse `choices=` covers the CLI path, but this guard protects
    # programmatic callers (e.g., embedders, tests) that call build_mcp directly.
    if site not in _VALID_SITES:
        raise ValueError(
            f"unknown site: {site!r} (expected one of {sorted(_VALID_SITES)})"
        )

    mcp = FastMCP("water-api-mcp", instructions=_build_instructions(config))

    # site·키 유무와 무관하게 항상 등록되는 메타 도구. 키가 하나도 없어
    # 데이터 도구가 0개여도, 사용자는 이 도구로 키 발급 방법을 안내받을 수 있다.
    @mcp.tool()
    def water_api_status() -> dict[str, Any]:
        """활성/비활성 사이트와 비활성 사이트의 API 키 발급 방법을 반환한다.

        사용자가 요청한 데이터의 사이트 도구가 목록에 보이지 않을 때 이 도구를
        호출해, 어떤 API 키가 필요하고 어디서(apply_url) 발급받는지 확인한 뒤
        사용자에게 안내하라.
        """
        active, inactive = _split_key_status(config)
        return {
            "active_sites": active,
            "inactive_sites": inactive,
            "hint": (
                "비활성 사이트를 쓰려면 해당 apply_url에서 키를 발급받아 "
                "환경변수 또는 .env에 설정한 뒤 서버를 재시작하세요."
                if inactive
                else "모든 사이트가 활성 상태입니다."
            ),
        }

    def _enabled(target: str) -> bool:
        return site in ("all", target)

    if _enabled("hrfco"):
        if config.hrfco_api_key:
            hrfco_tools.register_tools(
                mcp, HRFCOClient(service_key=config.hrfco_api_key)
            )
        else:
            print(
                "HRFCO_API_KEY missing → 6 HRFCO tools disabled",
                file=sys.stderr,
            )

    if _enabled("gims"):
        if config.gims_api_key:
            gims_tools.register_tools(
                mcp, GIMSClient(auth_key=config.gims_api_key)
            )
        else:
            print(
                "GIMS_API_KEY missing → 2 GIMS tools disabled",
                file=sys.stderr,
            )

    # 5개 사이트가 DATA_GO_KR_API_KEY 공유
    if config.data_go_kr_api_key:
        for site_name, client_cls, tool_module in _DATA_GO_KR_SITES:
            if _enabled(site_name):
                tool_module.register_tools(
                    mcp, client_cls(auth_key=config.data_go_kr_api_key)
                )
    else:
        any_data_site_enabled = any(
            _enabled(s) for s, *_ in _DATA_GO_KR_SITES
        )
        if any_data_site_enabled:
            print(
                "DATA_GO_KR_API_KEY missing → 10 tools disabled "
                "(K-water/NIER/drought/sewage/waterworks)",
                file=sys.stderr,
            )

    return mcp


def main() -> None:
    """CLI 진입점. argparse로 --site 파싱하고 stdio MCP 서버 실행."""
    parser = argparse.ArgumentParser(prog="water-api-mcp")
    parser.add_argument(
        "--site",
        default="all",
        choices=sorted(_VALID_SITES),
        help="Which site's tools to expose. Default: all",
    )
    args = parser.parse_args()

    config = Config.from_env()
    mcp = build_mcp(config, site=args.site)
    # PHASE2-TODO: clients created inside build_mcp are not closed on shutdown.
    # OK for stdio (process exits, OS cleans up sockets). When adding non-stdio
    # transports (HTTP/SSE) or embedding build_mcp in a long-lived process,
    # either:
    #   (a) return (FastMCP, list[Closeable]) from build_mcp so callers close
    #       clients explicitly, or
    #   (b) use FastMCP lifespan hooks to register client.close() callbacks.
    mcp.run()


if __name__ == "__main__":
    main()
