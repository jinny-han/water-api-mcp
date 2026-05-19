"""Phase 2 사이트들이 공유하는 베이스 클라이언트.

각 사이트는 이 클래스를 상속하고 클래스 속성(BASE_URL, KEY_PARAM_NAME,
ITEMS_KEY)을 필요한 것만 override한다. 응답 구조가 표준과 다르면
`_extract_items` 메서드를 override한다.

데이터셋 인덱스(JSON)는 인스턴스 생성 시 주입한다. K-water 411건 사례처럼
도구로 모두 노출할 수 없는 대량 데이터셋도 LLM이 search → fetch 2단계로
접근할 수 있게 해 준다.
"""
from __future__ import annotations

import json
import threading
from importlib.resources import files
from pathlib import Path
from typing import Any

import httpx


class DatasetBasedClient:
    BASE_URL: str = ""
    KEY_PARAM_NAME: str = "serviceKey"
    ITEMS_KEY: str = "items"

    def __init__(
        self,
        auth_key: str,
        index_path: Path | None = None,
        timeout: float = 10.0,
    ) -> None:
        if not self.BASE_URL:
            raise NotImplementedError(
                f"{type(self).__name__} must set BASE_URL"
            )
        self._auth_key = auth_key
        self._client = httpx.Client(
            timeout=timeout, params={self.KEY_PARAM_NAME: auth_key}
        )
        self._index_path = index_path or self._default_index_path()
        self._index_cache: list[dict[str, Any]] | None = None
        self._index_lock = threading.Lock()

    @classmethod
    def _default_index_path(cls) -> Path:
        """`_data/<slug>_index.json` 경로를 반환한다.

        slug는 클래스명에서 'Client' 접미사를 떼고 소문자화한 값이다.
        예: `GIMSClient` → `gims`, `KwaterClient` → `kwater`,
        `NierClient` → `nier`.

        규약이 안 맞는 서브클래스는 override해서 명시적 path를 반환한다.
        """
        slug = cls.__name__.lower().removesuffix("client")
        return Path(str(files("water_api_mcp") / "_data" / f"{slug}_index.json"))

    def _load_index(self) -> list[dict[str, Any]]:
        if self._index_cache is None:
            with self._index_lock:
                if self._index_cache is None:
                    try:
                        text = self._index_path.read_text(encoding="utf-8")
                    except FileNotFoundError as e:
                        raise RuntimeError(
                            f"데이터셋 인덱스 파일을 찾을 수 없습니다: "
                            f"{self._index_path}. "
                            f"README의 '데이터셋 인덱스 채우기' 섹션 참고."
                        ) from e
                    try:
                        self._index_cache = json.loads(text)
                    except json.JSONDecodeError as e:
                        raise RuntimeError(
                            f"데이터셋 인덱스 JSON 파싱 실패: "
                            f"{self._index_path} (line {e.lineno}): {e.msg}"
                        ) from e
        return self._index_cache

    def search_datasets(
        self,
        query: str,
        category: str | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        items = self._load_index()
        results: list[dict[str, Any]] = []
        tokens = query.strip().lower().split()
        for item in items:
            if category and item.get("category") != category:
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
        if not dataset_id or not dataset_id.strip():
            raise ValueError("dataset_id must be a non-empty string")

        index = self._load_index()
        entry = next((it for it in index if it.get("id") == dataset_id), None)
        if entry is None:
            raise ValueError(
                f"unknown dataset_id {dataset_id!r}; "
                f"call search_datasets first"
            )

        # The auth key is injected as a default client-level param. If callers
        # also pass it in per-call `params`, httpx merges with the per-call
        # value winning — silently clobbering the auth key. Reject explicitly.
        merged = dict(params) if params else {}
        if self.KEY_PARAM_NAME in merged:
            raise ValueError(
                f"params must not contain {self.KEY_PARAM_NAME!r}; "
                "the auth key is injected by the client automatically"
            )

        endpoint_path = entry["endpoint_path"]
        url = f"{self.BASE_URL}{endpoint_path}"
        response = self._client.get(url, params=merged)
        response.raise_for_status()
        return response.json()

    def _extract_items(self, raw: dict[str, Any]) -> list[dict[str, Any]]:
        """raw get_dataset() 응답에서 데이터 리스트를 꺼낸다.

        주의: `get_dataset` 자체가 호출하지 않는다 — raw 응답을 받은 호출자
        (도구 계층 또는 테스트)가 필요 시 명시적으로 호출한다. 응답이
        `raw[ITEMS_KEY]`보다 깊게 중첩된 경우(예: `raw["response"]["body"]
        ["items"]`)에 서브클래스에서 override한다.
        """
        return raw.get(self.ITEMS_KEY, [])

    def close(self) -> None:
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
