#!/usr/bin/env python3
"""shoot_top10.py — 10대 전시회 섹션 캡처(데스크톱·모바일)."""
import functools, os, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
srv = ThreadingHTTPServer(("127.0.0.1", 8783), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:8783/"
OUT = os.path.join(ROOT, "shots")

with sync_playwright() as p:
    b = p.chromium.launch(args=["--force-device-scale-factor=1", "--hide-scrollbars"])
    for name, url, sel, vw in (
        ("top10-full-exhibitions-1280", "exhibitions/", "#top10", 1280),
        ("top10-full-home-1280", "", "#top10", 1280),
        ("top10-full-exhibitions-390", "exhibitions/", "#top10", 390),
        ("top10-full-home-390", "", "#top10", 390),
    ):
        ctx = b.new_context(viewport={"width": vw, "height": 900}, locale="ko-KR",
                            device_scale_factor=1, is_mobile=(vw < 500), has_touch=(vw < 500))
        pg = ctx.new_page()
        pg.goto(BASE + url, wait_until="load", timeout=60000)
        pg.wait_for_timeout(1400)
        pg.evaluate("""() => { document.querySelectorAll('.reveal, [data-reveal]').forEach(e => e.classList.add('is-visible')); }""")
        el = pg.query_selector(sel)
        el.scroll_into_view_if_needed()
        pg.wait_for_timeout(400)
        el.screenshot(path=os.path.join(OUT, name + ".png"))
        print("saved", name, el.bounding_box())
        ctx.close()
    b.close()
