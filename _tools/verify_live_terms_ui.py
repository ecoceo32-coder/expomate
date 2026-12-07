"""verify_live_terms_ui.py — 라이브(expomate.co.kr) 이용약관 페이지 브라우저 검사

- /terms.html 조문 14개·부칙 렌더, 목차 앵커 클릭 이동(고정 헤더에 가리지 않음)
- 푸터 '이용약관' 링크 클릭 → /terms.html 이동(홈·코디 현황·블로그)
- 데스크톱 1280 · 모바일 390 스크린샷 저장
"""
import json
import os
import sys

os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"

from playwright.sync_api import sync_playwright

BASE = "https://expomate.co.kr"
OUT = "shots/terms-20261208-live"
os.makedirs(OUT, exist_ok=True)

results = []


def check(name, ok, detail=""):
    results.append({"check": name, "ok": bool(ok), "detail": str(detail)[:300]})
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)[:160]) if detail else ""))


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--hide-scrollbars"])

    # ---------- 데스크톱 ----------
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    pg = ctx.new_page()
    errs = []
    pg.on("console", lambda m: errs.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    resp = pg.goto(BASE + "/terms.html?cb=20261208b", wait_until="load", timeout=45000)
    pg.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
    pg.wait_for_timeout(700)
    check("라이브 terms 200", resp is not None and resp.status == 200, resp.status if resp else None)

    st = pg.evaluate("""() => {
        const arts = [...document.querySelectorAll('article.legal-article')];
        const heads = arts.map(a => (a.querySelector('h2') || {}).innerText || '');
        const clauses = heads.filter(h => /^제\\d+조/.test(h.trim()));
        return {arts: arts.length, clauses: clauses.length, last: heads[heads.length-1],
                h1: (document.querySelector('h1')||{}).innerText||'',
                canon: (document.querySelector('link[rel=canonical]')||{}).href||''};
    }""")
    check("라이브 조문 14개 + 부칙", st["clauses"] == 14 and st["arts"] == 15 and st["last"] == "부칙", st)
    check("라이브 canonical", st["canon"] == BASE + "/terms.html", st["canon"])

    pg.screenshot(path=f"{OUT}/live-terms-desktop-1280-top.png")
    pg.click('nav.legal-toc a[href="#article-8"]')
    pg.wait_for_timeout(700)
    anchor = pg.evaluate("""() => {
        const r = document.getElementById('article-8').getBoundingClientRect();
        return {hash: location.hash, top: Math.round(r.top),
                header: Math.round(document.querySelector('.site-header').getBoundingClientRect().height)};
    }""")
    check("라이브 목차 앵커 이동(#article-8)", anchor["hash"] == "#article-8" and -2 <= anchor["top"] <= anchor["header"] + 60, anchor)
    pg.screenshot(path=f"{OUT}/live-terms-desktop-1280-article8.png")
    pg.evaluate("window.scrollTo(0,0)")
    pg.evaluate("document.querySelector('.legal-toc').style.position = 'static'")
    pg.wait_for_timeout(400)
    pg.screenshot(path=f"{OUT}/live-terms-desktop-1280-full.png", full_page=True)
    pg.evaluate("document.querySelector('.legal-toc').style.position = ''")

    click_bad = []
    for path in ["/", "/coordinators.html", "/blog/", "/exhibitions/", "/recruit/", "/thanks.html"]:
        r = pg.goto(BASE + path + ("?cb=20261208b" if "?" not in path else ""), wait_until="load", timeout=45000)
        pg.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
        pg.wait_for_timeout(300)
        n = pg.locator('.footer-legal a[href="/terms.html"]').count()
        if (r is None or r.status != 200) or n != 1:
            click_bad.append((path, n, r.status if r else None))
            continue
        pg.click('.footer-legal a[href="/terms.html"]')
        pg.wait_for_load_state("load")
        pg.wait_for_timeout(300)
        if pg.url.split("?")[0].rstrip("/") != BASE + "/terms.html":
            click_bad.append((path, "nav", pg.url))
    check("라이브 푸터 링크 클릭 → /terms.html", not click_bad, click_bad)
    check("라이브 terms 콘솔 오류 없음", not errs, errs[:3])
    ctx.close()

    # ---------- 모바일 390 ----------
    m = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR")
    mp = m.new_page()
    mp.goto(BASE + "/terms.html?cb=20261208b", wait_until="load", timeout=45000)
    mp.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
    mp.wait_for_timeout(700)
    st = mp.evaluate("""() => ({
        ov: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        cols: getComputedStyle(document.querySelector('.legal-layout')).gridTemplateColumns.split(' ').length,
        toc: document.querySelectorAll('nav.legal-toc a').length
    })""")
    check("라이브 모바일 390 넘침 없음·1단·목차 15", st["ov"] <= 1 and st["cols"] == 1 and st["toc"] == 15, st)
    mp.screenshot(path=f"{OUT}/live-terms-mobile-390-top.png")
    mp.evaluate("document.getElementById('article-8').scrollIntoView()")
    mp.wait_for_timeout(400)
    mp.screenshot(path=f"{OUT}/live-terms-mobile-390-article8.png")
    mp.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    mp.wait_for_timeout(400)
    mp.screenshot(path=f"{OUT}/live-terms-mobile-390-footer.png")
    m.close()
    browser.close()

fails = [r for r in results if not r["ok"]]
print(f"\n{len(results) - len(fails)}/{len(results)} passed")
with open(f"{OUT}/report.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=1)
sys.exit(0 if not fails else 1)
