"""K-water 공공데이터 개방포털(opendata.kwater.or.kr) 클라이언트.

검색: Task 0에 따라 두 가지 경로 중 하나.
  1) 외부 검색 API가 있으면 그것을 호출
  2) 없으면 패키지에 동봉된 정적 인덱스(JSON)에서 로컬 필터링

현재 구현은 (2) 정적 인덱스 fallback 기반. (1)이 가능해지면
`search_datasets` 메서드 본문만 교체하면 된다. 인덱스 파일을 채우는
스크래퍼는 `scripts/scrape_kwater_index.py`에 stub으로 마련되어 있다.

조회(`get_dataset`)는 데이터셋 ID 기반 단일 GET 호출. 데이터셋마다 호출 URL과
파라미터 구조가 달라서 raw 응답을 그대로 반환한다.
"""
from __future__ import annotations

import json
import threading
from importlib.resources import files
from pathlib import Path
from typing import Any, Literal

import httpx

Category = Literal["수자원", "수질", "기타"]
DatasetType = Literal["API", "FILE"]


class KwaterClient:
    BASE_URL = "https://opendata.kwater.or.kr/api"

    def __init__(
        self,
        service_key: str,
        index_path: Path | None = None,
        timeout: float = 10.0,
    ) -> None:
        self._service_key = service_key
        # serviceKey is injected at the client level; per-call params must NOT
        # re-pass it or the default is clobbered for that single request.
        self._client = httpx.Client(
            timeout=timeout, params={"serviceKey": service_key}
        )
        self._index_path = index_path or self._default_index_path()
        self._index_cache: list[dict[str, Any]] | None = None
        # 인덱스 로딩은 FastMCP의 스레드풀 dispatch 하에서 동시 호출될 수 있다.
        # double-checked locking으로 보호한다.
        self._index_lock = threading.Lock()

    @staticmethod
    def _default_index_path() -> Path:
        # importlib.resources.files() returns a Traversable; for editable
        # installs and wheel installs, str() yields a usable filesystem path.
        # This is fragile under zip-installed packages but acceptable for the
        # current distribution model (uvx/uv tool install both extract to disk).
        return Path(str(files("water_api_mcp") / "_data" / "kwater_index.json"))

    def _load_index(self) -> list[dict[str, Any]]:
        if self._index_cache is None:
            with self._index_lock:
                if self._index_cache is None:  # double-checked locking
                    text = self._index_path.read_text(encoding="utf-8")
                    self._index_cache = json.loads(text)
        return self._index_cache

    def search_datasets(
        self,
        query: str,
        category: Category | None = None,
        dataset_type: DatasetType | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        items = self._load_index()
        results: list[dict[str, Any]] = []
        tokens = query.strip().lower().split()  # multi-token AND match
        for item in items:
            if category and item.get("category") != category:
                continue
            if dataset_type and item.get("dataset_type") != dataset_type:
                continue
            if tokens:
                haystack = (
                    item.get("title", "") + " " + item.get("description", "")
                ).lower()
                if not all(t in haystack for t in tokens):
                    continue
            results.append(item)
            if len(results) >= limit:
                break
        return results

    def get_dataset(
        self, dataset_id: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        url = f"{self.BASE_URL}/dataset/{dataset_id}"
        response = self._client.get(url, params=params or {})
        response.raise_for_status()
        return response.json()

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "KwaterClient":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
