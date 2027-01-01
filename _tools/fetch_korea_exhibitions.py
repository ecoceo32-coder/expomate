#!/usr/bin/env python3
"""fetch_korea_exhibitions.py — 코엑스·킨텍스·벡스코 2027 전시회 일정 수집기

data/korea-exhibitions-2027.json 을 만든다. 표준 라이브러리만 쓴다(Python 3.9+).
화면(/korea-exhibitions/)은 이 파일을 읽어 월간 캘린더·목록·상세 팝업을 그린다.

  python3 _tools/fetch_korea_exhibitions.py            # 2027년 1년 치 세 곳 모두
  python3 _tools/fetch_korea_exhibitions.py --year 2027
  python3 _tools/fetch_korea_exhibitions.py --only COEX   # 한 곳만(디버그)

자료 출처 — 세 전시장의 **공식 홈페이지**가 공개한 일정만 담는다. 연례 관행으로 날짜를
추정하거나 다른 사이트의 목록을 섞지 않는다.

  1) COEX  https://www.coex.co.kr/event/full-schedules/  (리스트형, var_page)
     기간 필터 search_start_date~search_end_date 로 2027년과 겹치는 행사를 끝까지 넘긴다.
     목록 분류가 Exhibition 인 행사만 수록한다(Convention·Pop-up/Event 제외).
     상세 페이지(/exhibitions/<slug>/)에서 공식 분야(분야 태그)·주최·주최측 홈페이지를 읽는다.
  2) KINTEX https://www.kintex.com/web/ko/event/list.do  (pageIndex, searchStartDt, searchEndDt)
     분류(전시회)가 전시회인 행사만 수록한다(회의·문화행사 제외).
     상세 페이지(view.do?seq=)에서 장소·주최·홈페이지를 읽는다.
  3) BEXCO https://www.bexco.co.kr/kor/CMS/EventScheduleMgr/list.do  (mCode=MN214, schListType=poster)
     분류가 전시(전시일정)인 행사만 수록한다(회의·이벤트 제외).
     상세 페이지(view.do?...&event_seq=)에서 장소·주최/주관·관람료·홈페이지를 읽는다.

공개 시점 문제
  전시장이 아직 2027년 하반기 일정을 공개하지 않았으면 그만큼만 담긴다. 이 파일의
  as_of·counts 가 그 사실을 그대로 보여 준다(0건을 다른 날짜로 채우지 않는다).
"""

import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
OUT_PATH = os.path.join(ROOT, "data", "korea-exhibitions-2027.json")

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
KST = dt.timezone(dt.timedelta(hours=9))

COEX_LIST = "https://www.coex.co.kr/event/full-schedules/"
KINTEX_LIST = "https://www.kintex.com/web/ko/event/list.do"
KINTEX_VIEW = "https://www.kintex.com/web/ko/event/view.do?seq="
BEXCO_LIST = "https://www.bexco.co.kr/kor/CMS/EventScheduleMgr/list.do"
BEXCO_VIEW = "https://www.bexco.co.kr/kor/CMS/EventScheduleMgr/view.do?mCode=MN214&event_seq="

MAX_PAGES = 40
PAUSE = 0.25

CATEGORIES = ["산업", "IT·AI", "뷰티·식품", "의료·바이오", "모빌리티·에너지", "소비재·기타"]


def log(msg):
    print(msg, file=sys.stderr, flush=True)


def get(url, timeout=40):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        "Accept-Language": "ko-KR,ko;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    return raw.decode("utf-8", errors="ignore")


