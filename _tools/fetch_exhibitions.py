#!/usr/bin/env python3
"""fetch_exhibitions.py — 국내·해외 전시회 일정 수집기

data/exhibitions.json 을 만든다. 표준 라이브러리만 쓴다(Python 3.9+).

  python3 _tools/fetch_exhibitions.py                # 오늘 이후 12개월 자동 수집
  python3 _tools/fetch_exhibitions.py --months 12    # 수집 기간(개월)
  python3 _tools/fetch_exhibitions.py --quick        # 국내 1개월·해외 1페이지만(연결 점검용)
  python3 _tools/fetch_exhibitions.py --only domestic

종료 전시회 제외
  실행 당일(KST) 기준으로 이미 끝난 전시회(end < 오늘)는 국내·해외 모두 목록에서 뺀다.
  --only domestic/overseas 로 한쪽만 받을 때도 기존 파일에서 물려받는 반대쪽에 같은 필터를 건다.
  단 data/global_top10_2027.json 에서 온 2027 글로벌 10대 전시회(source "ExpoMate" · id "GT10-")는
  날짜와 상관없이 그대로 둔다.

자료 출처
  1) 국내 — 한국전시산업진흥회(AKEI) 국내전시일정
     https://www.akei.or.kr/bbs/board.php?bo_table=schedule&searchYear=YYYY&searchMonth=MM
     월별 목록을 페이지 끝까지 넘기며 상세표(전시회명 한글/영문/약칭, 주최, 기간, 장소, 전시분야, 홈페이지)를 파싱한다.
  2) 해외 — KOTRA 글로벌 전시 플랫폼(GEP) 해외전시회
     POST https://www.gep.or.kr/gept/ovrss/exbi/exbiInfo/selectOvrssExbiInfoList.do
     (opmtPdStrDe, opmtPdEndDe, pageNumber, rowsPerPage, asc, prtpcoCnt)
     GEP는 1년 이내 기간만 조회되고, 목록 응답에 썸네일 base64(fileInfo)가 붙어 100건당 9MB에 이른다.
     그래서 전 건(연 2,500여 건) 대신 **참가업체 1,000개 이상(prtpcoCnt=4, GEP 규모 버킷)** 대형 전시회만 받는다.
     연 300건 안팎이라 4회 요청으로 끝나고, 대리참관 대상으로도 값이 크다.
"""

import argparse
import calendar
import datetime as dt
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
OUT_PATH = os.path.join(ROOT, "data", "exhibitions.json")
TOP10_PATH = os.path.join(ROOT, "data", "global_top10_2027.json")

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
AKEI_URL = "https://www.akei.or.kr/bbs/board.php"
GEP_LIST_URL = "https://www.gep.or.kr/gept/ovrss/exbi/exbiInfo/selectOvrssExbiInfoList.do"
GEP_DETAIL_URL = "https://www.gep.or.kr/gept/ovrss/exbi/exbiInfo/exbiDetailMain.do"
AKEI_DETAIL_URL = "https://www.akei.or.kr/bbs/board.php"
GEP_PARTICIPANT_BUCKET = "4"   # GEP 규모 버킷: 1=10개 이하, 2=100개 이하, 3=1,000개 이하, 4=1,000개 초과
MAX_PAGES = 12                 # 한 달 최대 페이지 수(안전 장치)
KST = dt.timezone(dt.timedelta(hours=9))


def kst_today():
    """실행 당일(KST). 서버 시계가 UTC여도 새벽 실행에서 하루 밀리지 않게 한다."""
    return dt.datetime.now(KST).date()


def is_top10(e):
    """수기 관리하는 2027 글로벌 10대 전시회 항목인지."""
    return e.get("source") == "ExpoMate" or str(e.get("id", "")).startswith("GT10-")


