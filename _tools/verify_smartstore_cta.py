"""CES 2027 현장 리포트 카드 → 스마트스토어 바로 결제 링크 검증.

사용법:
  python3 _tools/verify_smartstore_cta.py local   # 로컬 정적 서버 (127.0.0.1:8784)
  python3 _tools/verify_smartstore_cta.py live    # https://expomate.co.kr/
"""
import functools
import json
import os
import re
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

MODE = sys.argv[1] if len(sys.argv) > 1 else "local"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "shots")
os.makedirs(SHOTS, exist_ok=True)

SMARTSTORE = "https://smartstore.naver.com/globaltrans/products/13934725774"

if MODE == "local":
    handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
    server = ThreadingHTTPServer(("127.0.0.1", 8784), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    BASE = "http://127.0.0.1:8784/"
else:
    BASE = "https://expomate.co.kr/"

results = []
HANGUL = re.compile(r"[\uac00-\ud7a3]")


def check(name, ok, detail=""):
    results.append({"check": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("PASS " if ok else "FAIL ") + name + ("" if not detail else " | " + str(detail)[:240]))


READ_CTA = """() => {
  const card = document.querySelector('.ces-plans .ces-plan.ces-plan-entry');
  const cta = card.querySelector('a.btn, button.btn');
  return {
    h3: card.querySelector('h3').innerText.trim(),
    priceNum: card.querySelector('.price strong').innerText.trim(),
    priceUnit: card.querySelector('.price > span').innerText.trim(),
    priceSmall: card.querySelector('.price small').innerText.trim(),
    ctaTag: cta.tagName,
    ctaText: cta.innerText.trim(),
    href: cta.getAttribute('href'),
    target: cta.getAttribute('target'),
    rel: cta.getAttribute('rel'),
    note: document.querySelector('.ces-note').innerText.trim(),
    otherPlans: Array.from(document.querySelectorAll('.ces-plans .ces-plan:not(.ces-plan-entry) button[data-ces-plan]')).map(b => b.innerText.trim()),
    ga4: !!document.querySelector('script[src*="googletagmanager.com/gtag/js?id=G-H2X9TV93GW"]'),
    dataLayer: Array.isArray(window.dataLayer),
    w: [document.documentElement.scrollWidth, document.documentElement.clientWidth]
  };
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--hide-scrollbars", "--disable-dev-shm-usage", "--disable-gpu"])

    # ---------------- 데스크톱 ----------------
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    page = ctx.new_page()
    cons, bad = [], []
    page.on("console", lambda m: cons.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: cons.append(f"pageerror: {e}"))
    page.on("response", lambda r: bad.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    resp = page.goto(BASE, wait_until="load", timeout=60000)
    page.wait_for_timeout(1500)
    if MODE == "live":
        check("HTTP 200", resp is not None and resp.status == 200, resp.status if resp else "no response")

    page.evaluate("document.querySelector('#ces').scrollIntoView()")
    page.wait_for_timeout(500)
    d = page.evaluate(READ_CTA)
    print(json.dumps(d, ensure_ascii=False, indent=1))

    check("card title 현장 리포트", d["h3"] == "현장 리포트", d["h3"])
    check("price number 100,000", d["priceNum"] == "100,000", d["priceNum"])
    check("price unit 원", d["priceUnit"] == "원", d["priceUnit"])
    check(
        "price note VAT 별도 + 카드 결제 110,000원",
        "VAT 별도" in d["priceSmall"] and "110,000" in d["priceSmall"],
        d["priceSmall"],
    )
    check("CTA is anchor", d["ctaTag"] == "A", d["ctaTag"])
    check("CTA href = smartstore product", d["href"] == SMARTSTORE, d["href"])
    check("CTA target=_blank", d["target"] == "_blank", d["target"])
    check("CTA rel noopener", "noopener" in (d["rel"] or ""), d["rel"])
    check("CTA label", "바로 결제" in d["ctaText"], d["ctaText"])
    check("other 2 plan buttons intact (폼 이동 유지)", d["otherPlans"] == ["라이트로 사전예약", "스탠다드로 사전예약"], d["otherPlans"])
    check("section note explains smartstore payment", "스마트스토어" in d["note"] and "110,000" in d["note"], d["note"])
    check("GA4 gtag.js G-H2X9TV93GW intact", d["ga4"] and d["dataLayer"], f"gtag={d['ga4']} dataLayer={d['dataLayer']}")
    check("desktop no horizontal overflow", d["w"][0] <= d["w"][1] + 1, d["w"])

    # 라이트/스탠다드 버튼 → 폼 이동 기능 유지
    for plan, expect in [("라이트", "CES 2027 라이트 (150만원)"), ("스탠다드", "CES 2027 스탠다드 (200만원)")]:
        page.click(f'[data-ces-plan="{plan}"]')
        page.wait_for_timeout(800)
        st = page.evaluate("() => ({expo: document.querySelector('#f-expo').value, pkg: document.querySelector('#f-package').value})")
        check(f"{plan} 버튼 → 신청 폼 연동 유지", st["expo"] == "CES 2027" and st["pkg"] == expect, st)

    # CTA 클릭 → 새 탭으로 스마트스토어 상품 페이지
    page.evaluate("document.querySelector('#ces').scrollIntoView()")
    page.wait_for_timeout(300)
    with ctx.expect_page(timeout=30000) as newp:
        page.click(".ces-plan-entry a.btn")
    popup = newp.value
    popup.wait_for_load_state("domcontentloaded", timeout=45000)
    check("CTA opens smartstore in new tab", SMARTSTORE.split("//")[1] in popup.url, popup.url)
    popup.close()

    check("console errors 0 (desktop)", not cons, cons[:4])
    check("no 4xx/5xx (desktop)", not bad, bad[:4])

    page.evaluate("document.querySelector('#ces').scrollIntoView()")
    page.wait_for_timeout(400)
    page.query_selector("#ces").screenshot(path=os.path.join(SHOTS, f"ces-smartstore-cta-desktop{'-live' if MODE == 'live' else ''}.png"))
    page.query_selector(".ces-plan-entry").screenshot(path=os.path.join(SHOTS, f"ces-smartstore-card{'-live' if MODE == 'live' else ''}.png"))
    page.close()
    ctx.close()

    # ---------------- 5개 언어 ----------------
    for lang in ["ko", "en", "zh", "ja", "vi"]:
        lctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        pg = lctx.new_page()
        pg.goto(BASE + ("?lang=" + lang if lang != "ko" else ""), wait_until="load", timeout=60000)
        pg.wait_for_timeout(1200)
        t = pg.evaluate(READ_CTA)
        if lang == "ko":
            ok = "바로 결제" in t["ctaText"]
            check("[ko] CTA label", ok, t["ctaText"])
        else:
            check(f"[{lang}] CTA text translated (no Korean)", t["ctaText"] and not HANGUL.search(t["ctaText"]), t["ctaText"])
            check(f"[{lang}] price note translated (no Korean)", t["priceSmall"] and not HANGUL.search(t["priceSmall"]), t["priceSmall"])
            check(f"[{lang}] section note translated (no Korean)", t["note"] and not HANGUL.search(t["note"]), t["note"])
            check(f"[{lang}] CTA href intact", t["href"] == SMARTSTORE, t["href"])
        check(f"[{lang}] no horizontal overflow", t["w"][0] <= t["w"][1] + 1, t["w"])
        lctx.close()

    # ---------------- 모바일 ----------------
    mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    mp = mctx.new_page()
    mcons = []
    mp.on("console", lambda m: mcons.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    mp.on("pageerror", lambda e: mcons.append(f"pageerror: {e}"))
    mp.goto(BASE, wait_until="load", timeout=60000)
    mp.wait_for_timeout(1200)
    m = mp.evaluate(READ_CTA)
    check("mobile CTA href intact", m["href"] == SMARTSTORE, m["href"])
    check("mobile price note visible", "110,000" in m["priceSmall"], m["priceSmall"])
    check("mobile no horizontal overflow", m["w"][0] <= m["w"][1] + 1, m["w"])
    check("console errors 0 (mobile)", not mcons, mcons[:3])
    mp.evaluate("document.querySelector('.ces-plan-entry').scrollIntoView({block:'center'})")
    mp.wait_for_timeout(500)
    mp.query_selector(".ces-plan-entry").screenshot(path=os.path.join(SHOTS, f"ces-smartstore-card-mobile{'-live' if MODE == 'live' else ''}.png"))
    mctx.close()
    browser.close()

passed = sum(1 for r in results if r["ok"])
print(f"\n{MODE}: {passed}/{len(results)} passed")
out = os.path.join(ROOT, "_tools", f"verify_smartstore_cta_{MODE}_report.json")
json.dump(results, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("report:", out)
sys.exit(0 if passed == len(results) else 1)
