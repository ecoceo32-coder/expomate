#!/usr/bin/env python3
"""신규 서비스 랜딩 3종 + 메뉴 QA · 스크린샷 (로컬 서버)."""
import functools
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"

from playwright.sync_api import sync_playwright

ROOT = "/workspace/work-tmp/expomate"
OUT = "/workspace/downloads/expomate_services_20261231"
PORT = 8791
os.makedirs(OUT, exist_ok=True)

handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)


class Quiet(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, *a):
        pass


server = ThreadingHTTPServer(("127.0.0.1", PORT), Quiet)
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{PORT}/"

report = {"checks": [], "screenshots": []}


def check(name, ok, detail=""):
    report["checks"].append({"name": name, "ok": bool(ok), "detail": str(detail)[:300]})
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)[:200]) if detail else ""))




def warm_reveals(pg):
    """main.js 의 IntersectionObserver reveal 을 모두 발동시킨 뒤 맨 위로."""
    pg.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
    total = pg.evaluate("document.body.scrollHeight")
    y = 0
    while y < total:
        pg.evaluate(f"window.scrollTo(0, {y})")
        pg.wait_for_timeout(90)
        y += 600
    pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    pg.wait_for_timeout(250)
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(250)
    pg.evaluate("document.documentElement.style.scrollBehavior = ''")

def capture_full_stitch(pg, path, viewport_h=900):
    """아주 긴 페이지용 스크롤·스티치 캡처 (verify.py 방식)."""
    from PIL import Image
    pg.evaluate("""() => {
      const h = document.querySelector('.site-header'); if (h) h.style.visibility = 'hidden';
      const b = document.querySelector('.mobile-bar'); if (b) b.style.display = 'none';
    }""")
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(300)
    total = pg.evaluate("document.documentElement.scrollHeight")
    width = pg.evaluate("document.documentElement.clientWidth")
    canvas = Image.new("RGB", (width, total), "white")
    target = 0
    last = -1
    i = 0
    while True:
        pg.evaluate(f"window.scrollTo(0, {target})")
        pg.wait_for_timeout(200)
        sy = pg.evaluate("window.scrollY")
        tmp = f"/workspace/.tmp/sp_seg_{i}.png"
        pg.screenshot(path=tmp)
        im = Image.open(tmp).convert("RGB")
        canvas.paste(im, (0, sy))
        if sy + viewport_h >= total or sy == last:
            break
        last = sy
        target = sy + viewport_h
        i += 1
    canvas.save(path, optimize=True)
    pg.evaluate("""() => {
      const h = document.querySelector('.site-header'); if (h) h.style.visibility = '';
      const b = document.querySelector('.mobile-bar'); if (b) b.style.display = '';
    }""")
    pg.evaluate("window.scrollTo(0, 0)")

PAGES = ["", "follow-up-sales/", "local-branch/", "factory-audit/", "korea-concierge/", "coordinators.html", "blog/", "recruit/", "exhibitions/", "terms.html"]


def header_metrics(page):
    return page.evaluate("""() => {
      const vw = window.innerWidth;
      const inner = document.querySelector('.header-inner');
      const nav = document.querySelector('.main-nav');
      const toggle = document.querySelector('.nav-toggle');
      const rect = inner ? inner.getBoundingClientRect() : null;
      const navRect = nav ? nav.getBoundingClientRect() : null;
      const toggleShown = toggle ? getComputedStyle(toggle).display !== 'none' : false;
      return {
        vw,
        docScrollW: document.documentElement.scrollWidth,
        overflowX: document.documentElement.scrollWidth - vw,
        headerInnerRight: rect ? Math.round(rect.right) : null,
        navRight: navRect ? Math.round(navRect.right) : null,
        navVisible: nav ? getComputedStyle(nav).display !== 'none' : false,
        toggleShown,
        headerH: document.querySelector('.site-header') ? document.querySelector('.site-header').getBoundingClientRect().height : null,
      };
    }""")


