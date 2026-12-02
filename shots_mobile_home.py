import functools, os, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
srv = ThreadingHTTPServer(("127.0.0.1", 8784), functools.partial(SimpleHTTPRequestHandler, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()

FREEZE = "html,body{scroll-behavior:auto!important} *{transition:none!important;animation:none!important} .reveal{opacity:1!important;transform:none!important} .site-header{visibility:hidden!important} .mobile-bar{display:none!important}"

with sync_playwright() as p:
    b = p.chromium.launch(args=["--force-device-scale-factor=1", "--hide-scrollbars", "--disable-dev-shm-usage"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR",
                        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
    pg = ctx.new_page()
    pg.set_default_timeout(12000)
    pg.goto("http://127.0.0.1:8784/", wait_until="load", timeout=45000)
    pg.wait_for_selector("h1")
    pg.add_style_tag(content=FREEZE)
    pg.wait_for_timeout(400)
    pg.evaluate("""async () => {
        const s = window.innerHeight * 0.75;
        for (let y = 0; y < document.body.scrollHeight; y += s) { window.scrollTo({top:y,behavior:'instant'}); await new Promise(r=>setTimeout(r,70)); }
        window.scrollTo({top:0,behavior:'instant'});
    }""")
    pg.wait_for_timeout(600)
    pg.evaluate("""async () => { await Promise.all(Array.from(document.images).map(i => i.decode().catch(()=>{}))); }""")
    total = pg.evaluate("document.documentElement.scrollHeight")
    width = pg.evaluate("document.documentElement.clientWidth")
    print("height", total, flush=True)
    canvas = Image.new("RGB", (width, total), "white")
    y, last, i = 0, -1, 0
    while True:
        pg.evaluate("(y)=>window.scrollTo({top:y,behavior:'instant'})", y)
        pg.wait_for_timeout(170)
        sy = pg.evaluate("window.scrollY")
        tmp = f"/tmp/mm_{i}.png"
        pg.screenshot(path=tmp)
        canvas.paste(Image.open(tmp).convert("RGB"), (0, sy))
        print("seg", i, sy, flush=True)
        if sy + 844 >= total or sy == last:
            break
        last, y, i = sy, sy + 844, i + 1
    canvas.save("/workspace/downloads/expomate_mobile.png", optimize=True)
    print("saved", canvas.size, flush=True)
    b.close()