def drop_ended(items, today):
    """end < today(KST) 인 종료 전시회를 뺀다. 10대 전시회와 종료일이 없는 항목은 그대로 둔다."""
    t = today.isoformat()
    kept, dropped = [], []
    for e in items:
        end = e.get("end") or ""
        if end and end < t and not is_top10(e):
            dropped.append(e)
        else:
            kept.append(e)
    if dropped:
        log(f"  · 종료 전시회 {len(dropped)}건 제외 (end < {t})")
    return kept


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def fetch(url, data=None, timeout=120, retries=3, referer=None):
    """GET(data=None) 또는 POST 로 본문을 받는다. 실패하면 3회까지 재시도."""
    last = None
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, data=body, headers={
                "User-Agent": UA,
                "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
                "Accept-Encoding": "gzip",
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "Referer": referer or url,
                "X-Requested-With": "XMLHttpRequest",
            })
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    import gzip
                    raw = gzip.decompress(raw)
                return raw.decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            last = e
            log(f"  ! {attempt}/{retries} 실패 {url} :: {e}")
            time.sleep(2 * attempt)
    raise RuntimeError(f"요청 실패: {url} ({last})")


def clean(s):
    if s is None:
        return ""
    s = html.unescape(str(s))
    s = s.replace("\xa0", " ")
    s = re.sub(r"&[a-zA-Z]+;|&#\d+;", " ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def norm_date(s):
    m = re.search(r"(\d{4})[.\-/](\d{1,2})[.\-/](\d{1,2})", s or "")
    if not m:
        return ""
    y, mo, d = (int(x) for x in m.groups())
    try:
        return dt.date(y, mo, d).isoformat()
    except ValueError:
        return ""


def dedupe(items):
    """같은 전시회가 AKEI/GEP에 두 번 올라온 경우(전시장 표기만 다름) 하나로 합친다."""
    best = {}
    def score(e):
        return (bool(e.get("homepage")), len(e.get("venue") or ""), bool(e.get("host")), len(e.get("name_en") or ""))

    for e in items:
        key = (e.get("name", "").strip(), e.get("start"), e.get("end"))
        cur = best.get(key)
        if cur is None or score(e) > score(cur):
            best[key] = e
    return list(best.values())


# ---------------------------------------------------------------- AKEI (국내)

AKEI_SPLIT = '<li class="content_sc_li" id="content_sc_'
AKEI_ITEM_RE = re.compile(r'^(\d+)">(.*)', re.S)
AKEI_FIELD_RE = re.compile(r"<th[^>]*>\s*<span>([^<]+)</span>\s*</th>\s*<td[^>]*>(.*?)</td>", re.S)
AKEI_HOME_RE = re.compile(r'<th[^>]*>\s*<span>\s*홈페이지\s*</span>\s*</th>\s*<td[^>]*>\s*<a[^>]*href="([^"]+)"', re.S)


def akei_month(year, month):
    """해당 연·월의 국내전시일정을 페이지 끝까지 넘기며 파싱한다."""
    rows = {}
    page = 1
    while page <= MAX_PAGES:
        params = {"bo_table": "schedule", "searchYear": str(year), "searchMonth": f"{month:02d}"}
        if page > 1:
            params["page"] = str(page)
        url = AKEI_URL + "?" + urllib.parse.urlencode(params)
        html_text = fetch(url, timeout=60)
        chunks = html_text.split(AKEI_SPLIT)[1:]
        found = [m.groups() for m in (AKEI_ITEM_RE.match(c) for c in chunks) if m]
        for wr_id, block in found:
            wr_id = wr_id.strip()
            if wr_id in rows:
                continue
            fields = {}
            for k, v in AKEI_FIELD_RE.findall(block):
                fields[clean(k).replace(" ", "")] = clean(v)
            home = AKEI_HOME_RE.search(block)
            home_url = html.unescape(home.group(1)).strip() if home else ""
            if home_url in ("http://", "https://", ""):
                home_url = ""
            period = fields.get("기간", "")
            start = end = ""
            m = re.search(r"(\d{4}-\d{2}-\d{2})\s*~\s*(\d{4}-\d{2}-\d{2})", period)
            if m:
                start, end = m.group(1), m.group(2)
            else:
                dates = re.findall(r"\d{4}-\d{2}-\d{2}", period)
                if dates:
                    start = dates[0]
                    end = dates[-1] if len(dates) > 1 else dates[0]
            name_ko = fields.get("전시회명(한글)") or ""
            if not name_ko:
                continue
            rows[wr_id] = {
                "id": "AKEI-" + wr_id,
                "name": name_ko,
                "name_en": fields.get("전시회명(영문)") or "",
                "name_short": fields.get("전시회명(약칭)") or "",
                "start": start,
                "end": end,
                "venue": fields.get("장소") or "",
                "host": fields.get("주최") or "",
                "field": (fields.get("전시분야") or "").split(".", 1)[-1].strip(),
                "homepage": home_url,
                "source": "AKEI",
                "source_name": "한국전시산업진흥회 AKEI",
                "source_url": f"{AKEI_DETAIL_URL}?bo_table=schedule&wr_id={wr_id}",
            }
        # 다음 페이지가 있는지 (pg_wrap 안의 page=N 링크 중 가장 큰 번호)
        pg = re.search(r'<nav class="pg_wrap">(.*?)</nav>', html_text, re.S)
        pages = [int(x) for x in re.findall(r'page=(\d+)', pg.group(1))] if pg else []
        if page >= (max(pages) if pages else 1):
            break
        page += 1
        time.sleep(0.3)
    log(f"  AKEI {year}-{month:02d}: {len(rows)}건 (요청 {page}페이지)")
    return list(rows.values())


def collect_domestic(today, months):
    out = []
    y, m = today.year, today.month
    for _ in range(months):
        try:
            out.extend(akei_month(y, m))
        except Exception as e:  # noqa: BLE001
            log(f"  ! AKEI {y}-{m:02d} 수집 실패: {e}")
        m += 1
        if m > 12:
            m = 1
            y += 1
    seen = {}
    for e in out:
        if not e["start"] or not e["end"]:
            continue
        if e["end"] < today.isoformat():      # 이미 끝난 전시회 제외
            continue
        seen[e["id"]] = e
    items = sorted(dedupe(seen.values()), key=lambda x: (x["start"], x["name"]))
    return drop_ended(items, today)


# ---------------------------------------------------------------- GEP (해외)

def gep_page(start, end, page, rows=100):
    data = {
        "opmtPdStrDe": start,
        "opmtPdEndDe": end,
        "pageNumber": str(page),
        "rowsPerPage": str(rows),
        "asc": "ASC",
        "prtpcoCnt": GEP_PARTICIPANT_BUCKET,
    }
    text = fetch(GEP_LIST_URL, data=data, timeout=180)
    return json.loads(text)


def gep_industry_map():
    """GEP 산업분야 코드표(11개) — 목록 API의 industFildNm 이 비어 있을 때 코드를 이름으로 바꾼다."""
    try:
        text = fetch("https://www.gep.or.kr/gept/ovrss/exbi/exbiInfo/selectIndustFildList.do",
                     data={"upperCd": "", "pageNumber": "1", "endPage": "20"}, timeout=60)
        d = json.loads(text)
        return {str(x.get("cd")): clean(x.get("cdNm")) for x in (d.get("list") or [])}
    except Exception as e:  # noqa: BLE001
        log(f"  ! 산업분야 코드표 실패: {e}")
        return {}


def gep_item(it, industry=None):
    name = clean(it.get("krnOvrssExbiNm"))
    if not name:
        return None
    m = re.match(r"^(.*?)\s*\[(.+)\]\s*$", name)
    name_ko, name_en = (m.group(1), m.group(2)) if m else (name, "")
    start = norm_date(it.get("opmtPdStrDe"))
    end = norm_date(it.get("opmtPdEndDe"))
    cd = clean(it.get("ovrssExbiCd"))
    field = clean(it.get("industFildNm"))
    if not field:
        codes = [c.strip() for c in str(it.get("exbiIndustFildCd") or "").split(",") if c.strip()]
        names = [industry.get(c, "") for c in codes] if industry else []
        field = ", ".join(n for n in names if n)[:60]
    desc = clean(it.get("exbiDcCn"))
    if len(desc) > 240:
        desc = desc[:238].rstrip() + "…"
    return {
        "id": "GEP-" + (cd or re.sub(r"\W+", "", name)[:24]),
        "name": clean(name_ko),
        "name_en": clean(name_en),
        "name_short": "",
        "start": start,
        "end": end,
        "venue": " · ".join(x for x in [clean(it.get("opmtNatNm")), clean(it.get("opmtCtyNm"))] if x),
        "country": clean(it.get("opmtNatNm")),
        "city": clean(it.get("opmtCtyNm")),
        "host": clean(it.get("exbiAuspcInsttCn")),
        "field": field,
        "item": clean(it.get("dspyCmdltNm")),
        "desc": desc,
        "exhibitors": it.get("prtpcoCnt") or None,
        "visitors": it.get("obsrvrCnt") or None,
        "ufi": (it.get("ufiCrtfcYn") == "Y"),
        "homepage": "",
        "source": "KOTRA GEP",
        "source_name": "KOTRA 글로벌 전시 플랫폼 GEP",
        "source_url": f"{GEP_DETAIL_URL}?ovrssExbiCd={cd}" if cd else "https://www.gep.or.kr/gept/ovrss/exbi/exbiInfo/allExbiList.do",
    }


def collect_overseas(today, months, quick=False):
    start = today.isoformat()
    y2 = today.year + (today.month - 1 + months) // 12
    m2 = (today.month - 1 + months) % 12 + 1
    end = dt.date(y2, m2, calendar.monthrange(y2, m2)[1]).isoformat()
    out, page, total_pages = [], 1, 1
    industry = gep_industry_map()
    while page <= total_pages:
        try:
            d = gep_page(start, end, page)
        except Exception as e:  # noqa: BLE001
            log(f"  ! GEP page {page} 실패: {e}")
            break
        p = d.get("param") or {}
        total_pages = int(p.get("totalPage") or 1)
        log(f"  GEP page {page}/{total_pages} · 전체 {p.get('totalCnt')}건")
        for it in d.get("list") or []:
            rec = gep_item(it, industry)
            if rec:
                out.append(rec)
        if quick:
            break
        page += 1
        time.sleep(0.5)
    seen = {}
    for e in out:
        if not e["start"] or not e["end"]:
            continue
        if e["end"] < today.isoformat():
            continue
        seen[e["id"]] = e
    return drop_ended(sorted(dedupe(seen.values()), key=lambda x: (x["start"], x["name"])), today)


# ------------------------------------------------- 2027 글로벌 10대 전시회 (수기 관리)
# 주간 갱신이 exhibitions.json 을 통째로 다시 만들기 때문에, 손으로 채운 10대 전시회는
# data/global_top10_2027.json 에 따로 두고 여기서 합친다. 이 파일이 없거나 깨져도
# 수집은 그대로 끝나야 한다(합치기만 건너뛴다).

def load_global_top10(path=TOP10_PATH):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        items = [x for x in (data.get("items") or []) if x.get("name") and x.get("start")]
        return data, items
    except FileNotFoundError:
        log(f"  · 10대 전시회 파일 없음: {path}")
    except Exception as e:  # noqa: BLE001
        log(f"  ! 10대 전시회 파일을 읽지 못했습니다: {e}")
    return {}, []


def rule_hits(e, rule):
    """10대 전시회 항목의 매칭 규칙 하나를 기존 해외 전시회에 적용한다."""
    name = e.get("name") or ""
    name_en = e.get("name_en") or ""
    if rule.get("name_en_regex") and not re.search(rule["name_en_regex"], name_en, re.I):
        return False
    if rule.get("name_regex") and not re.search(rule["name_regex"], name):
        return False
    if rule.get("city") and rule["city"] not in (e.get("city") or ""):
        return False
    if rule.get("date_from") and (e.get("start") or "") < rule["date_from"]:
        return False
    if rule.get("date_to") and (e.get("start") or "") > rule["date_to"]:
        return False
    return True


def item_hits(e, cur):
    rules = ((cur.get("match") or {}).get("any")) or []
    return any(rule_hits(e, r) for r in rules)


def top10_record(cur, rank_label=None):
    """신규로 넣을 때 쓰는 레코드. 기존 해외 전시회와 같은 모양을 맞춘다."""
    return {
        "id": cur["id"],
        "name": cur["name"],
        "name_en": cur.get("name_en") or "",
        "name_short": "",
        "start": cur["start"],
        "end": cur["end"],
        "venue": cur.get("venue") or " · ".join(x for x in [cur.get("country"), cur.get("city")] if x),
        "country": cur.get("country") or "",
        "city": cur.get("city") or "",
        "host": cur.get("host") or "",
        "field": cur.get("field") or "",
        "item": "",
        "desc": cur.get("desc") or "",
        "exhibitors": None,
        "visitors": None,
        "ufi": False,
        "homepage": cur.get("homepage") or "",
        "source": "ExpoMate",
        "source_name": "주최 측 공식 홈페이지",
        "source_url": cur.get("homepage") or "",
        "featured": {
            "rank": cur.get("rank"),
            "label": "2027 글로벌 10대 전시회",
            "phase": rank_label or (cur.get("sessions") or [{}])[0].get("phase", ""),
        },
        "verified_on": cur.get("verified_on") or "2026-12-15",
    }


def apply_global_top10(overseas):
    """기존 해외 목록에 10대 전시회 정보를 채우고, 없던 전시회는 넣는다."""
    meta, items = load_global_top10()
    if not items:
        return overseas, []
    ranked, added = [], 0
    for cur in items:
        hits = [e for e in overseas if item_hits(e, cur)]
        for e in hits:
            if not e.get("homepage"):
                e["homepage"] = cur.get("homepage") or ""
            if not e.get("host"):
                e["host"] = cur.get("host") or ""
            if not e.get("field"):
                e["field"] = cur.get("field") or ""
            if not e.get("name_en"):
                e["name_en"] = cur.get("name_en") or ""
            e["featured"] = {"rank": cur.get("rank"), "label": "2027 글로벌 10대 전시회"}
            e["verified_on"] = cur.get("verified_on") or meta.get("verified_on") or ""
        if not hits:
            overseas.append(top10_record(cur))
            added += 1
        for extra in cur.get("extra_sessions") or []:
            dup = any(
                (e.get("name_en") or "").upper() == (extra.get("name_en") or "").upper()
                and e.get("start") == extra.get("start")
                for e in overseas
            )
            if dup:
                continue
            rec = top10_record({**cur, **extra, "id": f"{cur['id']}-{extra.get('phase', 'x')}"}, extra.get("phase"))
            overseas.append(rec)
            added += 1
        rec = {k: cur.get(k) for k in (
            "rank", "id", "name", "name_en", "start", "end", "sessions", "country", "city",
            "venue", "field", "host", "homepage", "homepage_label", "desc")}
        rec["matched_ids"] = [e.get("id") for e in hits]
        ranked.append(rec)
    log(f"  · 10대 전시회 {len(ranked)}건 반영(신규 {added}건 추가)")
    return overseas, ranked


def merge_top10_into(path):
    """이미 있는 exhibitions.json 에 10대 전시회만 다시 합친다(--top10-only)."""
    today = kst_today()
    with open(path, encoding="utf-8") as f:
        payload = json.load(f)
    payload["domestic"] = drop_ended(payload.get("domestic") or [], today)
    overseas = drop_ended(payload.get("overseas") or [], today)
    # 이전 실행에서 넣은 항목은 지우고 다시 계산한다(중복 방지)
    overseas = [e for e in overseas if not (e.get("source") == "ExpoMate" or e.get("id", "").startswith("GT10-"))]
    for e in overseas:
        e.pop("featured", None)
        e.pop("verified_on", None)
    overseas, ranked = apply_global_top10(overseas)
    overseas.sort(key=lambda x: (x.get("start") or "", x.get("name") or ""))
    payload["overseas"] = overseas
    if ranked:
        payload["global_top10"] = ranked
    counts = payload.setdefault("counts", {})
    counts["domestic"] = len(payload["domestic"])
    counts["overseas"] = len(overseas)
    counts["total"] = counts.get("domestic", 0) + len(overseas)
    if ranked:
        counts["global_top10"] = len(ranked)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)
    log(f"저장: {path} · 해외 {len(overseas)}건 / 10대 전시회 {len(ranked)}건")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--months", type=int, default=12, help="오늘부터 수집할 개월 수 (기본 12)")
    ap.add_argument("--only", choices=["domestic", "overseas"], help="한쪽만 수집")
    ap.add_argument("--quick", action="store_true", help="연결 점검용 소량 수집")
    ap.add_argument("--out", default=OUT_PATH)
    ap.add_argument("--top10-only", action="store_true",
                    help="수집 없이 기존 exhibitions.json 에 10대 전시회만 다시 합친다")
    args = ap.parse_args()

    if args.top10_only:
        merge_top10_into(args.out)
        return

    today = kst_today()
    months = args.months
    domestic, overseas = [], []

    # --only 로 한쪽만 받을 때는 기존 파일의 다른 쪽을 그대로 살린다
    prev = {}
    if args.only and os.path.exists(args.out):
        try:
            prev = json.load(open(args.out, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            prev = {}

    if args.only != "overseas":
        log("· 국내 전시회 (한국전시산업진흥회 AKEI)")
        domestic = collect_domestic(today, 1 if args.quick else months)
        log(f"  → {len(domestic)}건")
    if args.only != "domestic":
        log("· 해외 전시회 (KOTRA GEP)")
        overseas = collect_overseas(today, months, quick=args.quick)
        log(f"  → {len(overseas)}건")

    if args.only == "domestic":
        overseas = drop_ended(prev.get("overseas", []), today)
    elif args.only == "overseas":
        domestic = drop_ended(prev.get("domestic", []), today)

    # 지난 실행에서 합친 10대 전시회 항목을 먼저 걷어내고 새로 합친다
    overseas = [e for e in overseas if not (e.get("source") == "ExpoMate" or e.get("id", "").startswith("GT10-"))]
    for e in overseas:
        e.pop("featured", None)
        e.pop("verified_on", None)
    overseas, top10 = apply_global_top10(overseas)
    overseas.sort(key=lambda x: (x.get("start") or "", x.get("name") or ""))
    # 마지막 안전장치: 10대 전시회를 합친 뒤에도 종료된 전시회는 남기지 않는다
    domestic = drop_ended(domestic, today)
    overseas = drop_ended(overseas, today)

    payload = {
        "updated_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="seconds"),
        "period": {
            "from": today.isoformat(),
            "to": dt.date(today.year + (today.month - 1 + months) // 12,
                          (today.month - 1 + months) % 12 + 1, 1).isoformat(),
        },
        "counts": {"domestic": len(domestic), "overseas": len(overseas), "total": len(domestic) + len(overseas),
                   "global_top10": len(top10)},
        "sources": [
            {"id": "AKEI", "name": "한국전시산업진흥회 AKEI", "name_en": "Association of Korean Exhibition Industries",
             "url": "https://www.akei.or.kr/bbs/board.php?bo_table=schedule",
             "note": "국내전시일정(월별). 전시회명·기간·장소·주최·분야·홈페이지를 그대로 수집."},
            {"id": "KOTRA GEP", "name": "KOTRA 글로벌 전시 플랫폼 GEP", "name_en": "KOTRA Global Exhibition Platform",
             "url": "https://www.gep.or.kr/gept/ovrss/exbi/exbiInfo/allExbiList.do",
             "note": "해외전시회 목록 API. 참가업체 1,000개 초과 규모(대형 전시회)만 수집."},
        ],
        "global_top10_source": {
            "id": "ExpoMate",
            "name": "2027 글로벌 10대 전시회 (수기 관리)",
            "file": "data/global_top10_2027.json",
            "note": "주최 측 공식 홈페이지에서 확인한 10대 전시회. 주간 갱신이 지우지 않도록 별도 파일에 두고 합친다.",
        },
        "domestic": domestic,
        "overseas": overseas,
        "global_top10": top10,
    }

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    tmp = args.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    os.replace(tmp, args.out)
    log(f"저장: {args.out} · 국내 {len(domestic)}건 / 해외 {len(overseas)}건")


if __name__ == "__main__":
    main()
