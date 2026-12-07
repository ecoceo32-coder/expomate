"""모바일 390x844에서 5개 언어 첫 화면 확인 + 넘침 검사."""
import functools
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = 8797
srv = ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(SimpleHTTPRequestHandler, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()

MEASURE = """() => {
  const r = (sel) => { const el = document.querySelector(sel); if (!el) return null;
    const b = el.getBoundingClientRect();
    return {top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height)};
  };
  return {
    h1: r('.hero h1'), image: r('.hero-frame'), actions: r('.hero-actions'),
    sub: r('.hero-sub'), subText: (document.querySelector('.hero-sub')||{}).innerText,
    h1Text: (document.querySelector('.hero h1')||{}).innerText,
    overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    docH: document.documentElement.scrollHeight
  };
}"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--hide-scrollbars", "--disable-dev-shm-usage"])
    for lang in ("ko", "en", "zh", "ja", "vi"):
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                            has_touch=True, locale="ko-KR")
        pg = ctx.new_page()
        pg.goto(f"http://127.0.0.1:{PORT}/?lang={lang}", wait_until="load", timeout=45000)
        pg.wait_for_selector(".hero h1")
        pg.add_style_tag(content="*{transition:none!important;animation:none!important}")
        pg.wait_for_timeout(1200)
        d = pg.evaluate(MEASURE)
        out = os.path.join(ROOT, "shots", f"hero-mobile-390-{lang}.png")
        pg.screenshot(path=out)
        limit = 772  # 844 - sticky bar
        img_ok = d["image"] and d["image"]["bottom"] <= limit and d["image"]["top"] >= 0
        act_ok = d["actions"] and d["actions"]["bottom"] <= limit
        print(f"[{lang}] image={d['image']} actions={d['actions']} imageInFold={img_ok} ctaInFold={act_ok} "
              f"overflowX={d['overflowX']}")
        print(f"     h1={d['h1Text']!r}")
        print(f"     sub={d['subText']!r} ({d['sub']['h']}px)")
        ctx.close()
    b.close()
srv.shutdown()
