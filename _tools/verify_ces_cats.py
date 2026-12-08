"""CES 2027 섹션 7개 카테고리(+기타)·현장 리포트 10만 원 상품 검증.

사용법:
  python3 _tools/verify_ces_cats.py local   # 로컬 정적 서버
  python3 _tools/verify_ces_cats.py live    # https://expomate.co.kr/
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

if MODE == "local":
    handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
    server = ThreadingHTTPServer(("127.0.0.1", 8783), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    BASE = "http://127.0.0.1:8783/"
else:
    BASE = "https://expomate.co.kr/"

results = []


def check(name, ok, detail=""):
    results.append({"check": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail)[:220] if detail else ""))


HANGUL = re.compile(r"[\uac00-\ud7a3]")


def read_ces(pg):
    return pg.evaluate(
        """() => {
        const sec = document.querySelector('#ces');
        return {
          cats: Array.from(document.querySelectorAll('[data-ces-cat]')).map(e => e.textContent.trim()),
          catData: Array.from(document.querySelectorAll('[data-ces-cat]')).map(e => e.getAttribute('data-ces-cat')),
          plans: Array.from(document.querySelectorAll('[data-ces-plan]')).map(e => e.getAttribute('data-ces-plan')),
          cards: Array.from(document.querySelectorAll('.ces-plans .ces-plan')).map(c => ({
            cls: c.className, h3: c.querySelector('h3').innerText.trim(),
            price: c.querySelector('.price strong').innerText.trim(),
            text: c.innerText.replace(/\\s+/g, ' ')
          })),
          cols: getComputedStyle(document.querySelector('.ces-plans')).gridTemplateColumns,
          sectionText: sec.innerText,
          w: [document.documentElement.scrollWidth, document.documentElement.clientWidth],
          catOptions: Array.from(document.querySelectorAll('#f-category option')).map(o => o.value),
          pkgOptions: Array.from(document.querySelectorAll('#f-package option')).map(o => o.value),
          formAction: document.querySelector('#apply-form').getAttribute('action')
        };
    }"""
    )


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--hide-scrollbars", "--disable-dev-shm-usage", "--disable-gpu"])

    # ---------------- 데스크톱 ----------------
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    page = ctx.new_page()
    cons, bad_resp = [], []
    page.on("console", lambda m: cons.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
    page.on("response", lambda r: bad_resp.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    resp = page.goto(BASE, wait_until="load", timeout=60000)
    page.wait_for_timeout(1200)
    if MODE == "live":
        check("HTTP 200", resp is not None and resp.status == 200, resp.status if resp else "no response")

    page.evaluate("document.querySelector('#ces').scrollIntoView()")
    page.wait_for_timeout(600)
    d = read_ces(page)

    check("categories 8 (7 + 기타)", len(d["cats"]) == 8, d["cats"])
    check(
        "category names",
        d["cats"]
        == [
            "AI·로보틱스",
            "모빌리티·자율주행",
            "디지털 헬스·웰니스",
            "스마트홈·가전·IoT",
            "스타트업·유레카파크",
            "에너지·기후테크·배터리",
            "반도체·컴퓨팅·보안",
            "기타 희망 분야",
        ],
        d["cats"],
    )
    check("plan buttons 3 (리포트는 스마트스토어 바로 결제)", d["plans"] == ["라이트", "스탠다드", "풀패키지"], d["plans"])
    check("plan cards 3", len(d["cards"]) == 3, len(d["cards"]))
    first = d["cards"][0] if d["cards"] else {}
    check("entry card first = 현장 리포트", "ces-plan-entry" in (first.get("cls") or "") and first.get("h3") == "현장 리포트", first)
    check("entry card 100,000원", first.get("price") == "100,000", first.get("price"))
    t = first.get("text", "")
    check(
        "entry card includes photo/카탈로그/PDF/48시간",
        all(k in t for k in ["현장 사진" if False else "촬영", "카탈로그", "PDF", "48시간"]) and "VAT 별도" in t,
        t[:200],
    )
    check("3 columns on desktop", len(d["cols"].split()) == 3, d["cols"])
    check("prices 10만/150만/200만", [c["price"] for c in d["cards"]] == ["100,000", "1,500,000", "2,000,000"], [c["price"] for c in d["cards"]])
    check("form category options 9 (8+선택 안 함)", len(d["catOptions"]) == 9 and "에너지·기후테크·배터리" in d["catOptions"] and "반도체·컴퓨팅·보안" in d["catOptions"], d["catOptions"])
    check("form package option report", any("CES 2027 현장 리포트" in o and "10만원" in o for o in d["pkgOptions"]), d["pkgOptions"])
    check("Formspree backend xoewvlbw intact", d["formAction"] == "https://formspree.io/f/xoewvlbw", d["formAction"])
    check("desktop no horizontal overflow", d["w"][0] <= d["w"][1] + 1, d["w"])

    # 모든 카테고리 클릭 → 폼 연동
    click_report = []
    for label, data in zip(d["cats"], d["catData"]):
        page.click(f'[data-ces-cat="{data}"]')
        page.wait_for_timeout(120)
        st = page.evaluate(
            """(data) => ({
              sel: document.querySelector('#f-category').value,
              pressed: document.querySelector('[data-ces-cat="' + data + '"]').getAttribute('aria-pressed'),
              pressedCount: document.querySelectorAll('[data-ces-cat][aria-pressed="true"]').length,
              etcVisible: !document.querySelector('#f-category-etc-wrap').hidden
            })""",
            data,
        )
        if data == "기타":
            ok = "직접 입력" in st["sel"] and st["etcVisible"] and st["pressed"] == "true"
        else:
            ok = st["sel"] == data and not st["etcVisible"]
        click_report.append({"cat": label, **st, "ok": ok})
        check(f"click {label} -> form", ok and st["pressed"] == "true" and st["pressedCount"] == 1, st)

    # 리포트 카드 CTA → 스마트스토어 바로 결제 링크
    st = page.evaluate(
        """() => { const a = document.querySelector('.ces-plan-entry a.btn');
          return { tag: a ? a.tagName : 'MISSING', href: a ? a.getAttribute('href') : '',
                   target: a ? a.getAttribute('target') : '',
                   small: document.querySelector('.ces-plan-entry .price small').innerText.trim() }; }"""
    )
    check(
        "현장 리포트 card -> smartstore payment link",
        st["tag"] == "A"
        and st["href"] == "https://smartstore.naver.com/globaltrans/products/13934725774"
        and st["target"] == "_blank"
        and "110,000" in st["small"],
        st,
    )

    # JSON-LD
    ld = page.evaluate(
        """() => {
        const out = {offers: [], faqText: ''};
        document.querySelectorAll('script[type="application/ld+json"]').forEach(s => {
          let g;
          try { g = JSON.parse(s.textContent)['@graph'] || []; } catch(e) { out.parseError = true; return; }
          g.forEach(n => {
            if (n['@type'] === 'Service' && n.offers) out.offers = n.offers.map(o => o.name + '|' + o.price + '|' + o.priceCurrency + '|' + o.valueAddedTaxIncluded);
            if (n['@type'] === 'FAQPage') (n.mainEntity || []).forEach(q => { if (q.name.indexOf('카테고리별') > -1) out.faqText = q.acceptedAnswer.text; });
          });
        });
        return out;
    }"""
    )
    check("JSON-LD parses", not ld.get("parseError"), ld.get("parseError"))
    check("JSON-LD report offer 100000/VAT별도", "CES 2027 카테고리 현장 리포트|100000|KRW|false" in ld["offers"], ld["offers"])
    check(
        "JSON-LD FAQ 7 cats + 10만원",
        all(k in ld["faqText"] for k in ["에너지·기후테크·배터리", "반도체·컴퓨팅·보안", "현장 리포트 10만원"]),
        ld["faqText"][:160],
    )

    # 이모지 없음 (CES 섹션)
    emoji = [ch for ch in d["sectionText"] if 0x1F300 <= ord(ch) <= 0x1FAFF or 0x2600 <= ord(ch) <= 0x27BF or ord(ch) == 0xFE0F]
    check("no emoji in CES section", not emoji, emoji[:8])

    check("console clean (desktop)", not cons, cons[:4])
    check("no 4xx/5xx (desktop)", not bad_resp, bad_resp[:4])

    # 스크린샷 (데스크톱)
    page.evaluate("document.querySelector('#ces').scrollIntoView()")
    page.wait_for_timeout(500)
    el = page.query_selector("#ces")
    el.screenshot(path=os.path.join(SHOTS, f"ces-cats7-report10-desktop{'' if MODE=='local' else '-live'}.png"))
    page.close()
    ctx.close()

    # ---------------- 다국어 확인 ----------------
    for lang in ["en", "zh", "ja", "vi"]:
        lctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        pg2 = lctx.new_page()
        pg2.goto(BASE + "?lang=" + lang, wait_until="load", timeout=60000)
        pg2.wait_for_timeout(1000)
        txt = pg2.evaluate("() => document.querySelector('#ces').innerText")
        hangul = [ln for ln in txt.split("\n") if HANGUL.search(ln)]
        check(f"[{lang}] CES section translated (no Korean)", not hangul, hangul[:4])
        pkg = pg2.evaluate("() => Array.from(document.querySelectorAll('#f-package option')).map(o => o.textContent.trim())")
        check(f"[{lang}] package option translated", not any(HANGUL.search(x) for x in pkg), pkg[4:7])
        faq = pg2.evaluate("() => document.querySelector('[data-i18n-block=\"home.faq7\"]').innerText")
        check(f"[{lang}] FAQ translated", not HANGUL.search(faq), faq[:80])
        nav = pg2.evaluate("() => document.querySelector('a[href=\"#reports\"]') ? document.querySelector('a[href=\"#reports\"]').innerText.trim() : 'MISSING'")
        check(f"[{lang}] nav 리포트 label intact", nav not in ("", "MISSING") and not HANGUL.search(nav), nav)
        lctx.close()

    # ---------------- 모바일 ----------------
    mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    mp = mctx.new_page()
    mcons = []
    mp.on("console", lambda m: mcons.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    mp.goto(BASE, wait_until="load", timeout=60000)
    mp.wait_for_timeout(1000)
    m = read_ces(mp)
    check("mobile single column", len(m["cols"].split()) == 1, m["cols"])
    check("mobile no horizontal overflow", m["w"][0] <= m["w"][1] + 1, m["w"])
    check("mobile 3 cards", len(m["cards"]) == 3, len(m["cards"]))
    mp.click('[data-ces-cat="반도체·컴퓨팅·보안"]')
    mp.wait_for_timeout(300)
    st = mp.evaluate("() => ({sel: document.querySelector('#f-category').value, w: [document.documentElement.scrollWidth, document.documentElement.clientWidth]})")
    check("mobile new category click", st["sel"] == "반도체·컴퓨팅·보안" and st["w"][0] <= st["w"][1] + 1, st)
    check("console clean (mobile)", not mcons, mcons[:3])
    mp.evaluate("document.querySelector('#ces').scrollIntoView()")
    mp.wait_for_timeout(500)
    tag = "" if MODE == "local" else "-live"
    mp.evaluate("() => { const c = document.querySelector('.ces-plans'); window.scrollTo(0, c.getBoundingClientRect().top + window.scrollY - 90); }")
    mp.wait_for_timeout(400)
    mp.screenshot(path=os.path.join(SHOTS, f"ces-cats7-report10-mobile{tag}-1.png"))
    mp.evaluate("window.scrollBy(0, 700)")
    mp.wait_for_timeout(400)
    mp.screenshot(path=os.path.join(SHOTS, f"ces-cats7-report10-mobile{tag}-2.png"))
    mp.evaluate("window.scrollBy(0, 700)")
    mp.wait_for_timeout(400)
    mp.screenshot(path=os.path.join(SHOTS, f"ces-cats7-report10-mobile{tag}-3.png"))
    mp.close()
    mctx.close()

    # 중간 폭(태블릿 가로) 오버플로 확인
    for w in [768, 1024, 1440]:
        c3 = browser.new_context(viewport={"width": w, "height": 900}, locale="ko-KR")
        p3 = c3.new_page()
        p3.goto(BASE, wait_until="load", timeout=60000)
        p3.wait_for_timeout(700)
        s = p3.evaluate("() => ({w: [document.documentElement.scrollWidth, document.documentElement.clientWidth], cols: getComputedStyle(document.querySelector('.ces-plans')).gridTemplateColumns})")
        check(f"{w}px no overflow", s["w"][0] <= s["w"][1] + 1, s)
        c3.close()

    browser.close()

ok = sum(1 for r in results if r["ok"])
total = len(results)
print(f"\nRESULT {ok}/{total} passed, {total - ok} failed")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"verify_ces_cats_{MODE}_report.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump({"mode": MODE, "base": BASE, "ok": ok, "total": total, "results": results}, f, ensure_ascii=False, indent=2)
print("report:", out)
sys.exit(0 if ok == total else 1)
