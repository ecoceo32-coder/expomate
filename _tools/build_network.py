#!/usr/bin/env python3
"""data/coordinators.json → data/network.json (코디·통역 글로벌 네트워크 국가 집계).

지도·국기 카드(assets/js/network.js)가 읽는 공개 통계 파일이다.
개인정보(이름·연락처·이메일·생년월일·성별)는 담지 않는다.
국가는 '거주 지역'(region) 문자열을 기준으로 분류한다.

사용:
    python3 _tools/build_network.py
"""
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "coordinators.json"
OUT = ROOT / "data" / "network.json"

# ISO 3166-1 alpha-2 (국기 파일 이름 assets/flags/{code}.svg 와 같다)
COUNTRIES = {
    "kr": {"name": "대한민국", "nameEn": "South Korea", "id": "410", "anchor": [127.8, 36.4], "native": "한국어"},
    "us": {"name": "미국", "nameEn": "United States", "id": "840", "anchor": [-98.5, 39.5], "native": "영어"},
    "sg": {"name": "싱가포르", "nameEn": "Singapore", "id": "702", "anchor": [103.82, 1.35], "native": "영어"},
    "de": {"name": "독일", "nameEn": "Germany", "id": "276", "anchor": [10.4, 51.2], "native": "독일어"},
    "th": {"name": "태국", "nameEn": "Thailand", "id": "764", "anchor": [101.0, 15.2], "native": "태국어"},
    "cn": {"name": "중국", "nameEn": "China", "id": "156", "anchor": [104.5, 35.5], "native": "중국어"},
    "ae": {"name": "아랍에미리트", "nameEn": "United Arab Emirates", "id": "784", "anchor": [54.2, 23.9], "native": "아랍어"},
    "vn": {"name": "베트남", "nameEn": "Vietnam", "id": "704", "anchor": [106.6, 16.5], "native": "베트남어"},
    "es": {"name": "스페인", "nameEn": "Spain", "id": "724", "anchor": [-3.6, 40.2], "native": "스페인어"},
    "tw": {"name": "대만", "nameEn": "Taiwan", "id": "158", "anchor": [121.0, 23.8], "native": "중국어"},
    "cz": {"name": "체코", "nameEn": "Czechia", "id": "203", "anchor": [15.4, 49.8], "native": "체코어"},
    "ar": {"name": "아르헨티나", "nameEn": "Argentina", "id": "032", "anchor": [-64.5, -35.0], "native": "스페인어"},
    "jp": {"name": "일본", "nameEn": "Japan", "id": "392", "anchor": [138.0, 36.2], "native": "일본어"},
}

KR_PREFIXES = ("서울", "경기", "인천", "부산", "대구", "대전", "광주", "울산", "세종",
               "강원", "충북", "충남", "전북", "전남", "경북", "경남", "제주", "한국")

PREFIX_COUNTRY = [
    ("미국", "us"), ("싱가포르", "sg"), ("독일", "de"), ("태국", "th"), ("중국", "cn"),
    ("아랍에미리트", "ae"), ("베트남", "vn"), ("스페인", "es"), ("대만", "tw"),
    ("체코", "cz"), ("아르헨티나", "ar"), ("일본", "jp"),
]

# 미국 도시 분류 (위에서부터 먼저 맞는 것)
US_CITIES = [
    (("라스베이거스", "헨더슨"), "라스베이거스"),
    (("솔트레이크시티", "유타"), "솔트레이크시티"),
    (("뉴저지·뉴욕",), "뉴욕"),
    (("뉴욕",), "뉴욕"),
    (("뉴저지",), "뉴저지"),
    (("로스앤젤레스",), "로스앤젤레스"),
    (("오렌지카운티",), "오렌지카운티"),
    (("롱비치",), "롱비치"),
    (("샌디에이고",), "샌디에이고"),
    (("샌프란시스코",), "샌프란시스코"),
    (("시카고",), "시카고"),
    (("로렌스빌",), "애틀랜타"),
    (("댈러스",), "댈러스"),
    (("비버턴",), "포틀랜드"),
    (("미시간",), "미시간"),
    (("캘리포니아",), "캘리포니아"),
]