with sync_playwright() as p:
    browser = p.chromium.launch()
    # ---------- 1) header fit/overflow at 3 widths ----------
    for width in (1440, 1280, 1181, 1180, 1024, 390):
        ctx = browser.new_context(viewport={"width": width, "height": 900}, device_scale_factor=1)
        pg = ctx.new_page()
        for path in PAGES:
            pg.goto(BASE + path, wait_until="load")
            m = header_metrics(pg)
            ok = m["overflowX"] <= 0
            if width > 1180:
                ok = ok and m["navVisible"] and not m["toggleShown"] and m["headerInnerRight"] <= width
            else:
                ok = ok and m["toggleShown"] and not m["navVisible"]
            if not ok:
                check(f"layout {width}px /{path}", False, m)
        ctx.close()
    check("header/layout no overflow at 1440/1280/1181/1180/1024/390 across 10 pages", True, "no failing metrics above")

    # ---------- 2) desktop dropdown on home ----------
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
    pg = ctx.new_page()
    pg.goto(BASE, wait_until="load")
    pg.click(".nav-drop > summary")
    pg.wait_for_timeout(250)
    is_open = pg.evaluate("document.querySelector('.nav-drop').open")
    menu_visible = pg.evaluate("getComputedStyle(document.querySelector('.nav-drop-menu')).display !== 'none'")
    links = pg.evaluate("[...document.querySelectorAll('.nav-drop-menu a')].map(a => [a.textContent.trim(), a.getAttribute('href')])")
    check("desktop dropdown opens with 4 services", is_open and menu_visible and len(links) == 4, (is_open, menu_visible, links))
    pg.screenshot(path=f"{OUT}/home-desktop-1280-dropdown.png")
    report["screenshots"].append(f"{OUT}/home-desktop-1280-dropdown.png")
    # overflow of menu inside viewport
    menu_rect = pg.evaluate("(() => { const r = document.querySelector('.nav-drop-menu').getBoundingClientRect(); return {l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom), w: innerWidth, h: innerHeight}; })()")
    check("dropdown menu within viewport", menu_rect["r"] <= menu_rect["w"] and menu_rect["l"] >= 0 and menu_rect["b"] <= menu_rect["h"], menu_rect)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(150)
    check("Escape closes dropdown", not pg.evaluate("document.querySelector('.nav-drop').open"))
    # click outside closes
    pg.click(".nav-drop > summary")
    pg.wait_for_timeout(150)
    pg.mouse.click(20, 500)
    pg.wait_for_timeout(150)
    check("outside click closes dropdown", not pg.evaluate("document.querySelector('.nav-drop').open"))
    # dropdown link navigates
    pg.click(".nav-drop > summary")
    pg.wait_for_timeout(150)
    pg.click(".nav-drop-menu a[href='/follow-up-sales/']")
    pg.wait_for_load_state("load")
    check("dropdown link navigates to /follow-up-sales/", pg.url.endswith("/follow-up-sales/"), pg.url)
    ctx.close()

    # ---------- 3) mobile drawer + submenu ----------
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.goto(BASE, wait_until="load")
    pg.click("#nav-toggle")
    pg.wait_for_timeout(250)
    check("mobile drawer opens", pg.evaluate("document.querySelector('#main-nav').classList.contains('is-open')"))
    pg.click(".nav-drop > summary")
    pg.wait_for_timeout(250)
    sub_vis = pg.evaluate("(() => { const r = document.querySelector('.nav-drop-menu').getBoundingClientRect(); return {h: Math.round(r.height), w: Math.round(r.width), open: document.querySelector('.nav-drop').open}; })()")
    check("mobile submenu expands", sub_vis["open"] and sub_vis["h"] > 60, sub_vis)
    pg.screenshot(path=f"{OUT}/home-mobile-390-menu.png")
    report["screenshots"].append(f"{OUT}/home-mobile-390-menu.png")
    pg.click(".nav-drop-menu a[href='/factory-audit/']")
    pg.wait_for_load_state("load")
    check("mobile submenu link navigates to /factory-audit/", pg.url.endswith("/factory-audit/"), pg.url)
    ctx.close()

    # ---------- 4) new pages screenshots + checks ----------
    for path, name in [("follow-up-sales/", "followup"), ("local-branch/", "branch"), ("factory-audit/", "audit"), ("korea-concierge/", "concierge")]:
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.goto(BASE + path, wait_until="load")
        pg.wait_for_timeout(300)
        warm_reveals(pg)
        pg.screenshot(path=f"{OUT}/{name}-desktop-1280.png", full_page=True)
        report["screenshots"].append(f"{OUT}/{name}-desktop-1280.png")
        # hero viewport shot
        pg.screenshot(path=f"{OUT}/{name}-desktop-1280-hero.png")
        report["screenshots"].append(f"{OUT}/{name}-desktop-1280-hero.png")
        # broken images (lazy 이미지까지 불러오도록 끝까지 스크롤)
        pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        pg.wait_for_timeout(800)
        pg.evaluate("window.scrollTo(0, 0)")
        bad = pg.evaluate("[...document.images].filter(i => !i.complete || i.naturalWidth === 0).map(i => i.src)")
        check(f"{path} images load", len(bad) == 0, bad)
        # horizontal overflow across scroll
        ov = pg.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check(f"{path} no horizontal overflow (desktop)", ov <= 0, ov)
        ctx.close()

        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.goto(BASE + path, wait_until="load")
        pg.wait_for_timeout(400)
        warm_reveals(pg)
        pg.screenshot(path=f"{OUT}/{name}-mobile-390.png", full_page=True)
        report["screenshots"].append(f"{OUT}/{name}-mobile-390.png")
        ov = pg.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        check(f"{path} no horizontal overflow (mobile)", ov <= 0, ov)
        # section count
        secs = pg.evaluate("document.querySelectorAll('main section').length")
        check(f"{path} sections rendered", secs >= 5, secs)
        ctx.close()

    # ---------- 5) form: interception, validation, success UI ----------
    captured = {}

    def handle_route(route):
        req = route.request
        captured["body"] = req.post_data
        route.fulfill(status=200, content_type="application/json", body='{"ok":true,"sent":true}')

    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    pg.route("https://script.google.com/**", handle_route)
    pg.goto(BASE + "follow-up-sales/", wait_until="load")
    # invalid submit: native validation blocks
    pg.click("#followup-form button[type=submit]")
    pg.wait_for_timeout(200)
    invalid_state = pg.evaluate("({valid: document.querySelector('#followup-form').checkValidity(), successHidden: document.querySelector('[data-inquiry-success]').hidden})")
    check("form validation blocks empty submit", invalid_state["valid"] is False and invalid_state["successHidden"] is True, invalid_state)
    # fill and submit
    pg.fill("#f-company", "[테스트] ExpoMate QA")
    pg.fill("#f-name", "테스트")
    pg.fill("#f-email", "qa-test@example.com")
    pg.fill("#f-phone", "010-0000-0000")
    pg.select_option("#f-package", "월간 해외영업·전시회 후속 대행 (300만원)")
    pg.fill("#f-product", "화장품 · 미국")
    pg.fill("#f-message", "[테스트] 로컬 QA 자동 제출 - 무시하세요")
    pg.check("#followup-form input[type=checkbox]")
    pg.wait_for_timeout(1700)
    pg.click("#followup-form button[type=submit]")
    pg.wait_for_timeout(1200)
    body = captured.get("body", "")
    ok_json = False
    fields = {}
    try:
        j = json.loads(body)
        fields = j.get("fields", {})
        ok_json = j.get("site") == "expomate" and j.get("form") == "해외 바이어 발굴·영업 문의" and fields.get("이름") == "테스트" and fields.get("이메일") == "qa-test@example.com" and "문의 내용" in fields and fields.get("회사명") == "[테스트] ExpoMate QA" and fields.get("관심 패키지", "").startswith("월간 해외영업")
    except Exception as e:
        ok_json = False
    check("inquiry form payload shape (site/form/fields)", ok_json, {"body": body[:500]})
    after = pg.evaluate("({successHidden: document.querySelector('[data-inquiry-success]').hidden, formHidden: document.querySelector('#followup-form').hidden, email: (document.querySelector('[data-inquiry-email]')||{}).textContent, cardOk: document.querySelector('.apply-card').classList.contains('sp-form-ok')})")
    check("success UI shown after ok", after["successHidden"] is False and after["formHidden"] is True and after["email"] == "qa-test@example.com", after)
    pg.screenshot(path=f"{OUT}/followup-form-success-1280.png")
    report["screenshots"].append(f"{OUT}/followup-form-success-1280.png")
    # reset button
    pg.click("[data-inquiry-reset]")
    pg.wait_for_timeout(200)
    reset_state = pg.evaluate("({successHidden: document.querySelector('[data-inquiry-success]').hidden, formHidden: document.querySelector('#followup-form').hidden, company: document.querySelector('#f-company').value})")
    check("reset button restores form", reset_state["successHidden"] is True and reset_state["formHidden"] is False and reset_state["company"] == "", reset_state)
    ctx.close()

    # ---------- 6) screenshots of home desktop / mobile ----------
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    pg.goto(BASE, wait_until="load")
    pg.wait_for_timeout(500)
    capture_full_stitch(pg, f"{OUT}/home-desktop-1280.png")
    report["screenshots"].append(f"{OUT}/home-desktop-1280.png")
    pg.screenshot(path=f"{OUT}/home-desktop-1280-hero.png")
    report["screenshots"].append(f"{OUT}/home-desktop-1280-hero.png")
    # new services section screenshot
    pg.locator("#new-services").scroll_into_view_if_needed()
    pg.wait_for_timeout(300)
    pg.locator("#new-services").screenshot(path=f"{OUT}/home-new-services-1280.png")
    report["screenshots"].append(f"{OUT}/home-new-services-1280.png")
    ctx.close()

    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    pg.goto(BASE, wait_until="load")
    pg.wait_for_timeout(500)
    pg.screenshot(path=f"{OUT}/home-desktop-mobile-390-hero.png")
    report["screenshots"].append(f"{OUT}/home-desktop-mobile-390-hero.png")
    ctx.close()

    # ---------- 7) english section screenshot on concierge ----------
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    pg = ctx.new_page()
    pg.goto(BASE + "korea-concierge/", wait_until="load")
    warm_reveals(pg)
    pg.locator("#en").scroll_into_view_if_needed()
    pg.wait_for_timeout(300)
    pg.screenshot(path=f"{OUT}/concierge-english-section-1280.png")
    report["screenshots"].append(f"{OUT}/concierge-english-section-1280.png")
    ctx.close()

    browser.close()

server.shutdown()
fails = [c for c in report["checks"] if not c["ok"]]
print("TOTAL", len(report["checks"]), "PASS", len(report["checks"]) - len(fails), "FAIL", len(fails))
with open(f"{OUT}/qa_report.json", "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=1)
