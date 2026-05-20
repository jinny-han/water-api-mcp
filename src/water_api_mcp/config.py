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

# 키별 메타데이터: 환경변수명·발급 URL·활성화 사이트(코드→한글명).
# water_api_status 도구와 서버 instructions가 이 표를 읽어 비활성 사이트의
# 키 발급 방법을 사용자에게 안내한다.
_KEY_INFO: dict[str, dict[str, object]] = {
    "hrfco_api_key": {
        "env_var": "HRFCO_API_KEY",
        "apply_url": "https://www.hrfco.go.kr/web/openapiPage/intro.do",
        "sites": {"hrfco": "한강홍수통제소(HRFCO)"},
    },
    "gims_api_key": {
        "env_var": "GIMS_API_KEY",
        "apply_url": "https://www.gims.go.kr/apiIntro.do",
        "sites": {"gims": "국가지하수정보센터(GIMS)"},
    },
    "data_go_kr_api_key": {
        "env_var": "DATA_GO_KR_API_KEY",
        "apply_url": "https://www.data.go.kr",
        "sites": {
            "kwater": "K-water 공공데이터 개방포털",
            "nier": "물환경정보시스템(NIER)",
            "drought": "국가가뭄정보포털",
            "sewage": "하수도정보시스템",
            "waterworks": "국가상수도정보시스템",
        },
    },
}

# 한 키가 활성화하는 사이트들의 매핑 (_KEY_INFO에서 파생).
_KEY_TO_SITES: dict[str, frozenset[str]] = {
    k: frozenset(v["sites"]) for k, v in _KEY_INFO.items()  # type: ignore[arg-type]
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

    def key_status(self) -> list[dict[str, object]]:
        """각 API 키의 설정 여부 + 활성화 사이트 + 발급 URL을 반환한다.

        `water_api_status` 도구와 서버 instructions가 이 결과로 사용자에게
        "어떤 키가 없고 어디서 발급받는지"를 안내한다.
        """
        result: list[dict[str, object]] = []
        for field_name, info in _KEY_INFO.items():
            result.append(
                {
                    "env_var": info["env_var"],
                    "configured": getattr(self, field_name) is not None,
                    "sites": dict(info["sites"]),  # type: ignore[arg-type]
                    "apply_url": info["apply_url"],
                }
            )
        return result


# `_KEY_TO_SITES`의 키와 Config 필드명이 어긋나면 `available_sites()`가 런타임에
# AttributeError를 낸다. import 시점에서 즉시 잡아준다.
import dataclasses as _dc  # noqa: E402

assert set(_KEY_TO_SITES) == {f.name for f in _dc.fields(Config)}, (
    "_KEY_TO_SITES keys do not match Config fields. "
    "Update the table when adding/renaming Config fields."
)