# 도시 좌표(위경도) — 지도 핀용. 없는 도시는 생략한다.
CITY_COORDS = {
    "서울": [126.98, 37.57], "경기": [127.05, 37.35], "인천": [126.70, 37.46],
    "부산": [129.07, 35.18], "대구": [128.60, 35.87], "대전": [127.38, 36.35],
    "전주": [127.15, 35.82], "거제": [128.62, 34.88],
    "라스베이거스": [-115.14, 36.17], "솔트레이크시티": [-111.89, 40.76],
    "뉴욕": [-74.00, 40.71], "뉴저지": [-74.17, 40.74], "로스앤젤레스": [-118.24, 34.05],
    "오렌지카운티": [-117.85, 33.72], "롱비치": [-118.19, 33.77], "샌디에이고": [-117.16, 32.72],
    "샌프란시스코": [-122.42, 37.77], "시카고": [-87.63, 41.88], "애틀랜타": [-83.99, 33.96],
    "댈러스": [-96.80, 32.78], "포틀랜드": [-122.68, 45.52], "미시간": [-84.55, 43.55],
    "캘리포니아": [-119.42, 36.78],
    "싱가포르": [103.82, 1.35], "뮌헨": [11.58, 48.14], "슈투트가르트": [9.18, 48.78],
    "쾰른": [6.96, 50.94], "함부르크": [9.99, 53.55],
    "방콕": [100.50, 13.75], "치앙마이": [98.99, 18.79], "코사무이": [100.06, 9.51],
    "광저우": [113.26, 23.13], "선전": [114.06, 22.54], "칭다오": [120.38, 36.07], "중국 전역": [104.5, 35.5],
    "두바이": [55.27, 25.20], "아부다비": [54.37, 24.45],
    "호치민": [106.66, 10.76], "베트남": [106.0, 16.0],
    "마드리드": [-3.70, 40.42], "바르셀로나": [2.17, 41.39],
    "타이베이": [121.56, 25.03], "타이중": [120.68, 24.15],
    "체코": [15.47, 49.82], "부에노스아이레스": [-58.38, -34.60],
    "교토·오사카·고베": [135.50, 34.99],
}

# 경력·지역 문구에서 읽는 언어 (대표 표현만)
LANG_PATTERNS = [
    ("영어", re.compile(r"영어|TOEIC|TOEFL|OPIC|OPIc|IELTS|토익|토플|오픽")),
    ("일본어", re.compile(r"일본어|JLPT|JPT")),
    ("중국어", re.compile(r"중국어|HSK|한어|광둥어")),
    ("스페인어", re.compile(r"스페인어|DELE")),
    ("독일어", re.compile(r"독일어|Goethe|DSH")),
    ("태국어", re.compile(r"태국어")),
    ("베트남어", re.compile(r"베트남어")),
    ("프랑스어", re.compile(r"프랑스어|DELF")),
    ("아랍어", re.compile(r"아랍어")),
    ("러시아어", re.compile(r"러시아어")),
]

UNKNOWN_CITY = "지역 미기재"


def country_code(region: str):
    r = (region or "").strip()
    for p in KR_PREFIXES:
        if r.startswith(p):
            return "kr"
    for p, code in PREFIX_COUNTRY:
        if r.startswith(p):
            return code
    # 알 수 없는 지역은 대한민국으로 단정하지 않고 None
    return None


def city_name(code: str, region: str) -> str:
    r = (region or "").strip()
    if code == "kr":
        if r.startswith("서울") or r.startswith("한국 서울"):
            return "서울"
        if r.startswith("경기"):
            return "경기"
        if r.startswith("인천") or r.startswith("한국 인천"):
            return "인천"
        for city in ("부산", "대구", "대전", "광주", "울산", "세종"):
            if r.startswith(city):
                return city
        if r.startswith("전북"):
            return "전주"
        if r.startswith("경남"):
            return "거제"
        if r.startswith("한국"):
            return "서울"
        return UNKNOWN_CITY
    if code == "us":
        for keys, city in US_CITIES:
            if any(k in r for k in keys):
                return city
        return UNKNOWN_CITY
    if code == "sg":
        return "싱가포르"
    if code == "de":
        for city in ("뮌헨", "슈투트가르트", "쾰른", "함부르크"):
            if city in r:
                return city
        return UNKNOWN_CITY
    if code == "th":
        if "방콕" in r:
            return "방콕"
        if "치앙마이" in r:
            return "치앙마이"
        if "코사무이" in r:
            return "코사무이"
        return UNKNOWN_CITY
    if code == "cn":
        if "광저우" in r:
            return "광저우"
        if "선전" in r:
            return "선전"
        if "칭다오" in r:
            return "칭다오"
        if "전역" in r:
            return "중국 전역"
        return UNKNOWN_CITY
    if code == "ae":
        if "두바이" in r:
            return "두바이"
        if "아부다비" in r:
            return "아부다비"
        return UNKNOWN_CITY
    if code == "vn":
        return "호치민" if "호치민" in r else "베트남"
    if code == "es":
        if "바르셀로나" in r:
            return "바르셀로나"
        if "마드리드" in r:
            return "마드리드"
        return UNKNOWN_CITY
    if code == "tw":
        if "타이베이" in r:
            return "타이베이"
        if "타이중" in r:
            return "타이중"
        return UNKNOWN_CITY
    if code == "cz":
        return "체코"
    if code == "ar":
        return "부에노스아이레스"
    if code == "jp":
        if "교토" in r or "오사카" in r or "고베" in r:
            return "교토·오사카·고베"
        return UNKNOWN_CITY
    return UNKNOWN_CITY


