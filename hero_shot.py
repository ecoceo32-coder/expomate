"""히어로 첫 화면(above the fold) 검증용 스크린샷 + 위치 측정.

사용: python3 hero_shot.py [출력접두어]
- 모바일 390x844 / 데스크톱 1280x900 에서 스크롤 없이 첫 화면만 캡처
- h1 / 히어로 이미지(.hero-frame) / CTA(.hero-actions)의 뷰포트 내 위치를 출력
"""
import functools
import os
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = 8796
PREFIX = sys.argv[1] if len(sys.argv) > 1 else "hero"

srv = ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(SimpleHTTPRequestHandler, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()

FREEZE = "html,body{scroll-behavior:auto!important} *{transition:none!important;animation:none!important}"

MEASURE = """() => {
  const r = (sel) => { const el = document.querySelector(sel); if (!el) return null;
    const b = el.getBoundingClientRect();
    return {top: Math.round(b.top), bottom: Math.round(b.bottom), height: Math.round(b.height), width: Math.round(b.width)};
  };
  const bar = document.querySelector('.mobile-bar');
  const barVisible = bar && getComputedStyle(bar).display !== 'none';
  return {
    viewport: {w: window.innerWidth, h: window.innerHeight},
    header: r('.site-header'),
    eyebrow: r('.hero .eyebrow'),
    h1: r('.hero h1'),
    image: r('.hero-frame'),
    sub: r('.hero-sub'),
    actions: r('.hero-actions'),
    def: r('.hero-def'),
    facts: r('.hero-facts'),
    mobileBar: barVisible ? r('.mobile-bar') : null,
    subText: (document.querySelector('.hero-sub') || {}).innerText,
    docWidth: document.documentElement.clientWidth,
    overflowX: document.documentElement.scrollWidth > document.documentElement.clientWidth
  };
}"""


def shoot(browser, name, viewport, mobile):
    ctx = browser.new_context(
        viewport=viewport,
        device_scale_factor=2,
        is_mobile=mobile,
        has_touch=mobile,
        locale="ko-KR",
        user_agent=(
            "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
            "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
            if mobile
            else "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                 "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
        ),
    )
    pg = ctx.new_page()
    pg.set_default_timeout(15000)
    pg.goto(f"http://127.0.0.1:{PORT}/", wait_until="load", timeout=45000)
    pg.wait_for_selector(".hero h1")
    pg.add_style_tag(content=FREEZE)
    pg.wait_for_timeout(500)
    pg.evaluate("async () => { const t0 = Date.now(); while (Date.now() - t0 < 10000) { "
                "try { await document.fonts.ready; } catch (e) {} "
                "if (document.fonts.status === 'loaded') break; await new Promise(r => setTimeout(r, 250)); } }")
    pg.wait_for_timeout(900)
    pg.evaluate("window.scrollTo({top:0,behavior:'instant'})")
    pg.wait_for_timeout(300)
    out = os.path.join(ROOT, "shots", f"{PREFIX}-{name}-fold.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    pg.screenshot(path=out)
    data = pg.evaluate(MEASURE)
    # 첫 화면 전체(스크롤 전) 안에 이미지가 들어오는지 판정
    img = data["image"]
    vis_limit = data["viewport"]["h"] - (data["mobileBar"]["height"] if data["mobileBar"] else 0)
    print(f"[{name}] {data['viewport']['w']}x{data['viewport']['h']} -> {out}")
    print(f"  header={data['header']}")
    for k in ("eyebrow", "h1", "image", "sub", "actions", "def", "facts"):
        print(f"  {k:8s} {data[k]}")
    print(f"  subText={data['subText']!r}")
    print(f"  mobileBar={data['mobileBar']} visibleLimit={vis_limit} overflowX={data['overflowX']}")
    if img:
        ok = img["top"] >= 0 and img["bottom"] <= vis_limit
        print(f"  IMAGE_IN_FIRST_SCREEN={ok}")
    ctx.close()


with sync_playwright() as p:
    b = p.chromium.launch(args=["--hide-scrollbars", "--disable-dev-shm-usage"])
    shoot(b, "mobile-390x844", {"width": 390, "height": 844}, True)
    shoot(b, "desktop-1280x900", {"width": 1280, "height": 900}, False)
    b.close()
srv.shutdown()
