"""환경변수 기반 설정. 키가 없는 사이트는 도구 등록 시점에 비활성화된다.

키 로딩 우선순위:
  1. 이미 설정된 OS 환경변수 (가장 우선)
  2. 현재 작업 디렉토리의 `.env` 파일 (있을 경우)
  3. 둘 다 없으면 None (해당 사이트 비활성화)

OS 환경변수가 `.env`보다 우선이라, Claude Desktop 설정의 `env` 필드가
의도치 않게 .env 값으로 덮어써지지 않는다.
"""
from __future__ import annotations

import dataclasses
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    hrfco_api_key: str | None
    gims_api_key: str | None
    kwater_api_key: str | None

    @classmethod
    def from_env(cls) -> "Config":
        # 사용자의 현재 작업 디렉토리(cwd)에 있는 .env를 본다.
        # `load_dotenv()`의 인자 없는 기본 동작은 호출자 파일 위치 기준이라
        # 패키지가 설치된 site-packages에서 .env를 찾으려고 시도하는데,
        # 사용자 입장에서는 자신이 명령을 실행한 디렉토리의 .env가 직관적이다.
        # override=False: 이미 설정된 환경변수는 .env 값으로 덮지 않는다.
        # .env 파일이 없으면 조용히 무시한다.
        load_dotenv(Path.cwd() / ".env", override=False)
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
