#!/usr/bin/env python3
"""coordinators.html 데스크톱·모바일(390px) 스크린샷 캡처 (로컬 서버)."""
import functools
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
server = ThreadingHTTPServer(("127.0.0.1", 8791), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:8791/coordinators.html"
OUT = os.path.join(ROOT, "shots")

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--force-device-scale-factor=1", "--hide-scrollbars"])

    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    page = ctx.new_page()
    page.goto(BASE, wait_until="networkidle", timeout=45000)
    page.wait_for_timeout(900)
    page.screenshot(path=os.path.join(OUT, "coordinators-desktop-1280.png"))
    page.screenshot(path=os.path.join(OUT, "coordinators-desktop-full.png"), full_page=True)
    ctx.close()

    m = browser.new_context(
        viewport={"width": 390, "height": 844}, device_scale_factor=2,
        is_mobile=True, has_touch=True, locale="ko-KR",
    )
    mp = m.new_page()
    mp.goto(BASE, wait_until="networkidle", timeout=45000)
    mp.wait_for_timeout(900)
    mp.screenshot(path=os.path.join(OUT, "coordinators-mobile-390.png"))
    mp.screenshot(path=os.path.join(OUT, "coordinators-mobile-390-full.png"), full_page=True)
    ov = mp.evaluate("({scroll: document.documentElement.scrollWidth, client: document.documentElement.clientWidth})")
    print("mobile overflow:", ov)
    m.close()
    browser.close()
