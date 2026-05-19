"""환경변수 기반 설정. 키가 없는 사이트는 도구 등록 시점에 비활성화된다.

키 로딩 우선순위:
  1. 이미 설정된 OS 환경변수 (가장 우선)
  2. 현재 작업 디렉토리의 `.env` 파일 (있을 경우)
  3. 둘 다 없으면 None (해당 사이트 비활성화)

DATA_GO_KR_API_KEY 하나가 K-water·물환경(NIER)·가뭄(drought)·하수도(sewage)·
상수도(waterworks) 5개 사이트를 동시에 활성화한다. data.go.kr ServiceKey는
하나로 모든 등록 데이터셋을 호출하는 표준이다.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# 한 키가 활성화하는 사이트들의 매핑.
_KEY_TO_SITES: dict[str, frozenset[str]] = {
    "hrfco_api_key": frozenset({"hrfco"}),
    "gims_api_key": frozenset({"gims"}),
    "data_go_kr_api_key": frozenset(
        {"kwater", "nier", "drought", "sewage", "waterworks"}
    ),
}


@dataclass(frozen=True)
class Config:
    hrfco_api_key: str | None
    gims_api_key: str | None
    data_go_kr_api_key: str | None

    @classmethod
    def from_env(cls) -> "Config":
        # 사용자의 현재 작업 디렉토리(cwd)에 있는 .env를 본다.
        # override=False: 이미 설정된 환경변수는 .env 값으로 덮지 않는다.
        # .env 파일이 없으면 조용히 무시한다.
        load_dotenv(Path.cwd() / ".env", override=False)
        return cls(
            hrfco_api_key=os.environ.get("HRFCO_API_KEY") or None,
            gims_api_key=os.environ.get("GIMS_API_KEY") or None,
            data_go_kr_api_key=os.environ.get("DATA_GO_KR_API_KEY") or None,
        )

    def available_sites(self) -> set[str]:
        """매핑 테이블 기반: 각 키가 활성화하는 사이트들을 합친다.

        Phase 2에서 새 사이트를 추가할 때 이 메서드를 수정할 필요 없이
        모듈 상단의 `_KEY_TO_SITES` 테이블만 갱신하면 된다.
        """
        sites: set[str] = set()
        for field_name, site_set in _KEY_TO_SITES.items():
            if getattr(self, field_name) is not None:
                sites.update(site_set)
        return sites


# `_KEY_TO_SITES`의 키와 Config 필드명이 어긋나면 `available_sites()`가 런타임에
# AttributeError를 낸다. import 시점에서 즉시 잡아준다.
import dataclasses as _dc  # noqa: E402

assert set(_KEY_TO_SITES) == {f.name for f in _dc.fields(Config)}, (
    "_KEY_TO_SITES keys do not match Config fields. "
    "Update the table when adding/renaming Config fields."
)
