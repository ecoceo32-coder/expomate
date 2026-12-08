#!/usr/bin/env python3
"""라이브 https://expomate.co.kr/coordinators.html 검증 + 스크린샷."""
import json
import os
import re

os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"

from playwright.sync_api import sync_playwright

URL = "https://expomate.co.kr/coordinators.html"
OUT = "/workspace/work/expomate/shots"
results = []


def check(name, ok, detail=""):
    results.append({"check": name, "ok": bool(ok), "detail": str(detail)[:300]})
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail)[:140] if detail else ""))


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--force-device-scale-factor=1", "--hide-scrollbars"])

    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: errs.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    resp = page.goto(URL, wait_until="networkidle", timeout=60000)
    page.wait_for_timeout(1200)
    check("live HTTP 200", resp.status == 200, resp.status)
    st = page.evaluate("""() => ({
        h1: document.querySelector('h1').innerText.replace(/\\s+/g,' ').trim(),
        h2s: Array.from(document.querySelectorAll('.coord-section h2')).map(e => e.innerText.replace(/\\s+/g,' ').trim()),
        cols: Array.from(document.querySelectorAll('.coord-table[data-group="domestic"] thead th')).map(e => e.innerText.trim()),
        src: document.documentElement.getAttribute('data-coordinators-source'),
        rows: Array.from(document.querySelectorAll('.coord-table tbody tr')).map(r => Array.from(r.cells).map(c => (c.querySelector('.c-name-text') || c).innerText.trim())),
        roles: Array.from(document.querySelectorAll('.coord-table .role-badge')).map(e => e.innerText.trim()),
        counts: {domestic: document.querySelectorAll('.coord-table[data-group="domestic"] tbody tr').length, us: document.querySelectorAll('.coord-table[data-group="us"] tbody tr').length},
        main: document.querySelector('main').innerText,
        nav: Array.from(document.querySelectorAll('.main-nav a, .footer-links a')).map(a => a.getAttribute('href')||''),
        robots: (document.querySelector('meta[name=robots]')||{}).content||''
    })""")
    check("live rendered from json", st["src"] == "json", st["src"])
    exp = json.load(open("/workspace/work/expomate/data/coordinators.json", encoding="utf-8"))["people"]
    exp_counts = {"domestic": sum(1 for p in exp if p["group"] == "domestic"), "us": sum(1 for p in exp if p["group"] == "us")}
    check(f"live rows {exp_counts['domestic']}/{exp_counts['us']}", st["counts"] == exp_counts, st["counts"])
    check("live sections", st["h2s"] == [f"국내 인력 {exp_counts['domestic']}명", f"미주 현지 인력 {exp_counts['us']}명"], st["h2s"])
    check("live columns", st["cols"] == ["이름", "지역", "경력연수", "경력내용"], st["cols"])
    check("live names masked", all(re.fullmatch(r"[가-힣A-Za-z]\*\*", r[0]) for r in st["rows"]), [r[0] for r in st["rows"]][:6])
    exp_roles = [p.get("role") for p in exp if p.get("role")]
    check(f"live role badges {exp_roles}", st["roles"] == exp_roles, st["roles"])
    leak = re.findall(r"(01\d[-. ]?\d{3,4}[-. ]?\d{4}|\d{2,3}-\d{3,4}-\d{4}|[\w.+-]+@[\w-]+\.[\w.-]+|https?://|www\.|카톡|카카오|인스타|@[A-Za-z0-9_]{3,})", st["main"])
    check("live no contact strings in main", not leak, leak[:5])
    check("live no emoji", not re.findall("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\u2b00-\u2bff\ufe0f]", st["main"]), "")
    check("live nav+footer link once each", sum(1 for n in st["nav"] if n.endswith("coordinators.html")) == 2, st["nav"][-4:])
    check("live indexable (noindex 없음)", "noindex" not in st["robots"], st["robots"] or "none")
    check("live console clean", not errs, errs[:3])
    page.screenshot(path=os.path.join(OUT, "live-coordinators-desktop-1280.png"))
    page.screenshot(path=os.path.join(OUT, "live-coordinators-desktop-full.png"), full_page=True)
    ctx.close()

    m = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR")
    mp = m.new_page()
    mp.goto(URL, wait_until="networkidle", timeout=60000)
    mp.wait_for_timeout(1200)
    ov = mp.evaluate("({s: document.documentElement.scrollWidth, c: document.documentElement.clientWidth, rows: document.querySelectorAll('.coord-table tbody tr').length})")
    check("live mobile 390 no overflow", ov["s"] <= ov["c"] + 1, ov)
    mp.screenshot(path=os.path.join(OUT, "live-coordinators-mobile-390.png"))
    mp.evaluate("document.querySelector('#domestic').scrollIntoView()")
    mp.wait_for_timeout(500)
    mp.screenshot(path=os.path.join(OUT, "live-coordinators-mobile-390-cards.png"))
    mp.evaluate("document.querySelector('#us').scrollIntoView()")
    mp.wait_for_timeout(500)
    mp.screenshot(path=os.path.join(OUT, "live-coordinators-mobile-390-us.png"))
    m.close()

    # 라이브 홈 내비에 새 페이지 링크가 없는지
    hctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    hp = hctx.new_page()
    hp.goto("https://expomate.co.kr/", wait_until="load", timeout=60000)
    html = hp.content()
    check("live home links coordinators", "coordinators.html" in html, "")
    hctx.close()

    browser.close()

fails = [r for r in results if not r["ok"]]
print(f"\n{len(results)-len(fails)}/{len(results)} passed")
with open("/workspace/work/expomate/verify_live_coordinators_report.json", "w") as f:
    json.dump({"url": URL, "results": results}, f, ensure_ascii=False, indent=1)
