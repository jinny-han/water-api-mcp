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

    mcp = FastMCP("water-api-mcp")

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
