"""K-water opendata 포털(https://opendata.kwater.or.kr)의 데이터셋 목록을
스크래핑해 `src/water_api_mcp/_data/kwater_index.json`에 저장한다.

TODO (Task 0 완료 후 채워야 함):
- 출처 URL: https://opendata.kwater.or.kr/open/data/list/list.do
- 페이지마다 10건씩 표시되는 SPA. 총 411건.
- 외부에서 호출 가능한 메타데이터 API가 있는지 먼저 확인:
  - 있으면 그 API를 사용
  - 없으면 BeautifulSoup/Playwright로 HTML 페이지를 순회

출력 스키마 (각 엔트리):
{
    "id": "데이터셋 ID (사이트 URL 또는 별도 식별자)",
    "title": "한국수자원공사_xxx",
    "description": "...",
    "category": "수자원" | "수질" | "기타",
    "dataset_type": "API" | "FILE"
}

실행 (Task 0 이후):
    python scripts/scrape_kwater_index.py

전제 의존성: requests / httpx / beautifulsoup4 / (필요 시) playwright.
이 파일은 패키지 의존성으로 들어가지 않는 빌드-타임 유틸리티다.
"""
from __future__ import annotations

import sys


def main() -> int:
    print(
        "scrape_kwater_index.py is a stub. Implement after Task 0 confirms "
        "the K-water portal structure (see file docstring).",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
