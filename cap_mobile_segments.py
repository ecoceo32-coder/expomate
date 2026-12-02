import functools, json, os, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
srv = ThreadingHTTPServer(("127.0.0.1", 8784), functools.partial(SimpleHTTPRequestHandler, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
OUT = os.path.join(ROOT, "shots")
FREEZE = "html,body{scroll-behavior:auto!important} *{transition:none!important;animation:none!important} .reveal{opacity:1!important;transform:none!important} .site-header{visibility:hidden!important} .mobile-bar{display:none!important}"

with sync_playwright() as p:
    b = p.chromium.launch(args=["--force-device-scale-factor=1", "--hide-scrollbars", "--disable-dev-shm-usage"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    pg.goto("http://127.0.0.1:8784/", wait_until="load", timeout=45000)
    pg.wait_for_selector("h1")
    pg.add_style_tag(content=FREEZE)
    pg.wait_for_timeout(400)
    pg.evaluate("""async () => {
        const s = 600;
        for (let y = 0; y < document.body.scrollHeight; y += s) { window.scrollTo({top:y,behavior:'instant'}); await new Promise(r=>setTimeout(r,60)); }
        window.scrollTo({top:0,behavior:'instant'});
    }""")
    pg.wait_for_timeout(500)
    total = pg.evaluate("document.documentElement.scrollHeight")
    width = pg.evaluate("document.documentElement.clientWidth")
    segs = []
    y, last = 0, -1
    for i in range(40):
        pg.evaluate("(y)=>window.scrollTo({top:y,behavior:'instant'})", y)
        pg.wait_for_timeout(150)
        sy = pg.evaluate("window.scrollY")
        path = os.path.join(OUT, f"mseg_{i:02d}.png")
        pg.screenshot(path=path)
        segs.append({"file": path, "y": sy})
        print("seg", i, sy, flush=True)
        if sy + 844 >= total or sy == last:
            break
        last, y = sy, sy + 844
    json.dump({"width": width, "height": total, "segments": segs}, open(os.path.join(OUT, "mseg.json"), "w"))
    print("meta saved", width, total, len(segs), flush=True)
    b.close()
