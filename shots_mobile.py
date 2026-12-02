import functools, os, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
h = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
srv = ThreadingHTTPServer(("127.0.0.1", 8783), h)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:8783"
OUT = "work/expomate/shots"
FREEZE = "html,body{scroll-behavior:auto!important} *{transition:none!important;animation:none!important} .reveal{opacity:1!important;transform:none!important}"


def prep(pg, path):
    pg.set_default_timeout(10000)
    pg.goto(BASE + path, wait_until="load", timeout=45000)
    pg.wait_for_selector("h1")
    pg.add_style_tag(content=FREEZE)
    pg.wait_for_timeout(300)
    pg.evaluate("""async () => {
        const step = window.innerHeight * 0.7;
        for (let y = 0; y < document.body.scrollHeight; y += step) { window.scrollTo({top:y,behavior:'instant'}); await new Promise(r=>setTimeout(r,55)); }
        window.scrollTo({top:0,behavior:'instant'});
    }""")
    pg.wait_for_timeout(350)
    pg.evaluate("""async () => { await Promise.all(Array.from(document.images).map(i => i.decode().catch(()=>{}))); }""")


def stitch(pg, path, vh):
    pg.add_style_tag(content=".site-header{visibility:hidden!important}.mobile-bar{display:none!important}")
    total = pg.evaluate("document.documentElement.scrollHeight")
    width = pg.evaluate("document.documentElement.clientWidth")
    canvas = Image.new("RGB", (width, total), "white")
    y, last, i = 0, -1, 0
    while True:
        pg.evaluate("(y)=>window.scrollTo({top:y,behavior:'instant'})", y)
        pg.wait_for_timeout(160)
        sy = pg.evaluate("window.scrollY")
        tmp = f"/tmp/em_{i}.png"
        pg.screenshot(path=tmp)
        canvas.paste(Image.open(tmp).convert("RGB"), (0, sy))
        print("seg", i, sy, total, flush=True)
        if sy + vh >= total or sy == last:
            break
        last, y, i = sy, sy + vh, i + 1
    canvas.save(path, optimize=True)
    print("saved", path, canvas.size, flush=True)


with sync_playwright() as p:
    b = p.chromium.launch(args=["--force-device-scale-factor=1", "--hide-scrollbars"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True,
                        has_touch=True, locale="ko-KR",
                        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
    pg = ctx.new_page()
    prep(pg, "/")
    pg.screenshot(path=f"{OUT}/mobile_hero.png")
    stitch(pg, "/workspace/downloads/expomate_mobile.png", 844)
    ctx.close()

    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    prep(pg, "/blog/")
    pg.screenshot(path=f"{OUT}/mobile_blog.png")
    ctx.close()

    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    prep(pg, "/blog/exhibition-proxy-guide/")
    pg.screenshot(path=f"{OUT}/mobile_article.png")
    ctx.close()
    b.close()
print("done", flush=True)
