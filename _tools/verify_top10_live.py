#!/usr/bin/env python3
"""verify_top10_live.py — 배포된 expomate.co.kr 에서 10대 전시회 확인

- HTTP 200·바이트: /, /exhibitions/, /data/exhibitions.json, /data/global_top10_2027.json
- HTML/CSS 버전 마커(v=20261215a) 반영 확인
- 브라우저: 두 페이지 10대 카드 10건, 콘솔 에러 0, 모바일 가로 넘침 없음
- 라이브 DB 카운트(overseas·global_top10) 일치
"""

import json
import os
import re
import time
import urllib.request

os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"

from playwright.sync_api import sync_playwright  # noqa: E402

BASE = "https://expomate.co.kr"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
results = []


def check(name, ok, detail=""):
    results.append({"check": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("  PASS " if ok else "  FAIL ") + name + (" | " + str(detail)[:180] if detail else ""))


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.status, r.read()


# ---------- HTTP ----------
pages = {}
for path in ("/", "/exhibitions/", "/data/exhibitions.json", "/data/global_top10_2027.json", "/sitemap.xml"):
    try:
        st, body = get(BASE + path)
        pages[path] = (st, len(body), body)
        check(f"HTTP {path}", st == 200 and len(body) > 500, (st, len(body)))
    except Exception as e:  # noqa: BLE001
        pages[path] = (0, 0, b"")
        check(f"HTTP {path}", False, e)

home = pages.get("/", (0, 0, b""))[2].decode("utf-8", "replace")
exh = pages.get("/exhibitions/", (0, 0, b""))[2].decode("utf-8", "replace")
check("라이브 홈에 10대 섹션 마커·카드", "GT10:START" in home and home.count("gt10-home-card") == 10,
      home.count("gt10-home-card"))
check("라이브 전시회 페이지 10대 카드 10건", "GT10:START" in exh and exh.count("gt10-card") == 10,
      exh.count("gt10-card"))
check("라이브 CSS 버전 마커", "style.css?v=20261215a" in home and "exhibitions.css?v=20261215a" in exh)
check("라이브에 전화번호 없음", not re.search(r"01\d[-. ]?\d{3,4}[-. ]?\d{4}|tel:", exh.split("GT10:END")[0].split("GT10:START")[-1]))

try:
    db = json.loads(pages["/data/exhibitions.json"][2].decode("utf-8"))
    c = db["counts"]
    check("라이브 DB counts 정합", c["overseas"] == len(db["overseas"]) and c["total"] == c["domestic"] + c["overseas"], c)
    check("라이브 DB global_top10 10건", len(db.get("global_top10") or []) == 10, len(db.get("global_top10") or []))
    check("라이브 DB 10대 해외 반영", len([e for e in db["overseas"] if e.get("featured")]) >= 10,
          len([e for e in db["overseas"] if e.get("featured")]))
except Exception as e:  # noqa: BLE001
    check("라이브 DB 파싱", False, e)

try:
    cur = json.loads(pages["/data/global_top10_2027.json"][2].decode("utf-8"))
    check("라이브 10대 JSON 10건", len(cur.get("items") or []) == 10, len(cur.get("items") or []))
except Exception as e:  # noqa: BLE001
    check("라이브 10대 JSON 파싱", False, e)

# ---------- 브라우저 ----------
with sync_playwright() as p:
    b = p.chromium.launch(args=["--force-device-scale-factor=1", "--hide-scrollbars"])
    for label, path, sel, vw in (
        ("홈", "/", "#top10 .gt10-home-card", 1280),
        ("전시회", "/exhibitions/", "#top10 .gt10-card", 1280),
        ("홈", "/", "#top10 .gt10-home-card", 390),
        ("전시회", "/exhibitions/", "#top10 .gt10-card", 390),
    ):
        errors = []
        ctx = b.new_context(viewport={"width": vw, "height": 900}, locale="ko-KR",
                            is_mobile=(vw < 500), has_touch=(vw < 500))
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(BASE + path, wait_until="load", timeout=60000)
        pg.wait_for_selector(sel, timeout=25000)
        pg.wait_for_timeout(900)
        n = pg.evaluate(f"() => document.querySelectorAll('{sel}').length")
        ov = pg.evaluate("() => ({o: document.documentElement.scrollWidth, c: document.documentElement.clientWidth})")
        check(f"라이브 {label} {vw}px 카드 10건", n == 10, n)
        check(f"라이브 {label} {vw}px 넘침·콘솔", ov["o"] <= ov["c"] + 1 and not errors, (ov, errors[:2]))
        if vw == 1280 and path == "/":
            pg.click("#top10 .gt10-home-card:nth-child(1) .expo-cta")
            pg.wait_for_timeout(900)
            v = pg.evaluate("() => document.querySelector('#f-expo').value")
            check("라이브 홈 카드 → 신청서 입력", v == "CES 2027", v)
        ctx.close()
    b.close()

ok = sum(1 for r in results if r["ok"])
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "verify_top10_live_report.json"), "w", encoding="utf-8") as f:
    json.dump({"checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "passed": ok, "total": len(results),
               "results": results}, f, ensure_ascii=False, indent=1)
print(f"\n{ok}/{len(results)} passed")
