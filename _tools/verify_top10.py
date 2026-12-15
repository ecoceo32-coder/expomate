#!/usr/bin/env python3
"""verify_top10.py — 「2027 글로벌 10대 전시회」 검증

1) 데이터: data/global_top10_2027.json 10건, 공식 일정·홈페이지, exhibitions.json 반영·카운트·중복 없음,
   종료 전시회(end < 오늘 KST) 없음
2) 브라우저: /exhibitions/ 와 / 의 10대 전시회 카드 10건, 데스크톱·모바일 레이아웃, 콘솔 에러 0건,
   카드 → 신청서 자동 입력, 이모지·전화번호 없음
3) 스크린샷: shots/top10-*.png

표준 라이브러리 + playwright 만 쓴다. 서버는 이 폴더를 8782 포트로 띄운다.
"""

import datetime as dt
import functools
import json
import os
import re
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"

from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
server = ThreadingHTTPServer(("127.0.0.1", 8782), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:8782/"
SHOTS = os.path.join(ROOT, "shots")
os.makedirs(SHOTS, exist_ok=True)

results = []


def check(name, ok, detail=""):
    results.append({"check": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail)[:200] if detail else ""))


# 공식 홈페이지에서 2026-12-15에 확인한 값(이 값이 바뀌면 사이트도 다시 봐야 한다)
EXPECT = {
    1: ("CES 2027", "2027-01-06", "2027-01-09", "https://www.ces.tech/"),
    2: ("MWC Barcelona 2027", "2027-03-01", "2027-03-04", "https://www.mwcbarcelona.com/"),
    3: ("CIFF Guangzhou 2027", "2027-03-18", "2027-03-31", "https://www.ciff-gz.com/"),
    4: ("Hannover Messe 2027", "2027-04-05", "2027-04-08", "https://www.hannovermesse.de/en/"),
    5: ("CHINAPLAS 2027", "2027-04-13", "2027-04-16", "https://www.chinaplasonline.com/"),
    6: ("캔톤페어", "2027-04-15", "2027-05-05", "https://www.cantonfair.org.cn/"),
    7: ("IFA Berlin 2027", "2027-09-03", "2027-09-07", "https://www.ifa-berlin.com/"),
    8: ("Anuga 2027", "2027-10-09", "2027-10-13", "https://www.anuga.com/"),
    9: ("CIIE 2027", "2027-11-05", "2027-11-10", "https://www.ciie.org/zbh/en/"),
    10: ("MEDICA 2027", "2027-11-15", "2027-11-18", "https://www.medica-tradefair.com/"),
}

# ---------- 1) 데이터 ----------
with open(os.path.join(ROOT, "data", "global_top10_2027.json"), encoding="utf-8") as f:
    cur = json.load(f)
items = cur["items"]
check("top10 json 10건", len(items) == 10, len(items))
bad = []
for it in items:
    name, start, end, home = EXPECT[it["rank"]]
    if not (name.split()[0] in it["name"] and it["start"] == start and it["end"] == end and it["homepage"] == home):
        bad.append((it["rank"], it["name"], it["start"], it["end"], it["homepage"]))
check("top10 json 공식 일정·홈페이지 일치", not bad, bad)
check("top10 json 필드 완비", all(it.get(k) for it in items for k in ("host", "field", "city", "desc", "homepage")),
      [it["rank"] for it in items if not all(it.get(k) for k in ("host", "field", "city", "desc", "homepage"))])
check("top10 json 세션(1·2·3기)", [s["phase"] for s in items[2]["sessions"]] == ["1기", "2기"]
      and [s["phase"] for s in items[5]["sessions"]] == ["1기", "2기", "3기"],
      [len(it.get("sessions") or []) for it in items])

with open(os.path.join(ROOT, "data", "exhibitions.json"), encoding="utf-8") as f:
    db = json.load(f)
c = db["counts"]
check("exhibitions.json counts 정합", c["domestic"] == len(db["domestic"])
      and c["overseas"] == len(db["overseas"]) and c["total"] == c["domestic"] + c["overseas"],
      c)
check("exhibitions.json global_top10 10건", len(db.get("global_top10") or []) == 10, len(db.get("global_top10") or []))
# 종료 전시회 필터: 실행 당일(KST) 기준 end < 오늘 인 항목은 없어야 한다(2027 10대 전시회는 제외)
TODAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
ended = [e["name"] for e in (db["domestic"] + db["overseas"])
         if (e.get("end") or "") and e["end"] < TODAY
         and not (e.get("source") == "ExpoMate" or str(e.get("id", "")).startswith("GT10-"))]
