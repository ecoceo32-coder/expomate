import functools, os, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads/svc-banner-20261210"
os.makedirs(OUT, exist_ok=True)
srv = ThreadingHTTPServer(("127.0.0.1", 8797), functools.partial(SimpleHTTPRequestHandler, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
FREEZE = "html,body{scroll-behavior:auto!important} *{transition:none!important;animation:none!important} .reveal{opacity:1!important;transform:none!important} .mobile-bar{display:none!important}"

def prep(pg, url):
    pg.goto(url, wait_until="load", timeout=30000)
    pg.add_style_tag(content=FREEZE)
    pg.wait_for_timeout(400)

def top(pg, el):
    return pg.evaluate("(el)=>el.getBoundingClientRect().top + window.scrollY", el)

def go(pg, y):
    pg.evaluate("(y)=>window.scrollTo({top:y,behavior:'instant'})", max(0, y))
    pg.wait_for_timeout(350)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--force-device-scale-factor=2", "--hide-scrollbars", "--disable-dev-shm-usage"])

    # 홈 데스크톱
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2, locale="ko-KR")
    pg = ctx.new_page()
    prep(pg, "http://127.0.0.1:8797/")
    el = pg.query_selector("#services")
    go(pg, top(pg, el) - 300)
    pg.screenshot(path=f"{OUT}/home-desktop-viewport.png")
    el.screenshot(path=f"{OUT}/home-desktop-section.png")
    print("home desktop ok", flush=True)
    ctx.close()

    # 홈 모바일
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    prep(pg, "http://127.0.0.1:8797/")
    el = pg.query_selector("#services")
    go(pg, top(pg, el) - 16)
    pg.screenshot(path=f"{OUT}/home-mobile-390-viewport.png")
    el.screenshot(path=f"{OUT}/home-mobile-390-section.png")
    print("home mobile ok", pg.evaluate("({doc:document.documentElement.scrollWidth,win:window.innerWidth})"), flush=True)
    ctx.close()

    # 블로그 데스크톱
    ctx = b.new_context(viewport={"width": 1440, "height": 1000}, device_scale_factor=2, locale="ko-KR")
    pg = ctx.new_page()
    prep(pg, "http://127.0.0.1:8797/blog/ces-2027-korea-booth-map/")
    el = pg.query_selector(".svc-inline")
    go(pg, top(pg, el) - 330)
    pg.screenshot(path=f"{OUT}/blog-desktop-with-related.png")
    el.screenshot(path=f"{OUT}/blog-desktop-section.png")
    print("links", pg.evaluate("Array.from(document.querySelectorAll('.svc-inline a.svc-card')).map(a=>({href:a.getAttribute('href'),target:a.getAttribute('target'),rel:a.getAttribute('rel')}))"), flush=True)
    print("underline", pg.evaluate("getComputedStyle(document.querySelector('.svc-inline .svc-title')).textDecorationLine"), flush=True)
    ctx.close()

    # 블로그 모바일
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    prep(pg, "http://127.0.0.1:8797/blog/ces-2027-korea-booth-map/")
    el = pg.query_selector(".svc-inline")
    go(pg, top(pg, el) - 16)
    pg.screenshot(path=f"{OUT}/blog-mobile-390-viewport.png")
    el.screenshot(path=f"{OUT}/blog-mobile-390-section.png")
    print("blog mobile ok", pg.evaluate("({doc:document.documentElement.scrollWidth,win:window.innerWidth})"), flush=True)
    ctx.close()
    b.close()
print("done", flush=True)
