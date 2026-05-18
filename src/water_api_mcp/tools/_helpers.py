"""사이트별 도구 계층이 공유하는 응답 shaping 헬퍼.

모든 사이트가 동일한 출력 스키마(source/truncated/data/last_timestamp)를
사용하도록 한다. 사이트별 차이는 인자(source, items_key, time_key)로 흡수한다.
"""
from __future__ import annotations

from typing import Any


def shape_list(raw: dict[str, Any], *, source: str, items_key: str) -> dict[str, Any]:
    """리스트 응답을 `{source, data}` 형태로 정규화한다."""
    return {"source": source, "data": raw.get(items_key, [])}


def shape_timeseries(
    raw: dict[str, Any],
    *,
    source: str,
    items_key: str,
    time_key: str,
    limit: int,
) -> dict[str, Any]:
    """시계열 응답을 정규화한다.

    `limit <= 0`이면 빈 data로 반환하되 원본이 비어있지 않았으면 `truncated=True`로
    표시한다. `limit`이 양수이고 항목 수보다 작으면 `truncated=True`로 마지막
    포함된 항목의 `time_key` 값을 `last_timestamp`로 돌려준다 — LLM이 다음
    호출의 `start`로 이어갈 수 있게.
    """
    items = raw.get(items_key, [])
    if limit <= 0:
        return {
            "source": source,
            "truncated": bool(items),
            "data": [],
            "last_timestamp": None,
        }
    truncated = len(items) > limit
    return {
        "source": source,
        "truncated": truncated,
        "data": items[:limit],
        "last_timestamp": items[limit - 1].get(time_key) if truncated else None,
    }
