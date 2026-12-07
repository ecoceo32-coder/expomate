"""shots_live_contact.py — 라이브(expomate.co.kr) 푸터·메뉴 스크린샷 (2026-12-08 지시 검증용)"""
import os

os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

OUT = "shots/contact-20261208-live"
os.makedirs(OUT, exist_ok=True)
FREEZE = """
  html, body { scroll-behavior: auto !important; }
  *, *::before, *::after { transition: none !important; animation: none !important; }
  .reveal { opacity: 1 !important; transform: none !important; }
"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--force-device-scale-factor=1", "--hide-scrollbars"])

    ctx = b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    pg = ctx.new_page()
    pg.goto("https://expomate.co.kr/", wait_until="load", timeout=60000)
    pg.add_style_tag(content=FREEZE)
    pg.wait_for_timeout(1200)
    pg.screenshot(path=f"{OUT}/live-home-header-1280.png", clip={"x": 0, "y": 0, "width": 1280, "height": 110})
    pg.evaluate("document.querySelector('.site-footer').scrollIntoView({block:'end'})")
    pg.wait_for_timeout(600)
    pg.screenshot(path=f"{OUT}/live-home-footer-1280.png")
    print("footer text:", pg.evaluate("() => document.querySelector('.footer-info').innerText.replace(/\\n/g,' | ')"))
    ctx.close()

    m = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                      is_mobile=True, has_touch=True, locale="ko-KR")
    mp = m.new_page()
    mp.goto("https://expomate.co.kr/", wait_until="load", timeout=60000)
    mp.add_style_tag(content=FREEZE)
    mp.wait_for_timeout(1000)
    mp.click("#nav-toggle")
    mp.wait_for_timeout(500)
    mp.screenshot(path=f"{OUT}/live-home-mobile-390-menu.png")
    mp.click("#nav-toggle")
    mp.wait_for_timeout(400)
    mp.evaluate("document.querySelector('.site-footer').scrollIntoView({block:'end'})")
    mp.wait_for_timeout(600)
    mp.screenshot(path=f"{OUT}/live-home-mobile-390-footer.png")
    print("mobile overflow:", mp.evaluate("() => ({s: document.documentElement.scrollWidth, c: document.documentElement.clientWidth})"))
    m.close()

    c = b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    cp = c.new_page()
    cp.goto("https://expomate.co.kr/coordinators.html", wait_until="load", timeout=60000)
    cp.wait_for_timeout(1200)
    cp.screenshot(path=f"{OUT}/live-coordinators-header-1280.png", clip={"x": 0, "y": 0, "width": 1280, "height": 110})
    cp.screenshot(path=f"{OUT}/live-coordinators-top-1280.png")
    c.close()

    b.close()
print("done")
