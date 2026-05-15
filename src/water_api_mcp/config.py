"""환경변수 기반 설정. 키가 없는 사이트는 도구 등록 시점에 비활성화된다."""
from __future__ import annotations

import dataclasses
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
        """필드 이름 규칙(`<site>_api_key`)에서 사이트 이름을 도출한다.
        Phase 2에서 새 사이트 필드를 추가할 때 이 메서드를 함께 수정할 필요가 없다."""
        return {
            field.name.removesuffix("_api_key")
            for field in dataclasses.fields(self)
            if getattr(self, field.name) is not None
        }
