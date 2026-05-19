"""data.go.kr 메타데이터 API로 6개 사이트의 데이터셋 인덱스를 자동 갱신.

사용법 (PowerShell):
    python -m uv run python scripts/refresh_indexes.py

각 사이트별 필터:
- K-water:    org_cd=B500001 (한국수자원공사) 전체
- NIER:       org_cd=1482021 (국립환경과학원) 전체
- 하수도:     org_cd=B552584 (한국환경공단) 전체
- GIMS:       K-water + keywords에 '지하수'
- 상수도:     K-water + keywords/title에 '상수도' 또는 '수돗물'
- 가뭄:       전체 + keywords/title에 '가뭄' 또는 'SPI'

DATA_GO_KR_API_KEY 환경변수 필요 (`공공데이터활용지원센터_목록조회서비스` 활용신청).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import httpx

# Windows PowerShell cp949 한글 출력 대비
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
except Exception:
    pass

from water_api_mcp.config import Config

METADATA_API_URL = "https://api.odcloud.kr/api/15077093/v1/open-data-list"
DATA_DIR = Path(__file__).resolve().parent.parent / "src" / "water_api_mcp" / "_data"


def fetch_by_filter(
    auth_key: str,
    cond: dict[str, str],
    per_page: int = 100,
    max_pages: int = 30,
) -> list[dict[str, Any]]:
    """메타데이터 API에서 cond 필터로 모든 페이지를 받아 반환."""
    all_items: list[dict[str, Any]] = []
    page = 1
    while page <= max_pages:
        params = {
            "page": page,
            "perPage": per_page,
            "returnType": "JSON",
            "serviceKey": auth_key,
            **{f"cond[{k}]": v for k, v in cond.items()},
        }
        resp = httpx.get(METADATA_API_URL, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        items = data.get("data", [])
        if not items:
            break
        all_items.extend(items)
        total = data.get("matchCount", 0) or data.get("totalCount", 0)
        if len(all_items) >= total:
            break
        page += 1
    return all_items


def to_index_entry(item: dict[str, Any]) -> dict[str, Any]:
    """API 응답 항목을 우리 인덱스 JSON 스키마로 변환."""
    list_id = item.get("list_id", "")
    return {
        "id": str(list_id),
        "operation_seq": str(item.get("operation_seq", "")),
        "title": item.get("list_title") or item.get("title", ""),
        "operation_name": item.get("operation_nm", ""),
        "description": (item.get("desc") or "").strip()[:500],  # 너무 길면 자름
        "category": item.get("new_category_nm") or item.get("category_nm", ""),
        "keywords": item.get("keywords", ""),
        "organization": item.get("org_nm", ""),
        "org_cd": item.get("org_cd", ""),
        "apply_url": f"https://www.data.go.kr/data/{list_id}/openapi.do" if list_id else "",
        "meta_url": item.get("meta_url", ""),
        "data_format": item.get("data_format", ""),
        "request_params_ko": item.get("request_param_nm", ""),
        "request_params_en": item.get("request_param_nm_en", ""),
        "response_params_ko": item.get("response_param_nm", ""),
        "response_params_en": item.get("response_param_nm_en", ""),
        # 사용자가 활용신청 후 호출 가이드 보고 채움
        "endpoint_path": "",
        "required_params": [],
        "optional_params": [],
    }


def filter_by_keyword(
    items: list[dict[str, Any]], keywords_any: list[str]
) -> list[dict[str, Any]]:
    """title/keywords/description 중 하나라도 키워드 포함 항목만 추림."""
    result = []
    for item in items:
        haystack = " ".join([
            item.get("title", ""),
            item.get("keywords", ""),
            item.get("description", ""),
        ]).lower()
        if any(k.lower() in haystack for k in keywords_any):
            result.append(item)
    return result


def write_index(site_name: str, entries: list[dict[str, Any]]) -> None:
    """사이트 인덱스 JSON 저장 (id 기준 정렬, operation_seq tiebreaker)."""
    entries_sorted = sorted(
        entries,
        key=lambda e: (e.get("id", ""), e.get("operation_seq", "")),
    )
    path = DATA_DIR / f"{site_name}_index.json"
    path.write_text(
        json.dumps(entries_sorted, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"  → {path.name}: {len(entries_sorted)} entries")


def main() -> int:
    config = Config.from_env()
    if not config.data_go_kr_api_key:
        print("ERROR: DATA_GO_KR_API_KEY 미설정", file=sys.stderr)
        return 1
    key = config.data_go_kr_api_key

    # 1. 운영기관별 전체 수집 (K-water, NIER, sewage)
    print("[1/3] 운영기관별 전체 카탈로그 수집...")

    print("  K-water (한국수자원공사 B500001):")
    kwater_items = fetch_by_filter(key, {"org_cd::EQ": "B500001"})
    print(f"    수집: {len(kwater_items)} entries")

    print("  NIER (국립환경과학원 1482021):")
    nier_items = fetch_by_filter(key, {"org_cd::EQ": "1482021"})
    print(f"    수집: {len(nier_items)} entries")

    print("  하수도 (한국환경공단 B552584):")
    envcorp_items = fetch_by_filter(key, {"org_cd::EQ": "B552584"})
    print(f"    수집: {len(envcorp_items)} entries")

    # 2. 주제별 추가 수집 (가뭄 — 운영기관 무관)
    print("[2/3] 주제별 카탈로그 수집...")
    print("  가뭄 (keywords LIKE 가뭄):")
    drought_items = fetch_by_filter(key, {"keywords::LIKE": "가뭄"})
    print(f"    수집: {len(drought_items)} entries")

    # 3. K-water 결과의 부분집합으로 GIMS·상수도 추출
    print("[3/3] K-water subset에서 GIMS·상수도 분리...")

    # 인덱스 변환·필터
    kwater_entries = [to_index_entry(it) for it in kwater_items]
    nier_entries = [to_index_entry(it) for it in nier_items]
    sewage_entries = [to_index_entry(it) for it in envcorp_items]  # 한국환경공단 전체
    drought_entries = [to_index_entry(it) for it in drought_items]

    # K-water 153건 중 지하수 → GIMS, 상수도/수돗물 → waterworks
    gims_subset = filter_by_keyword(kwater_entries, ["지하수"])
    waterworks_subset = filter_by_keyword(kwater_entries, ["상수도", "수돗물", "수도시설"])

    # 결과 저장
    print()
    print("=== 인덱스 저장 ===")
    write_index("kwater", kwater_entries)
    write_index("nier", nier_entries)
    write_index("sewage", sewage_entries)
    write_index("drought", drought_entries)
    write_index("gims", gims_subset)
    write_index("waterworks", waterworks_subset)

    print()
    print("완료. README의 '데이터셋 인덱스 채우기' 섹션을 참고해서")
    print("활용신청한 데이터셋의 endpoint_path만 추가하면 즉시 호출 가능.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
