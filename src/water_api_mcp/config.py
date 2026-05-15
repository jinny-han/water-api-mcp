"""환경변수 기반 설정. 키가 없는 사이트는 도구 등록 시점에 비활성화된다."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    hrfco_api_key: str | None
    gims_api_key: str | None
    kwater_api_key: str | None

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            hrfco_api_key=os.environ.get("HRFCO_API_KEY") or None,
            gims_api_key=os.environ.get("GIMS_API_KEY") or None,
            kwater_api_key=os.environ.get("KWATER_API_KEY") or None,
        )

    def available_sites(self) -> set[str]:
        sites: set[str] = set()
        if self.hrfco_api_key:
            sites.add("hrfco")
        if self.gims_api_key:
            sites.add("gims")
        if self.kwater_api_key:
            sites.add("kwater")
        return sites
