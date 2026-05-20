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
import re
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

    # response_params_ko에 공통으로 들어가는 페이지네이션·결과코드 메타 필드.
    # 슬림 뷰의 returns에서 노이즈로 제거한다.
    _META_FIELDS: frozenset[str] = frozenset({
        "결과코드", "결과메시지", "한 페이지 결과 수", "페이지번호",
        "전체 결과 수", "데이터 총 개수", "데이터 순번",
    })

    @classmethod
    def _extract_return_fields(cls, response_params_ko: str | None) -> list[str]:
        """response_params_ko('"필드1","필드2",...')에서 한글 필드명만 뽑고
        공통 메타 필드는 제거한다."""
        names = re.findall(r'"([^"]*)"', response_params_ko or "")
        return [n.strip() for n in names if n.strip() and n.strip() not in cls._META_FIELDS]

    @classmethod
    def _to_slim_entry(cls, item: dict[str, Any]) -> dict[str, Any]:
        """전체 훑기 모드용 슬림 뷰. 데이터셋이 '무엇을 반환하는지'를 압축한다."""
        ops: list[dict[str, str]] = []
        for op in item.get("operations", []) or []:
            fields = cls._extract_return_fields(op.get("response_params_ko", ""))
            ops.append({
                "name": op.get("operation_name", ""),
                "returns": ", ".join(fields),
            })
        description = item.get("description", "") or ""
        return {
            "id": item.get("id", ""),
            "title": item.get("title", ""),
            "summary": description[:100],
            "category": item.get("category", ""),
            "operations": ops,
            "apply_url": item.get("apply_url", ""),
        }

    def search_datasets(
        self,
        query: str,
        category: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """데이터셋 카탈로그를 검색/탐색한다.

        - query 비었으면(공백 포함): 전체 훑기 모드 — 사이트 전체를 슬림 뷰로
          반환(기본 limit 없음).
        - query에 키워드가 있으면: 토큰 AND 검색 — 매칭 데이터셋을 상세(원본)
          형태로 반환(기본 limit 20).
        - limit을 명시하면 두 모드 모두 그 값으로 자른다.
        """
        items = self._load_index()
        tokens = query.strip().lower().split()
        browse_mode = not tokens
        effective_limit = limit if limit is not None else (None if browse_mode else 20)

        results: list[dict[str, Any]] = []
        for item in items:
            if category and item.get("category") != category:
                continue
            if tokens:
                haystack = self._build_search_haystack(item)
                if not all(t in haystack for t in tokens):
                    continue
            results.append(self._to_slim_entry(item) if browse_mode else item)
            if effective_limit is not None and len(results) >= effective_limit:
                break
        return results

    @staticmethod
    def _build_search_haystack(item: dict[str, Any]) -> str:
        """검색 매칭용 텍스트 — title + description 외에도 keywords와 각
        operation의 operation_name·response_params_ko를 합쳐 한 문자열로.

        data.go.kr 메타데이터 특성상 사용자 자연어("취수시설", "시설용량")가
        title/description엔 안 들어있고 operation_name이나 응답 필드(한글)에만
        있는 경우가 흔하다. 예: 15089952 한국수자원공사_상수도시설정보 →
        title="상수도시설정보"이지만 operation_name="취수시설정보 조회",
        response_params_ko="...취수장명,취수장주소,시설용량...".
        """
        parts: list[str] = [
            str(item.get("title", "") or ""),
            str(item.get("description", "") or ""),
            str(item.get("keywords", "") or ""),
        ]
        for op in item.get("operations", []) or []:
            parts.append(str(op.get("operation_name", "") or ""))
            parts.append(str(op.get("response_params_ko", "") or ""))
        return " ".join(parts).lower()

    def get_dataset(
        self,
        dataset_id: str,
        params: dict[str, Any] | None = None,
        operation: str | None = None,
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

        endpoint_path = self._resolve_endpoint(entry, operation)
        url = f"{self.BASE_URL}{endpoint_path}"
        response = self._client.get(url, params=merged)
        # 401/403은 대개 "이 데이터셋을 활용신청하지 않음"이다. raw 에러 대신
        # 활용신청 링크를 담아 사용자가 바로 신청할 수 있게 안내한다.
        if response.status_code in (401, 403):
            apply_url = entry.get("apply_url", "")
            hint = (
                f" {apply_url} 에서 '활용신청'을 클릭하세요 "
                "(로그인 후, 대부분 자동승인)."
            ) if apply_url else ""
            raise PermissionError(
                f"데이터셋 {dataset_id!r} 호출 권한이 없습니다. "
                f"활용신청이 필요합니다.{hint}"
                " 이미 신청·승인했다면 권한 전파에 몇 분 걸릴 수 있으니 "
                "잠시 후 다시 호출하세요."
            )
        response.raise_for_status()
        return response.json()

    @staticmethod
    def _resolve_endpoint(
        entry: dict[str, Any], operation: str | None
    ) -> str:
        """호출할 endpoint_path를 결정한다.

        - operation=None: 데이터셋의 대표 endpoint_path(첫 operation)를 쓴다.
        - operation 지정: operations[] 중 operation_name에 해당 문자열이
          포함된(대소문자 무시) 것을 골라 그 endpoint_path를 쓴다.

        한 데이터셋에 endpoint가 여럿인 경우(예: 상수도시설정보의 취수/정수/
        가압)를 operation 이름으로 선택할 수 있게 한다.
        """
        if operation is None:
            endpoint_path = entry.get("endpoint_path", "")
            if not endpoint_path:
                raise ValueError(
                    f"dataset {entry.get('id')!r} has no endpoint_path; "
                    "the dataset may not expose a callable OpenAPI endpoint"
                )
            return endpoint_path

        ops = entry.get("operations", []) or []
        needle = operation.strip().lower()
        matches = [
            op
            for op in ops
            if needle in str(op.get("operation_name", "") or "").lower()
        ]
        if not matches:
            available = [op.get("operation_name", "") for op in ops]
            raise ValueError(
                f"operation {operation!r} not found in dataset "
                f"{entry.get('id')!r}; available operations: {available}"
            )
        if len(matches) > 1:
            names = [op.get("operation_name", "") for op in matches]
            raise ValueError(
                f"operation {operation!r} is ambiguous (모호함) in dataset "
                f"{entry.get('id')!r}; matched {names}. Use a more specific term."
            )
        endpoint_path = matches[0].get("endpoint_path", "")
        if not endpoint_path:
            raise ValueError(
                f"operation {matches[0].get('operation_name')!r} has no "
                f"endpoint registered in dataset {entry.get('id')!r}"
            )
        return endpoint_path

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