def languages_of(people):
    """국가별 가능 언어 — 국민 언어 + 경력·지역 문구에서 확인된 언어 (많이 나온 순).
    등록 인력은 모두 한국어 기반 코디·통역 인력이므로 한국어를 맨 앞에 둔다."""
    counts = {}
    native = people[0]["_native"]
    for p in people:
        blob = (p.get("career", "") + " " + p.get("region", ""))
        for lang, rx in LANG_PATTERNS:
            if rx.search(blob):
                counts[lang] = counts.get(lang, 0) + 1
    rest = [l for l, _ in sorted(counts.items(), key=lambda x: (-x[1], x[0])) if l not in ("한국어", native)]
    ordered = ["한국어"]
    if native != "한국어":
        ordered.append(native)
    ordered += rest
    return ordered


def aggregate(people):
    buckets = {}
    for p in people:
        code = country_code(p.get("region", ""))
        if not code:
            continue
        b = buckets.setdefault(code, {"total": 0, "cities": {}, "roles": {}, "people": []})
        b["total"] += 1
        b["people"].append(p)
        city = city_name(code, p.get("region", ""))
        b["cities"][city] = b["cities"].get(city, 0) + 1
        role = p.get("role") or ""
        role = role if role in ("코디", "통역", "코디·통역") else "미구분"
        b["roles"][role] = b["roles"].get(role, 0) + 1

    rows = []
    for code, b in buckets.items():
        meta = COUNTRIES[code]
        cities = [
            {"name": n, "count": c, "coord": CITY_COORDS.get(n)}
            for n, c in sorted(b["cities"].items(), key=lambda x: (-x[1], x[0]))
        ]
        for p in b["people"]:
            p["_native"] = meta["native"]
        langs = languages_of(b["people"])
        for p in b["people"]:
            p.pop("_native", None)
        rows.append({
            "code": code,
            "name": meta["name"],
            "nameEn": meta["nameEn"],
            "iso": meta["id"],
            "anchor": meta["anchor"],
            "flag": "assets/flags/%s.svg" % code,
            "total": b["total"],
            "cities": cities,
            "languages": langs[:4],
            "roles": {k: b["roles"].get(k, 0) for k in ("코디", "통역", "코디·통역", "미구분")},
        })

    rows.sort(key=lambda r: (-r["total"], r["name"]))
    return rows


def build(data):
    people = data.get("people", [])
    rows = aggregate(people)
    total_people = sum(r["total"] for r in rows)
    known_cities = set()
    for r in rows:
        for c in r["cities"]:
            if c["name"] != UNKNOWN_CITY:
                known_cities.add((r["code"], c["name"]))
    roles = {"코디": 0, "통역": 0, "코디·통역": 0, "미구분": 0}
    for r in rows:
        for k, v in r["roles"].items():
            roles[k] += v
    out = {
        "updated": data.get("updated", ""),
        "source": "data/coordinators.json",
        "basis": "거주 지역 기준 · 개인정보 미포함(국가·도시·인원·언어·역할 통계만)",
        "total": total_people,
        "countryCount": len(rows),
        "cityCount": len(known_cities),
        "groups": {
            "domestic": sum(1 for p in people if p.get("group") == "domestic"),
            "us": sum(1 for p in people if p.get("group") == "us"),
        },
        "roles": roles,
        "roleKnown": roles["코디"] + roles["통역"] + roles["코디·통역"],
        "countries": rows,
    }
    return out


