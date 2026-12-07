"""shots_contact_20261208.py — 연락처 정리·메뉴 추가 검증용 스크린샷"""
import functools
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
server = ThreadingHTTPServer(("127.0.0.1", 8788), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:8788"
OUT = "shots/contact-20261208"
os.makedirs(OUT, exist_ok=True)

FREEZE = """
  html, body { scroll-behavior: auto !important; }
  *, *::before, *::after { transition: none !important; animation: none !important; }
  .reveal { opacity: 1 !important; transform: none !important; }
"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--force-device-scale-factor=1", "--hide-scrollbars"])

    # 데스크톱 1280
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    pg = ctx.new_page()
    pg.goto(BASE + "/", wait_until="load", timeout=45000)
    pg.add_style_tag(content=FREEZE)
    pg.wait_for_timeout(500)
    info = pg.evaluate("""() => {
      const nav = document.querySelector('#main-nav');
      const hdr = document.querySelector('.header-inner');
      const links = [...nav.querySelectorAll('a')].filter(a => a.getBoundingClientRect().width > 0);
      return {
        navOverflow: nav.scrollWidth - nav.clientWidth,
        headerOverflow: hdr.scrollWidth - hdr.clientWidth,
        rows: [...new Set(links.map(a => Math.round(a.getBoundingClientRect().top)))].length,
        links: links.map(a => a.textContent.trim())
      };
    }""")
    print("desktop 1280:", info)
    pg.screenshot(path=f"{OUT}/home-desktop-header-1280.png", clip={"x": 0, "y": 0, "width": 1280, "height": 110})
    pg.evaluate("document.querySelector('.site-footer').scrollIntoView({block:'end'})")
    pg.wait_for_timeout(400)
    pg.screenshot(path=f"{OUT}/home-desktop-footer-1280.png")
    pg.evaluate("document.querySelector('#apply').scrollIntoView({block:'start'})")
    pg.wait_for_timeout(300)
    pg.screenshot(path=f"{OUT}/home-desktop-apply-1280.png")
    ctx.close()

    # 데스크톱 1440 (가장 흔한 노트북/데스크톱)
    ctx2 = b.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR")
    p2 = ctx2.new_page()
    p2.goto(BASE + "/", wait_until="load", timeout=45000)
    p2.wait_for_timeout(400)
    o2 = p2.evaluate("""() => {
      const nav = document.querySelector('#main-nav');
      const hdr = document.querySelector('.header-inner');
      return {navOverflow: nav.scrollWidth - nav.clientWidth, headerOverflow: hdr.scrollWidth - hdr.clientWidth,
              rows: [...new Set([...nav.querySelectorAll('a')].map(a => Math.round(a.getBoundingClientRect().top)))].length};
    }""")
    print("desktop 1440:", o2)
    p2.screenshot(path=f"{OUT}/home-desktop-header-1440.png", clip={"x": 0, "y": 0, "width": 1440, "height": 110})
    ctx2.close()

    # 모바일 390 — 햄버거 메뉴 · 푸터
    m = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    mp = m.new_page()
    mp.goto(BASE + "/", wait_until="load", timeout=45000)
    mp.add_style_tag(content=FREEZE)
    mp.wait_for_timeout(500)
    mp.screenshot(path=f"{OUT}/home-mobile-390-top.png")
    mp.click("#nav-toggle")
    mp.wait_for_timeout(400)
    mp.screenshot(path=f"{OUT}/home-mobile-390-menu.png")
    menu = mp.evaluate("""() => {
      const nav = document.querySelector('#main-nav');
      const links = [...nav.querySelectorAll('a')].filter(a => a.getBoundingClientRect().width > 0).map(a => a.textContent.trim());
      const r = nav.getBoundingClientRect();
      return {links, navBottom: Math.round(r.bottom), viewportH: window.innerHeight};
    }""")
    print("mobile menu:", menu)
    mp.click("#nav-toggle")
    mp.wait_for_timeout(300)
    mp.evaluate("document.querySelector('.site-footer').scrollIntoView({block:'end'})")
    mp.wait_for_timeout(400)
    mp.screenshot(path=f"{OUT}/home-mobile-390-footer.png")
    ov = mp.evaluate("() => ({scroll: document.documentElement.scrollWidth, client: document.documentElement.clientWidth})")
    print("mobile overflow:", ov)
    m.close()

    # recruit 페이지 (상담 카드 · 푸터) + coordinators 페이지 내비
    r = b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    rp = r.new_page()
    rp.goto(BASE + "/recruit/", wait_until="load", timeout=45000)
    rp.wait_for_timeout(500)
    rp.evaluate("document.querySelector('#apply').scrollIntoView({block:'start'})")
    rp.wait_for_timeout(300)
    rp.screenshot(path=f"{OUT}/recruit-desktop-apply-1280.png")
    rp.evaluate("document.querySelector('.site-footer').scrollIntoView({block:'end'})")
    rp.wait_for_timeout(300)
    rp.screenshot(path=f"{OUT}/recruit-desktop-footer-1280.png")
    rp.goto(BASE + "/coordinators.html", wait_until="load", timeout=45000)
    rp.wait_for_timeout(800)
    rp.screenshot(path=f"{OUT}/coordinators-desktop-header-1280.png", clip={"x": 0, "y": 0, "width": 1280, "height": 110})
    r.close()

    b.close()
print("done")
