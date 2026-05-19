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


def to_dataset_entry(item: dict[str, Any]) -> dict[str, Any]:
    """API 응답 항목을 우리 인덱스 JSON 스키마로 변환 (operation 단위)."""
    list_id = item.get("list_id", "")
    return {
        "id": str(list_id),
        "title": item.get("list_title") or item.get("title", ""),
        "description": (item.get("desc") or "").strip()[:500],
        "category": item.get("new_category_nm") or item.get("category_nm", ""),
        "keywords": item.get("keywords", ""),
        "organization": item.get("org_nm", ""),
        "org_cd": item.get("org_cd", ""),
        "apply_url": f"https://www.data.go.kr/data/{list_id}/openapi.do" if list_id else "",
        "meta_url": item.get("meta_url", ""),
        "data_format": item.get("data_format", ""),
        # operation 정보 (dedupe 시 operations 배열로 합쳐짐)
        "_operation_seq": str(item.get("operation_seq", "")),
        "_operation_name": item.get("operation_nm", ""),
        "_request_params_ko": item.get("request_param_nm", ""),
        "_request_params_en": item.get("request_param_nm_en", ""),
        "_response_params_ko": item.get("response_param_nm", ""),
        "_response_params_en": item.get("response_param_nm_en", ""),
    }


def dedupe_by_list_id(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """같은 list_id의 여러 operation entry를 한 entry + operations 배열로 통합."""
    grouped: dict[str, dict[str, Any]] = {}
    for e in entries:
        lid = e["id"]
        if lid not in grouped:
            grouped[lid] = {
                "id": e["id"],
                "title": e["title"],
                "description": e["description"],
                "category": e["category"],
                "keywords": e["keywords"],
                "organization": e["organization"],
                "org_cd": e["org_cd"],
                "apply_url": e["apply_url"],
                "meta_url": e["meta_url"],
                "data_format": e["data_format"],
                "operations": [],
                # 사용자가 활용신청 후 호출 가이드 보고 채움 (operation별 또는 데이터셋 공통)
                "endpoint_path": "",
                "required_params": [],
                "optional_params": [],
            }
        grouped[lid]["operations"].append({
            "operation_seq": e["_operation_seq"],
            "operation_name": e["_operation_name"],
            "request_params_en": e["_request_params_en"],
            "request_params_ko": e["_request_params_ko"],
            "response_params_en": e["_response_params_en"],
            "response_params_ko": e["_response_params_ko"],
        })
    return list(grouped.values())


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


def merge_unique(*item_lists: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """여러 검색 결과를 (list_id + operation_seq) 키로 중복 제거하며 합친다."""
    seen: set[str] = set()
    merged: list[dict[str, Any]] = []
    for items in item_lists:
        for it in items:
            key = f"{it.get('list_id','')}_{it.get('operation_seq','')}"
            if key in seen:
                continue
            seen.add(key)
            merged.append(it)
    return merged


def write_index(site_name: str, entries: list[dict[str, Any]]) -> None:
    """사이트 인덱스 JSON 저장 (id 기준 정렬)."""
    entries_sorted = sorted(entries, key=lambda e: e.get("id", ""))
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
    print(f"    수집: {len(kwater_items)} entries (operation 단위)")

    print("  NIER (국립환경과학원 1482021):")
    nier_items = fetch_by_filter(key, {"org_cd::EQ": "1482021"})
    print(f"    수집: {len(nier_items)} entries (operation 단위)")

    print("  하수도 (한국환경공단 B552584 + 키워드 '하수도'):")
    envcorp_items = fetch_by_filter(key, {"org_cd::EQ": "B552584"})
    sewage_kw_items = fetch_by_filter(key, {"keywords::LIKE": "하수도"})
    sewage_combined = merge_unique(envcorp_items, sewage_kw_items)
    print(
        f"    수집: 한국환경공단 {len(envcorp_items)} + 하수도 키워드 {len(sewage_kw_items)} "
        f"= 중복제거 {len(sewage_combined)} entries"
    )

    # 2. 주제별 추가 수집 (가뭄 — 운영기관 무관)
    print("[2/3] 주제별 카탈로그 수집...")
    print("  가뭄 (keywords LIKE 가뭄):")
    drought_items = fetch_by_filter(key, {"keywords::LIKE": "가뭄"})
    print(f"    수집: {len(drought_items)} entries (operation 단위)")

    # 3. K-water 결과의 부분집합으로 GIMS·상수도 추출
    print("[3/3] K-water subset에서 GIMS·상수도 분리...")

    # operation 단위 인덱스 변환
    kwater_ops = [to_dataset_entry(it) for it in kwater_items]
    nier_ops = [to_dataset_entry(it) for it in nier_items]
    sewage_ops = [to_dataset_entry(it) for it in sewage_combined]
    drought_ops = [to_dataset_entry(it) for it in drought_items]

    # K-water operation 중 지하수 → GIMS, 상수도/수돗물 → waterworks
    gims_ops = filter_by_keyword(kwater_ops, ["지하수"])
    waterworks_ops = filter_by_keyword(kwater_ops, ["상수도", "수돗물", "수도시설"])

    # ★ dedupe: list_id 단위로 합치고 operation들은 operations 배열로 통합
    kwater_entries = dedupe_by_list_id(kwater_ops)
    nier_entries = dedupe_by_list_id(nier_ops)
    sewage_entries = dedupe_by_list_id(sewage_ops)
    drought_entries = dedupe_by_list_id(drought_ops)
    gims_entries = dedupe_by_list_id(gims_ops)
    waterworks_entries = dedupe_by_list_id(waterworks_ops)

    # 결과 저장
    print()
    print("=== 인덱스 저장 (list_id 단위 dedupe 적용) ===")
    write_index("kwater", kwater_entries)
    write_index("nier", nier_entries)
    write_index("sewage", sewage_entries)
    write_index("drought", drought_entries)
    write_index("gims", gims_entries)
    write_index("waterworks", waterworks_entries)

    print()
    print("완료. README의 '데이터셋 인덱스 채우기' 섹션을 참고해서")
    print("활용신청한 데이터셋의 endpoint_path만 추가하면 즉시 호출 가능.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