# ---------------------------------------------------------------------------
# HTML 섹션 (index.html · coordinators.html 공용)
# ---------------------------------------------------------------------------
SECTION_START = "<!-- NETWORK:START -->"
SECTION_END = "<!-- NETWORK:END -->"


def esc(value):
    return html.escape(str(value if value is not None else ""), quote=True)


def cities_short(country, n=3):
    names = [f"{c['name']} {c['count']}" for c in country["cities"][:n]]
    rest = len(country["cities"]) - n
    text = " · ".join(names)
    if rest > 0:
        text += f" 외 {rest}"
    return text


def _kpi(label, value, unit, sub):
    return (
        '        <li class="wm-kpi">\n'
        f'          <span class="wm-kpi-label">{esc(label)}</span>\n'
        f'          <strong class="wm-kpi-value">{esc(value)}<small>{esc(unit)}</small></strong>\n'
        f'          <span class="wm-kpi-sub">{esc(sub)}</span>\n'
        '        </li>\n'
    )


def _card(country, max_total, action):
    pct = round(country["total"] * 100.0 / max_total, 1)
    langs = " · ".join(country["languages"][:4])
    inner = (
        '          <span class="wm-card-head">\n'
        f'            <img class="wm-flag" src="{esc(country["flag"])}" alt="{esc(country["name"])} 국기" width="38" height="27" loading="lazy">\n'
        '            <span class="wm-card-title">'
        f'<span class="wm-card-name">{esc(country["name"])}</span>'
        f'<span class="wm-card-en">{esc(country["nameEn"])}</span>'
        '</span>\n'
        f'            <span class="wm-card-count">{country["total"]}<small>명</small></span>\n'
        '          </span>\n'
        f'          <span class="wm-card-bar" aria-hidden="true"><i style="width:{pct}%"></i></span>\n'
        f'          <span class="wm-card-meta">{esc(cities_short(country, 3))}</span>\n'
        f'          <span class="wm-card-langs">{esc(langs)}</span>\n'
    )
    if action == "link":
        href = f"coordinators.html?country={country['code']}#coord-filter"
        return (
            f'        <a class="wm-card" href="{esc(href)}" data-country="{esc(country["code"])}" '
            f'aria-label="{esc(country["name"])} {country["total"]}명 — 인력 게시판에서 보기">\n'
            f"{inner}"
            "        </a>\n"
        )
    return (
        f'        <button type="button" class="wm-card" data-country="{esc(country["code"])}" aria-pressed="false" '
        f'aria-label="{esc(country["name"])} {country["total"]}명 — 인력 게시판에서 보기">\n'
        f"{inner}"
        "        </button>\n"
    )


