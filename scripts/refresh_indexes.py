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
import re
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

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


def operation_url_to_path(operation_url: str) -> str:
    """operation_url에서 호출용 path만 뽑는다.

    예: 'http://apis.data.go.kr/B500001/electric/elcpPerformance/elcpPerformancelist'
        → '/B500001/electric/elcpPerformance/elcpPerformancelist'
    빈 값/파싱 실패 시 '' 반환.
    """
    url = (operation_url or "").strip()
    if not url:
        return ""
    try:
        parsed = urlparse(url)
    except ValueError:
        return ""
    return parsed.path or ""


# 활용신청 페이지에서 endpoint 추출용 정규식.
# data.go.kr이 'http://apis.data.go.kr/<프리픽스>/<서비스>/<액션>' 형태로 적어둠.
# '서비스URL'(/{prefix}/{service}) 같은 짧은 베이스 URL과 '요청주소' 풀 URL
# 두 가지가 같이 등장하는데, 우리는 가장 긴(=실제 호출용) 풀 URL이 필요하다.
_APIS_URL_RE = re.compile(r"https?://apis\.data\.go\.kr/[A-Za-z0-9._/\-]+")
_DETAIL_PAGE_TEMPLATE = "https://www.data.go.kr/data/{list_id}/openapi.do"
_BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def fetch_endpoint_from_detail_page(
    list_id: str,
    client: httpx.Client,
    polite_sleep: float = 0.3,
) -> str:
    """메타데이터 API의 operation_url이 빈 데이터셋에 대해 활용신청 페이지 HTML
    에서 endpoint URL을 추출하는 fallback.

    같은 페이지에 '서비스URL'(짧음)과 '요청주소'(풀 URL)이 같이 있다 — 가장
    경로 component가 많은(=풀 URL) 것을 채택한다. 추출 실패 시 ''.

    polite_sleep을 두는 이유는 57건 일괄 fetch 시 서버 측 rate limit/연결
    리셋(WinError 10054)을 피하기 위함.
    """
    if not list_id:
        return ""
    url = _DETAIL_PAGE_TEMPLATE.format(list_id=list_id)
    try:
        resp = client.get(url, timeout=20, follow_redirects=True)
    except Exception:
        return ""
    if resp.status_code != 200:
        return ""
    urls = set(_APIS_URL_RE.findall(resp.text))
    if not urls:
        time.sleep(polite_sleep)
        return ""
    # 가장 path component가 많은(=풀 endpoint) URL 선택
    chosen = max(urls, key=lambda u: u.count("/"))
    time.sleep(polite_sleep)
    return urlparse(chosen).path or ""


def to_dataset_entry(item: dict[str, Any]) -> dict[str, Any]:
    """API 응답 항목을 우리 인덱스 JSON 스키마로 변환 (operation 단위)."""
    list_id = item.get("list_id", "")
    operation_url = item.get("operation_url", "")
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
        "_operation_url": operation_url,
        "_endpoint_path": operation_url_to_path(operation_url),
        "_request_params_ko": item.get("request_param_nm", ""),
        "_request_params_en": item.get("request_param_nm_en", ""),
        "_response_params_ko": item.get("response_param_nm", ""),
        "_response_params_en": item.get("response_param_nm_en", ""),
    }


def dedupe_by_list_id(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """같은 list_id의 여러 operation entry를 한 entry + operations 배열로 통합.

    entry-level `endpoint_path`는 첫 번째 operation의 path로 자동 채운다.
    데이터셋에 operation이 여럿이고 path가 서로 다른 경우, 각 operation의
    `operation_url`/`endpoint_path`를 보고 사용자가 entry-level 값을 교체할 수
    있도록 operations 배열에도 보존한다.
    """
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
                # 메타데이터 operation_url에서 자동 추출 (첫 operation 기준).
                # operation별로 path가 다르면 operations[*].endpoint_path 참고.
                "endpoint_path": e["_endpoint_path"],
                "required_params": [],
                "optional_params": [],
            }
        else:
            # entry-level endpoint_path가 비어있으면 후속 operation의 값으로 채움
            if not grouped[lid]["endpoint_path"] and e["_endpoint_path"]:
                grouped[lid]["endpoint_path"] = e["_endpoint_path"]
        grouped[lid]["operations"].append({
            "operation_seq": e["_operation_seq"],
            "operation_name": e["_operation_name"],
            "operation_url": e["_operation_url"],
            "endpoint_path": e["_endpoint_path"],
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


def apply_html_fallback(
    entries: list[dict[str, Any]],
    client: httpx.Client,
    cache: dict[str, str],
) -> int:
    """endpoint_path 빈 entries에 대해 활용신청 페이지 HTML에서 추출 시도.

    in-place로 entry["endpoint_path"]를 채운다. cache는 모든 사이트가 공유해서
    같은 list_id를 두 번 fetch하지 않게 한다. 회수된 건수를 반환.
    """
    recovered = 0
    for entry in entries:
        if entry.get("endpoint_path"):
            continue
        list_id = entry.get("id", "")
        if list_id in cache:
            path = cache[list_id]
        else:
            path = fetch_endpoint_from_detail_page(list_id, client)
            cache[list_id] = path
        if path:
            entry["endpoint_path"] = path
            recovered += 1
    return recovered


def drop_uncallable(
    entries: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], int]:
    """endpoint_path 빈 entries 제거. (남은 entries, 제거 카운트) 반환."""
    callable_entries = [e for e in entries if e.get("endpoint_path")]
    return callable_entries, len(entries) - len(callable_entries)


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

    site_entries = {
        "kwater": kwater_entries,
        "nier": nier_entries,
        "sewage": sewage_entries,
        "drought": drought_entries,
        "gims": gims_entries,
        "waterworks": waterworks_entries,
    }

    # 4. HTML fallback — 메타데이터 API의 operation_url이 빈 데이터셋에 대해
    #    활용신청 페이지 HTML에서 endpoint URL 추출 시도. 같은 list_id가 여러
    #    사이트에 등장할 수 있으므로 cache로 중복 fetch 방지.
    print()
    print("[4/5] HTML fallback (endpoint 미등록 데이터셋 회수)...")
    fallback_cache: dict[str, str] = {}
    with httpx.Client(
        headers={
            "User-Agent": _BROWSER_UA,
            "Accept-Language": "ko-KR,ko;q=0.9",
        }
    ) as client:
        for site, entries in site_entries.items():
            empty_before = sum(1 for e in entries if not e.get("endpoint_path"))
            if empty_before == 0:
                continue
            recovered = apply_html_fallback(entries, client, fallback_cache)
            print(
                f"  {site:<10} 빈 {empty_before}건 중 {recovered}건 회수"
            )

    # 5. 호출 불가 entries 제거 (메타데이터 API + HTML fallback 모두 실패한 케이스).
    #    유형 2 (OpenAPI 자체 없음) + 유형 3 (지자체 인벤토리 등록물) 제거.
    print()
    print("[5/5] 호출 불가 데이터셋 제거 (endpoint_path 빈 entries)...")
    for site in list(site_entries.keys()):
        kept, dropped = drop_uncallable(site_entries[site])
        site_entries[site] = kept
        if dropped:
            print(f"  {site:<10} {dropped}건 제거 → {len(kept)} entries 남음")

    # 결과 저장
    print()
    print("=== 인덱스 저장 (호출 가능한 데이터셋만) ===")
    for site, entries in site_entries.items():
        write_index(site, entries)

    print()
    print("완료. 인덱스의 모든 entry는 활용신청 + 키 설정만 하면 즉시 호출됩니다.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
