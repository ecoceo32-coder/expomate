#!/usr/bin/env python3
"""build_korea_exhibitions.py — /korea-exhibitions/ 페이지의 정적 블록을 다시 쓴다

data/korea-exhibitions-2027.json 을 읽어 korea-exhibitions/index.html 안의 두 표식 사이를 채운다.

  <!-- KX_JSONLD:START -->  … ItemList / Event JSON-LD (검색·GEO 용 정적 구조화 데이터)
  <!-- KX_STATUS:START -->  … 기준일 시점 공개 범위 안내 문단(전시장별 공개 월·건수)

주간 갱신이 data/korea-exhibitions-2027.json 을 새로 쓴 뒤 이 스크립트를 한 번 돌리면
화면의 정적 문구와 구조화 데이터도 데이터와 함께 맞춰진다.
화면의 캘린더·목록·팝업은 실행 시점에 data JSON 을 그대로 읽어 그린다.

  python3 _tools/build_korea_exhibitions.py
"""

import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
DATA = os.path.join(ROOT, "data", "korea-exhibitions-2027.json")
PAGE = os.path.join(ROOT, "korea-exhibitions", "index.html")

VENUE_NAME = {
    "COEX": "코엑스(COEX)",
    "KINTEX": "킨텍스(KINTEX)",
    "BEXCO": "벡스코(BEXCO)",
}
VENUE_SHORT = {"COEX": "코엑스", "KINTEX": "킨텍스", "BEXCO": "벡스코"}
VENUE_CITY = {"COEX": "서울 삼성동", "KINTEX": "경기 고양 일산", "BEXCO": "부산 해운대"}


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def jsonld(payload):
    items = payload["items"]
    events = []
    for i, it in enumerate(items, 1):
        ev = {
            "@type": "Event",
            "name": it["title"],
            "startDate": it["start_date"],
            "endDate": it["end_date"],
            "eventStatus": "https://schema.org/EventScheduled",
            "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
            "location": {
                "@type": "Place",
                "name": VENUE_NAME.get(it["venue"], it["venue"]) + (f" · {it['hall']}" if it.get("hall") else ""),
                "address": {"@type": "PostalAddress", "addressLocality": VENUE_CITY.get(it["venue"], ""), "addressCountry": "KR"},
            },
            "url": it.get("url") or "https://expomate.co.kr/korea-exhibitions/",
        }
        if it.get("host"):
            ev["organizer"] = {"@type": "Organization", "name": it["host"]}
        events.append({"@type": "ListItem", "position": i, "item": ev})
    doc = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "@id": "https://expomate.co.kr/korea-exhibitions/#itemlist",
        "name": f"{payload.get('year', 2027)} 한국 전시회 일정 — 코엑스·킨텍스·벡스코",
        "description": f"각 전시장 공식 홈페이지 공개 기준({payload.get('as_of')}) 수집한 {payload.get('year', 2027)}년 전시회 일정입니다.",
        "numberOfItems": len(events),
        "itemListOrder": "https://schema.org/ItemListOrderAscending",
        "itemListElement": events,
    }
    return ('<script type="application/ld+json" id="kx-itemlist-ld">\n'
            + json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
            + "\n</script>")


def status_html(payload):
    items = payload["items"]
    year = payload.get("year", 2027)
    as_of = payload.get("as_of", "")
    counts = payload.get("counts", {})
    months = payload.get("months", {})
    parts = []

    parts.append(
        f'<p><strong>{esc(as_of)}</strong> 기준 세 전시장 공식 홈페이지에 공개된 {year}년 전시회는 모두 '
        f'<strong>{counts.get("total", len(items))}건</strong>입니다'
        f'(코엑스 {counts.get("COEX", 0)}건 · 킨텍스 {counts.get("KINTEX", 0)}건 · 벡스코 {counts.get("BEXCO", 0)}건). '
        + "월별로는 " + ", ".join(f"{int(m)}월 {months.get(m, 0)}건" for m in sorted(months)) + "입니다.</p>"
    )

    venue_lines = []
    for v in ("COEX", "KINTEX", "BEXCO"):
        rows = [x for x in items if x["venue"] == v]
        by_month = {}
        for x in rows:
            by_month[x["start_date"][5:7]] = by_month.get(x["start_date"][5:7], 0) + 1
        if len(by_month) >= 12:
            venue_lines.append(f"{VENUE_SHORT[v]}는 {year}년 1~12월 일정이 모두 공개되어 있습니다.")
        elif not rows:
            venue_lines.append(f"{VENUE_SHORT[v]}는 아직 {year}년 일정이 공개되지 않았습니다.")
        else:
            desc = ", ".join(f"{int(m)}월 {by_month[m]}건" for m in sorted(by_month))
            venue_lines.append(
                f"{VENUE_SHORT[v]}는 {len(rows)}건({desc})만 공개되어 있고 나머지 월은 아직 공식 사이트에 올라오지 않았습니다."
            )
    parts.append("<p>" + " ".join(esc(s) for s in venue_lines) +
                 " 공개되지 않은 일정은 다른 날짜로 채우지 않고 비워 두며, 매주 월요일 갱신 때 새로 공개된 일정을 더합니다.</p>")
    parts.append("<p>각 전시장 공식 분류가 전시회인 일정만 담았습니다(공연·회의·문화행사 제외). 일정과 장소는 주최 측 사정으로 바뀔 수 있으니 방문 전에 공식 페이지를 다시 확인해 주세요.</p>")
    return "\n        ".join(parts)


def replace_block(html, name, body):
    start = f"<!-- {name}:START -->"
    end = f"<!-- {name}:END -->"
    pat = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if not pat.search(html):
        raise SystemExit(f"표식을 찾지 못했습니다: {name}")
    return pat.sub(lambda m: start + "\n" + body + "\n" + end, html, count=1)


def main():
    with open(DATA, encoding="utf-8") as f:
        payload = json.load(f)
    with open(PAGE, encoding="utf-8") as f:
        html = f.read()
    html = replace_block(html, "KX_JSONLD", jsonld(payload))
    html = replace_block(html, "KX_STATUS", status_html(payload))
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"갱신: {PAGE} · 항목 {len(payload['items'])}건 · 기준일 {payload.get('as_of')}")


if __name__ == "__main__":
    main()