check(f"종료 전시회 없음(end < {TODAY})", not ended, ended[:5])
feat = [e for e in db["overseas"] if e.get("featured")]
check("해외 목록에 10대 전시회 반영", len(feat) >= 10, len(feat))
check("10대 전시회 해외 항목 홈페이지", all(e.get("homepage") for e in feat),
      [e["name"] for BASE_ in [0] for e in feat if not e.get("homepage")])
ids = [e["id"] for e in db["overseas"]]
check("해외 목록 id 중복 없음", len(ids) == len(set(ids)), len(ids) - len(set(ids)))
names = [(e["name"], e["start"]) for e in db["overseas"] if e.get("featured")]
check("10대 전시회 항목 중복 없음", len(names) == len(set(names)), len(names) - len(set(names)))
check("GEP 원본 전시회 홈페이지 보강", all(
    e.get("homepage") for e in db["overseas"] if e.get("featured")), None)

# ---------- 2) 브라우저 ----------
EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\u2b00-\u2bff\ufe0f]")
PHONE = re.compile(r"01\d[-. ]?\d{3,4}[-. ]?\d{4}|0\d{1,2}[-. ]\d{3,4}[-. ]\d{4}|tel:")

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--force-device-scale-factor=1", "--hide-scrollbars"])

    # --- 전시회 정보 페이지 (데스크톱)
    errors = []
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    page = ctx.new_page()
    page.on("console", lambda m: errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.goto(BASE + "exhibitions/", wait_until="load", timeout=60000)
    page.wait_for_selector("#ex-list .ex-card", timeout=20000)
    page.wait_for_timeout(800)

    cards = page.evaluate("""() => Array.from(document.querySelectorAll('#top10 .gt10-card')).map(a => ({
        rank: a.querySelector('.gt10-rank').innerText.trim(),
        name: a.querySelector('h3').innerText.trim(),
        apply: a.querySelector('.ex-actions a.btn').getAttribute('href'),
        official: (a.querySelector('.ex-src') || {}).href || '',
        dates: a.querySelector('.ex-period').innerText.trim()
    }))""")
    check("exhibitions: 10대 카드 10건", len(cards) == 10, len(cards))
    check("exhibitions: 순위 1~10", [x["rank"] for x in cards] == [str(i) for i in range(1, 11)],
          [x["rank"] for x in cards])
    check("exhibitions: 카드마다 공식 홈페이지 링크", all(x["official"].startswith("https://") for x in cards),
          [x["name"] for x in cards if not x["official"].startswith("https://")])
    check("exhibitions: 카드마다 신청 링크(type=overseas)", all("type=overseas" in x["apply"] and x["apply"].endswith("#apply")
                                                      for x in cards),
          [x["apply"] for x in cards if "type=overseas" not in x["apply"]][:3])
    check("exhibitions: 기간 표기", all(re.match(r"^2027\.", x["dates"]) for x in cards), [x["dates"] for x in cards][:3])
    order = page.evaluate("""() => {
        const s = document.querySelector('#top10');
        const m = document.querySelector('.ex-main');
        return s && m ? (s.compareDocumentPosition(m) & Node.DOCUMENT_POSITION_FOLLOWING) > 0 : false;
    }""")
    check("exhibitions: 10대 섹션이 목록 위", order, order)
    grid = page.evaluate("""() => getComputedStyle(document.querySelector('#top10 .gt10-grid')).gridTemplateColumns.split(' ').length""")
    check("exhibitions: 데스크톱 3열", grid == 3, grid)
    ov = page.evaluate("() => ({o: document.documentElement.scrollWidth, c: document.documentElement.clientWidth})")
    check("exhibitions: 데스크톱 가로 넘침 없음", ov["o"] <= ov["c"] + 1, ov)
    fn = page.evaluate("""() => { document.querySelectorAll('.ex-tab')[1].click(); return true; }""")
    page.wait_for_timeout(500)
    probes = [("MWC", "MWC Barcelona", "2"), ("Anuga", "Anuga", "8"),
              ("MEDICA", "MEDICA 2027", "10"), ("China International Furniture", "가구", "3")]
    search_hits = []
    for q, want, rank in probes:
        page.fill("#ex-q", q)
        page.wait_for_timeout(400)
        rows = page.evaluate("""() => Array.from(document.querySelectorAll('#ex-list .ex-card')).map(a => ({
            name: a.querySelector('h3').innerText.trim(),
            rank: (a.querySelector('.gt10-rank') || {}).innerText || '',
            src: Array.from(a.querySelectorAll('.ex-src')).map(x => x.innerText.trim()).join(' | ')
        }))""")
        hit = [r for r in rows if r["rank"] == rank]
        search_hits.append({"q": q, "want": want, "rows": rows, "ok": bool(hit),
                            "src": hit[0]["src"] if hit else "",
                            "names": [r["name"] for r in rows][:4]})
    page.fill("#ex-q", "")
    page.wait_for_timeout(300)
    check("exhibitions: 검색 결과에 순위 배지", all(h["ok"] for h in search_hits),
          [(h["q"], h["names"]) for h in search_hits if not h["ok"]])
    check("exhibitions: 10대 전시회 카드에 공식 홈페이지 링크",
          all("공식 홈페이지" in h["src"] for h in search_hits if h["ok"]),
          [(h["q"], h["src"]) for h in search_hits if h["ok"]])
    check("exhibitions: 콘솔 에러 0", not errors, errors[:3])
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOTS, "top10-exhibitions-desktop-1280.png"))
    page.evaluate("document.querySelector('#top10').scrollIntoView()")
    page.wait_for_timeout(300)
    page.screenshot(path=os.path.join(SHOTS, "top10-exhibitions-section-desktop-1280.png"))
    ctx.close()

    # --- 전시회 정보 페이지 (모바일)
    errors_m = []
    mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                               is_mobile=True, has_touch=True, locale="ko-KR")
    mp = mctx.new_page()
    mp.on("console", lambda m: errors_m.append(m.text) if m.type == "error" else None)
    mp.goto(BASE + "exhibitions/", wait_until="load", timeout=60000)
    mp.wait_for_selector("#top10 .gt10-card", timeout=20000)
    mp.wait_for_timeout(600)
    ovm = mp.evaluate("() => ({o: document.documentElement.scrollWidth, c: document.documentElement.clientWidth, cols: getComputedStyle(document.querySelector('#top10 .gt10-grid')).gridTemplateColumns.split(' ').length})")
    check("exhibitions: 모바일 390 가로 넘침 없음", ovm["o"] <= ovm["c"] + 1, ovm)
    check("exhibitions: 모바일 1열", ovm["cols"] == 1, ovm["cols"])
    check("exhibitions: 모바일 콘솔 에러 0", not errors_m, errors_m[:3])
    mp.evaluate("document.querySelector('#top10').scrollIntoView()")
    mp.wait_for_timeout(400)
    mp.screenshot(path=os.path.join(SHOTS, "top10-exhibitions-mobile-390.png"))
    mctx.close()

    # --- 홈
    errors_h = []
    hctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    hp = hctx.new_page()
    hp.on("console", lambda m: errors_h.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    hp.on("pageerror", lambda e: errors_h.append(f"pageerror: {e}"))
    hp.goto(BASE, wait_until="load", timeout=60000)
    hp.wait_for_selector("#top10 .gt10-home-card", timeout=20000)
    hp.wait_for_timeout(800)
    hcards = hp.evaluate("""() => Array.from(document.querySelectorAll('#top10 .gt10-home-card')).map(a => ({
        rank: a.querySelector('.gt10-rank').innerText.trim(),
        name: a.querySelector('h3').innerText.trim(),
        expo: a.querySelector('.expo-cta').getAttribute('data-expo'),
        meta: a.querySelector('.gt10-home-meta').innerText.replace(/\\s+/g,' ').trim(),
        host: a.querySelector('.gt10-home-host').innerText.trim()
    }))""")
    check("home: 10대 카드 10건", len(hcards) == 10, len(hcards))
    check("home: 순위 1~10", [x["rank"] for x in hcards] == [str(i) for i in range(1, 11)], [x["rank"] for x in hcards])
    check("home: data-expo 전부 있음", all(x["expo"] for x in hcards), [x["name"] for x in hcards if not x["expo"]])
    check("home: 카드 정보(기간·도시·주최)", all(re.search(r"2027\.", x["meta"]) and x["host"].startswith("주최") for x in hcards),
          [x for x in hcards if not x["host"].startswith("주최")][:2])
    cols_h = hp.evaluate("() => getComputedStyle(document.querySelector('#top10 .gt10-home-grid')).gridTemplateColumns.split(' ').length")
    check("home: 데스크톱 5열", cols_h == 5, cols_h)
    ovh = hp.evaluate("() => ({o: document.documentElement.scrollWidth, c: document.documentElement.clientWidth})")
    check("home: 데스크톱 가로 넘침 없음", ovh["o"] <= ovh["c"] + 1, ovh)
    # CSS 2027 글로벌 10대 전시회 섹션이 일정 섹션 다음, 리포트 앞
    pos = hp.evaluate("""() => {
        const ids = Array.from(document.querySelectorAll('main > section')).map(s => s.id || '');
        return ids;
    }""")
    check("home: 섹션 순서(schedule → top10 → reports)",
          pos.index("schedule") + 1 == pos.index("top10") and pos.index("top10") + 1 == pos.index("reports"), pos)
    # 카드 → 신청서 자동 입력
    hp.click("#top10 .gt10-home-card:nth-child(1) .expo-cta")
    hp.wait_for_timeout(900)
    fv = hp.evaluate("""() => ({expo: document.querySelector('#f-expo').value, y: window.scrollY})""")
    check("home: 카드 클릭 → 신청서 전시회명", fv["expo"] == "CES 2027", fv)
    check("home: 카드 클릭 → 신청서로 이동", fv["y"] > 500, fv["y"])
    hp.click("#top10 .gt10-home-card:nth-child(8) .expo-cta")   # Anuga
    hp.wait_for_timeout(700)
    fv2 = hp.evaluate("() => document.querySelector('#f-expo').value")
    check("home: 8번 카드 → Anuga 2027", fv2 == "Anuga 2027", fv2)
    check("home: 콘솔 에러 0", not errors_h, errors_h[:3])
    hp.evaluate("document.querySelector('#top10').scrollIntoView()")
    hp.wait_for_timeout(400)
    hp.screenshot(path=os.path.join(SHOTS, "top10-home-desktop-1280.png"))
    east = hp.evaluate("() => document.querySelector('#top10').getBoundingClientRect().height")
    check("home: 섹션 높이(데스크톱)", 400 < east < 1400, east)
    hctx.close()

    # --- 홈 (모바일)
    errors_hm = []
    mh = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                             is_mobile=True, has_touch=True, locale="ko-KR")
    mhp = mh.new_page()
    mhp.on("console", lambda m: errors_hm.append(m.text) if m.type == "error" else None)
    mhp.goto(BASE, wait_until="load", timeout=60000)
    mhp.wait_for_selector("#top10 .gt10-home-card", timeout=20000)
    mhp.wait_for_timeout(600)
    ovhm = mhp.evaluate("() => ({o: document.documentElement.scrollWidth, c: document.documentElement.clientWidth, cols: getComputedStyle(document.querySelector('#top10 .gt10-home-grid')).gridTemplateColumns.split(' ').length})")
    check("home: 모바일 390 가로 넘침 없음", ovhm["o"] <= ovhm["c"] + 1, ovhm)
    check("home: 모바일 1열", ovhm["cols"] == 1, ovhm["cols"])
    check("home: 모바일 콘솔 에러 0", not errors_hm, errors_hm[:3])
    mhp.evaluate("document.querySelector('#top10').scrollIntoView()")
    mhp.wait_for_timeout(400)
    mhp.screenshot(path=os.path.join(SHOTS, "top10-home-mobile-390.png"))
    mh.close()
    browser.close()

# ---------- 3) 문구 규칙: 이모지·전화번호 ----------
for rel in ("index.html", "exhibitions/index.html"):
    body = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    block = body.split("<!-- GT10:START -->")[1].split("<!-- GT10:END -->")[0]
    em = EMOJI.findall(block)
    ph = PHONE.findall(block)
    check(f"{rel}: 10대 섹션 이모지 0", not em, em[:5])
    check(f"{rel}: 10대 섹션 전화번호·tel: 0", not ph, ph[:5])

with open(os.path.join(ROOT, "verify_top10_report.json"), "w", encoding="utf-8") as f:
    json.dump({"passed": sum(1 for r in results if r["ok"]), "total": len(results), "results": results},
              f, ensure_ascii=False, indent=1)
ok = sum(1 for r in results if r["ok"])
print(f"\n{ok}/{len(results)} passed")