def section_html(net, action="filter"):
    countries = net["countries"]
    max_total = max((c["total"] for c in countries), default=1)
    roles = net["roles"]
    groups = net.get("groups", {})
    updated = net.get("updated", "")
    if action == "link":
        lead = ("엑스포메이트에 등록된 코디·통역 인력 %d명의 거주 지역을 기준으로 정리한 글로벌 네트워크입니다. "
                "지도나 국가 카드를 누르면 그 국가의 인력 게시판으로 바로 이동합니다.") % net["total"]
        hint = "국가를 누르면 해당 국가의 인력 게시판으로 이동합니다"
        detail_hint = "지도나 국가 카드를 누르면 그 국가의 인력 게시판으로 바로 이동합니다."
    else:
        lead = ("엑스포메이트에 등록된 코디·통역 인력 %d명의 거주 지역을 기준으로 정리한 글로벌 네트워크입니다. "
                "지도나 국가 카드를 누르면 그 국가의 인력만 인력 게시판에서 바로 볼 수 있습니다.") % net["total"]
        hint = "국가를 누르면 해당 국가의 인력만 아래 게시판에서 볼 수 있습니다"
        detail_hint = "지도나 국가 카드를 누르면 해당 국가의 인력만 아래 인력 게시판에서 볼 수 있습니다."

    top3 = " · ".join(f"{c['name']} {c['total']}명" for c in countries[:3])
    foot = ""
    if action == "link":
        foot = ('        <div class="wm-foot">\n'
                '          <a class="btn btn-outline" href="coordinators.html#network">코디·통역 인력 게시판 전체 보기</a>\n'
                '        </div>\n')

    kpis = (
        _kpi("등록 인원", net["total"], "명", "코디·통역 인력")
        + _kpi("커버 국가", net["countryCount"], "개국", "거주 지역 기준")
        + _kpi("활동 지역", net["cityCount"], "곳", "도시·지역")
        + _kpi("분야 확인", net["roleKnown"], "명",
               "코디 %d · 통역 %d · 코디·통역 %d" % (roles["코디"], roles["통역"], roles["코디·통역"]))
    )
    cards = "".join(_card(c, max_total, action) for c in countries)

    lines = [
        f'  <section class="wm-section" id="network" aria-labelledby="wm-title" data-network="{action}">',
        '    <div class="container">',
        '      <div class="wm-head">',
        '        <p class="eyebrow"><span class="dot"></span> 글로벌 네트워크</p>',
        f'        <h2 id="wm-title">코디·통역 인력, <span class="wm-hl">{net["countryCount"]}개국 {net["cityCount"]}개 지역</span>에서 활동합니다</h2>',
        f'        <p class="wm-lead">{esc(lead)}</p>',
        '      </div>',
        '      <ul class="wm-kpis">',
        kpis.rstrip("\n"),
        '      </ul>',
        '      <div class="wm-board">',
        '        <div class="wm-stage" data-wm-stage>',
        '          <div class="wm-loading">세계 지도를 불러오는 중입니다.</div>',
        '        </div>',
        '        <div class="wm-legend">',
        '          <span class="wm-legend-key"><i></i>색이 진할수록 인원이 많습니다</span>',
        f'          <span class="wm-legend-hint">{esc(hint)}</span>',
        '        </div>',
        '        <div class="wm-detail" data-wm-detail>',
        '          <div class="wm-detail-main">',
        f'            <p class="wm-detail-hint">{esc(detail_hint)}</p>',
        f'            <div class="wm-detail-meta"><span><b>가장 많은 국가</b> {esc(top3)}</span></div>',
        '          </div>',
        '        </div>',
        '      </div>',
        '      <div class="wm-cards-title">',
        '        <h3>국가별 국기와 인원</h3>',
        f'        <span>{net["countryCount"]}개국 · {net["total"]}명 · {esc(updated)} 기준</span>',
        '      </div>',
        '      <div class="wm-cards" role="list">',
        cards.rstrip("\n"),
        '      </div>',
        f'      <p class="wm-note">기준일 {esc(updated)} · 엑스포메이트에 등록된 코디·통역 인력 {net["total"]}명을 거주 지역으로 나눈 자체 집계입니다. '
        f'국내·미주 구분(국내 {groups.get("domestic", 0)}명 · 미주 {groups.get("us", 0)}명)은 인력 게시판의 표를 따릅니다. '
        '이름·연락처 등 개인정보는 표시하지 않습니다.</p>',
    ]
    if foot:
        lines.append(foot.rstrip("\n"))
    lines += [
        '    </div>',
        '  </section>',
    ]
    return "\n".join(lines) + "\n"


def inject_index(net, path=None):
    """index.html 의 <!-- NETWORK:START --> ~ <!-- NETWORK:END --> 사이를 다시 쓴다."""
    target = Path(path) if path else (ROOT / "index.html")
    text = target.read_text(encoding="utf-8")
    pattern = re.compile(r"[ \t]*" + re.escape(SECTION_START) + r".*?" + re.escape(SECTION_END), re.S)
    if not pattern.search(text):
        raise SystemExit("index.html에 NETWORK 마커가 없습니다")
    block = "  " + SECTION_START + "\n" + section_html(net, "link") + "  " + SECTION_END
    new = pattern.sub(lambda m: block, text, count=1)
    if new == text:
        return False
    target.write_text(new, encoding="utf-8")
    return True


def write_json(out, path=None):
    target = Path(path) if path else OUT
    target.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    out = build(data)
    write_json(out)
    print("OK data/network.json: %d명 · %d개국 · %d개 도시" % (out["total"], out["countryCount"], out["cityCount"]))
    for r in out["countries"]:
        print("  %-6s %3d명  %s" % (r["code"], r["total"], ", ".join("%s %d" % (c["name"], c["count"]) for c in r["cities"])))
    missing = len(data.get("people", [])) - out["total"]
    if missing:
        print("WARN 국가 분류 실패 %d명" % missing)
    changed = inject_index(out)
    print("index.html 네트워크 섹션 " + ("갱신" if changed else "변경 없음"))
    # coordinators.html 도 같은 데이터로 다시 만들기 위해 빌드 스크립트를 부른다
    script = ROOT / "_tools" / "build_coordinators.py"
    if script.exists():
        subprocess.run([sys.executable, str(script)], check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