def clean(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def norm_title(s):
    return re.sub(r"\s+", "", (s or "")).replace("&lt;", "<").replace("&gt;", ">")


# ---------------------------------------------------------------- 분류
# 공식 분야(코엑스 분야 태그) → 화면 분류 6종
FIELD_MAP = {
    "전기/전자/IT": "IT·AI",
    "기계/과학/기술": "산업",
    "건설/건축/인테리어": "산업",
    "의료/건강/스포츠": "의료·바이오",
    "섬유/의류/패션": "소비재·기타",
    "예술/디자인": "소비재·기타",
    "교육/출판": "소비재·기타",
    "금융/재테크": "소비재·기타",
    "환경/에너지": "모빌리티·에너지",
    "농수산/식음료": "뷰티·식품",
}

# 공식 분야만으로는 어색하거나 분야가 비어 있는 행사의 편집 분류(제목 기준).
#   - 분야 태그가 '기타' 이거나 빈 행사, 벡스코·킨텍스(분야 태그 없음)에 쓰인다.
OVERRIDES = {
    "우수급식·외식산업전": "뷰티·식품",
    "서울국제스포츠레저산업전": "소비재·기타",
    "골프엑스포": "소비재·기타",
    "DSK2027": "모빌리티·에너지",
    "FLYASIA2027": "산업",
    "베지노믹스": "뷰티·식품",
    "국제전기전력": "모빌리티·에너지",
    "청소위생": "산업",
}

# (분류, 키워드) — 위에서부터 먼저 맞는 것을 고른다. 제목 → 없으면 소개글로 한 번 더 본다.
KEYWORD_RULES = [
    ("뷰티·식품", ["뷰티", "화장품", "미용", "코스메틱", "식품", "식음료", "커피", "맥주", "와인", "주류",
               "비건", "급식", "외식", "수산", "라면", "프랜차이즈", "제과", "베이커리", "드링크",
               "푸드", "인터참"]),
    ("의료·바이오", ["의료", "병원", "바이오", "헬스", "건강", "치과", "제약", "개원", "한의",
                "중재시술", "관상동맥", "재활", "의약", "메디컬"]),
    ("모빌리티·에너지", ["에너지", "배터리", "전기차", "모빌리티", "자동차", "오토모티브", "그리드",
                   "태양광", "수소", "철도", "보트", "드론", "우주", "항공", "캠핑카", "전력",
                   "발전", "기후", "EV"]),
    ("산업", ["기계", "제조", "건설", "건축", "인테리어", "자동화", "용접", "공구", "포장", "물류",
            "호텔", "공장", "설비", "소재", "화학", "플라스틱", "방산", "방위", "국방", "안전",
            "조경", "빌딩", "주택", "앵커", "조선", "해양"]),
    ("IT·AI", ["AI", "인공지능", "로봇", "소프트웨어", "IT", "반도체", "디스플레이", "양자", "데이터",
               "클라우드", "보안", "통신", "방송", "게임", "ICT", "스마트시티", "전자", "IoT",
               "빅데이터", "인디커넥트"]),
    ("소비재·기타", ["콘텐츠", "아트", "웨딩", "베이비", "펫", "캣", "도서", "불교", "바자", "음악",
                 "콘서트", "가구", "교육", "유학", "도서전"]),
]


def classify(title, official_field, desc=""):
    t = norm_title(title)
    for key, cat in OVERRIDES.items():
        if key in t:
            return cat
    if official_field and official_field in FIELD_MAP:
        return FIELD_MAP[official_field]
    for text in (title or "", desc or ""):
        for cat, words in KEYWORD_RULES:
            for w in words:
                if w.isascii():
                    if re.search(r"(?<![A-Za-z])" + re.escape(w) + r"(?![A-Za-z])", text):
                        return cat
                elif w in text:
                    return cat
    return "소비재·기타"


# ---------------------------------------------------------------- COEX

def collect_coex(year):
    start, end = f"{year}.01.01", f"{year}.12.31"
    items, seen = [], set()
    for page in range(1, MAX_PAGES + 1):
        q = urllib.parse.urlencode({
            "var_page": page, "search_start_date": start, "search_end_date": end, "list_type": "LIST",
        })
        h = get(COEX_LIST + "?" + q)
        found = 0
        for m in re.finditer(r"<li class='BlogPost-item'>(.*?)</li>", h, re.S):
            li = m.group(1)
            a = re.search(r"<a href='([^']+)' class='BlogEventItem-link'>", li)
            t = re.search(r"BlogEventItemCont-tit'>([^<]*)<", li)
            c = re.search(r"BlogEventItemCont-cate[^>]*>([^<]*)<", li)
            d = re.search(r"BlogEventItemCont-date'>([^<]*)<", li)
            hall = re.search(r"BlogEventItemCont-hall'>([^<]*)<", li)
            if not (t and d and c):
                continue
            title = html.unescape(t.group(1)).strip()
            date_txt = d.group(1).strip()
            key = (title, date_txt, hall.group(1).strip() if hall else "")
            if key in seen:
                continue
            seen.add(key)
            found += 1
            if c.group(1).strip() != "Exhibition":
                continue  # Convention·Pop-up/Event 는 전시회가 아니다
            url = html.unescape(a.group(1)).split("?")[0] if a else ""
            items.append({
                "venue": "COEX", "title": title, "date_txt": date_txt,
                "hall": hall.group(1).strip() if hall else "", "url": url,
            })
        if found == 0:
            break
        time.sleep(PAUSE)

    out = []
    for it in items:
        url = it["url"]
        slug = urllib.parse.unquote(url.rstrip("/").split("/")[-1])
        if any(x in slug for x in ("베트남", "하노이", "vina")) or "베트남" in it["hall"]:
            continue  # 코엑스비나가 해외에서 여는 행사 — 한국 전시회가 아니다
        detail = {}
        if url:
            try:
                dh = get(url)
                m = re.search(r'id="EX_DEPT_SECTION"[^>]*>([^<]*)<', dh)
                field = clean(m.group(1)) if m else ""
                m = re.search(r'<a href="([^"]*)"[^>]*class="EventDetailThumbLink-link url"', dh)
                home = html.unescape(m.group(1)) if m else ""
                m = re.search(r"<div class='EventDetailBoxBodyTitle'>주최</div>\s*<div class='EventDetailBoxBodyText'[^>]*>(.*?)</div>", dh, re.S)
                host = clean(m.group(1)) if m else ""
                m = re.search(r"<div class='EventDetailBoxBodyTitle'>행사 소개</div>\s*<div class='EventDetailBoxBodyText'[^>]*>(.*?)</div>", dh, re.S)
                intro = clean(m.group(1))[:300] if m else ""
                detail = {"official_field": "" if field in ("", "기타") else field,
                          "homepage": home, "host": host, "desc": intro}
                time.sleep(PAUSE)
            except Exception as e:  # noqa: BLE001
                log(f"  ! COEX 상세 실패 {url}: {e}")
        it.update(detail)
        out.append(it)
    return out


# ---------------------------------------------------------------- KINTEX

def collect_kintex(year):
    out, seen, page = [], set(), 1
    while page <= MAX_PAGES:
        q = urllib.parse.urlencode({
            "pageIndex": page, "pageUnit": 9,
            "searchStartDt": f"{year}-01-01", "searchEndDt": f"{year + 1}-01-01",
        })
        h = get(KINTEX_LIST + "?" + q)
        found = 0
        for m in re.finditer(r'<div class="grid-frame-cell grid-03">(.*?)</a>\s*</div>', h, re.S):
            blk = m.group(1)
            seq = re.search(r"fnView\('\./view\.do', (\d+)\)", blk)
            sub = re.search(r'class="item-subject">(.*?)</div>', blk, re.S)
            date = re.search(r'class="item-date">(.*?)</div>', blk, re.S)
            lab = re.search(r'event-label-ko">(.*?)</span>', blk)
            cli = re.search(r'class="item-client">(.*?)</div>', blk, re.S)
            if not (seq and sub and date):
                continue
            if seq.group(1) in seen:
                continue
            seen.add(seq.group(1))
            found += 1
            label = lab.group(1).strip() if lab else ""
            if label != "전시회":
                continue  # 회의·문화행사 등
            place = re.sub(r"\s*,\s*", ", ", clean(cli.group(1))) if cli else ""
            place = re.sub(r"(전시홀 \S+)(?=, )", lambda m: m.group(1), place)
            out.append({
                "venue": "KINTEX", "title": clean(sub.group(1)), "date_txt": date.group(1).strip(),
                "hall": re.sub(r"\s+", " ", place).strip(" ,"),
                "url": KINTEX_VIEW + seq.group(1),
            })
        if found == 0:
            break
        page += 1
        time.sleep(PAUSE)

    for it in out:
        try:
            dh = get(it["url"])
            body = dh
            m = re.search(r"<div[^>]*class=\"[^\"]*(?:view|detail)[^\"]*\"[^>]*>", body)
            txt = clean(body)
            m = re.search(r"홈페이지\s*/?\s*([A-Za-z0-9][^\s]*\.[^\s]+)", txt)
            if m and "kintex" not in m.group(1).lower():
                it["homepage"] = m.group(1) if m.group(1).startswith("http") else "http://" + m.group(1)
            m = re.search(r"주\s*최\s*(?:/\s*)?(.*?)\s*(?:장\s*소|위치안내)", txt)
            if m and m.group(1).strip():
                it["host"] = m.group(1).strip()
            time.sleep(PAUSE)
        except Exception as e:  # noqa: BLE001
            log(f"  ! KINTEX 상세 실패 {it['url']}: {e}")
    return out


# ---------------------------------------------------------------- BEXCO

def collect_bexco(year):
    out, seen, page = [], set(), 1
    while page <= MAX_PAGES:
        q = urllib.parse.urlencode({
            "mCode": "MN214", "page": page, "searchID": "sch005", "schListType": "poster",
            "schStartDate": f"{year}-01-01", "schEndDate": f"{year}-12-31",
        })
        h = get(BEXCO_LIST + "?" + q)
        found = 0
        for m in re.finditer(r'<li>\s*<a href="([^"]*event_seq=(\d+))">(.*?)</a>\s*</li>', h, re.S):
            blk = m.group(3)
            subj = re.search(r'class="subject">(.*?)</span>', blk, re.S)
            date = re.search(r'class="date">(.*?)</span>', blk, re.S)
            place = re.search(r'class="place">(.*?)</span>', blk, re.S)
            icon = re.search(r'class="eventIcon[^"]*">(.*?)</span>', blk)
            if m.group(2) in seen:
                continue
            seen.add(m.group(2))
            found += 1
            kind = icon.group(1).strip() if icon else ""
            if kind != "전시":
                continue  # 회의·이벤트
            out.append({
                "venue": "BEXCO", "title": clean(subj.group(1)) if subj else "",
                "date_txt": clean(date.group(1)) if date else "",
                "hall": clean(place.group(1)) if place else "",
                "url": BEXCO_VIEW + m.group(2),
            })
        if found == 0:
            break
        page += 1
        time.sleep(PAUSE)

    for it in out:
        try:
            dh = get(it["url"])
            txt = clean(dh)
            m = re.search(r"홈페이지\s*(https?://[^\s]+)", txt)
            if m and "bexco.co.kr" not in m.group(1):
                it["homepage"] = m.group(1)
            m = re.search(r"주최/주관\s*(.*?)\s*(?:관람료|홈페이지)", txt)
            if m:
                it["host"] = m.group(1).strip()
            m = re.search(r"관람료\s*(.*?)\s*(?:홈페이지|D-day)", txt)
            if m:
                it["fee"] = m.group(1).strip()[:60]
            time.sleep(PAUSE)
        except Exception as e:  # noqa: BLE001
            log(f"  ! BEXCO 상세 실패 {it['url']}: {e}")
    return out


# ---------------------------------------------------------------- 공통

DATE_RE = re.compile(r"(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})")


def parse_range(date_txt):
    d = DATE_RE.findall(date_txt or "")
    if len(d) < 2:
        return None, None
    a = "%04d-%02d-%02d" % tuple(int(x) for x in d[0])
    b = "%04d-%02d-%02d" % tuple(int(x) for x in d[1])
    return a, b


VENUES = [
    {"id": "COEX", "name": "코엑스", "en": "COEX", "city": "서울 삼성동",
     "site": "https://www.coex.co.kr/event/full-schedules/", "site_name": "코엑스 행사 일정"},
    {"id": "KINTEX", "name": "킨텍스", "en": "KINTEX", "city": "고양 일산",
     "site": "https://www.kintex.com/web/ko/event/clist.do", "site_name": "킨텍스 전체 일정"},
    {"id": "BEXCO", "name": "벡스코", "en": "BEXCO", "city": "부산 해운대",
     "site": "https://www.bexco.co.kr/kor/CMS/EventScheduleMgr/list.do?mCode=MN214", "site_name": "벡스코 행사일정"},
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=2027)
    ap.add_argument("--only", choices=["COEX", "KINTEX", "BEXCO"])
    ap.add_argument("--out", default=OUT_PATH)
    args = ap.parse_args()
    year = args.year

    raw = []
    if args.only in (None, "COEX"):
        log("· COEX (coex.co.kr 행사 일정)")
        r = collect_coex(year)
        log(f"  → {len(r)}건")
        raw += r
    if args.only in (None, "KINTEX"):
        log("· KINTEX (kintex.com 행사 일정)")
        r = collect_kintex(year)
        log(f"  → {len(r)}건")
        raw += r
    if args.only in (None, "BEXCO"):
        log("· BEXCO (bexco.co.kr 행사일정)")
        r = collect_bexco(year)
        log(f"  → {len(r)}건")
        raw += r

    items, bad = [], 0
    for it in raw:
        start, end = parse_range(it.get("date_txt"))
        if not start or not end:
            bad += 1
            continue
        if start < f"{year}-01-01" or start > f"{year}-12-31":
            continue  # 2027년에 시작하는 전시회만
        desc = it.get("desc", "")
        items.append({
            "id": "",
            "venue": it["venue"],
            "title": it["title"],
            "start_date": start,
            "end_date": end,
            "hall": it.get("hall", ""),
            "category": classify(it["title"], it.get("official_field", ""), desc),
            "url": it.get("url", ""),
            "homepage": it.get("homepage", ""),
            "host": it.get("host", ""),
            "official_field": it.get("official_field", ""),
        })
    items.sort(key=lambda x: (x["start_date"], x["venue"], x["title"]))
    seq = {}
    for x in items:
        seq[x["venue"]] = seq.get(x["venue"], 0) + 1
        x["id"] = f"{x['venue']}-{year}-{seq[x['venue']]:03d}"

    counts = {v["id"]: sum(1 for x in items if x["venue"] == v["id"]) for v in VENUES}
    counts = {"total": len(items), **counts}
    months = {f"{m:02d}": sum(1 for x in items if x["start_date"][5:7] == f"{m:02d}") for m in range(1, 13)}

    now = dt.datetime.now(KST)
    payload = {
        "updated_at": now.isoformat(timespec="seconds"),
        "as_of": now.date().isoformat(),
        "year": year,
        "note": f"코엑스·킨텍스·벡스코 공식 홈페이지 공개 일정 기준(기준일: {now.date().isoformat()}) · 매주 월요일 자동 갱신",
        "basis": "각 전시장 공식 홈페이지의 전시회 일정만 수록했습니다. 공연·회의·문화행사는 제외했습니다.",
        "sources": [{"id": v["id"], "name": v["name"], "site_name": v["site_name"], "site": v["site"]} for v in VENUES],
        "venues": VENUES,
        "categories": CATEGORIES,
        "counts": counts,
        "months": months,
        "items": items,
    }
    tmp = args.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    os.replace(tmp, args.out)
    log(f"저장: {args.out} · 총 {counts['total']}건 {counts} · 월별 {months} · 날짜파싱 실패 {bad}")


if __name__ == "__main__":
    main()
