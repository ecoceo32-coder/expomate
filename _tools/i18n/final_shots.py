import os
os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
import functools, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "shots")
os.makedirs(OUT, exist_ok=True)
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
server = ThreadingHTTPServer(("127.0.0.1", 8789), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:8789"
FREEZE = """html,body{scroll-behavior:auto!important}*,*::before,*::after{transition:none!important;animation:none!important}.reveal{opacity:1!important;transform:none!important}
.site-header{position:absolute!important}"""


def walk(pg, path, name, targets):
    pg.goto(BASE + path, wait_until="networkidle")
    pg.add_style_tag(content=FREEZE)
    pg.wait_for_timeout(400)
    for label, selector in targets:
        if selector is None:
            pg.evaluate("window.scrollTo(0,0)")
        else:
            pg.evaluate("(s) => { const el=document.querySelector(s); if(el) el.scrollIntoView({block:'start'}); }", selector)
        pg.wait_for_timeout(450)
        pg.screenshot(path=os.path.join(OUT, "%s_%s.png" % (name, label)))
        print("saved", name, label)


with sync_playwright() as p:
    b = p.chromium.launch(args=["--force-device-scale-factor=1", "--hide-scrollbars"])
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR")
    pg = ctx.new_page()
    walk(pg, "/recruit/", "recruit_desktop", [
        ("top", None), ("tracks", "#tracks"), ("pay", ".section-pay"),
        ("process", "#faq"), ("apply", "#apply"), ("footer", "footer")])
    walk(pg, "/", "home_desktop", [
        ("top", None), ("pricing", "#pricing"), ("apply", "#apply")])
    for lang in ["en", "zh", "ja", "vi"]:
        pg.goto(BASE + "/recruit/?lang=" + lang, wait_until="networkidle")
        pg.add_style_tag(content=FREEZE)
        pg.wait_for_timeout(350)
        pg.screenshot(path=os.path.join(OUT, "recruit_lang_%s_desktop.png" % lang))
        print("saved lang", lang)
    pg.goto(BASE + "/?lang=en", wait_until="networkidle")
    pg.add_style_tag(content=FREEZE)
    pg.wait_for_timeout(350)
    pg.screenshot(path=os.path.join(OUT, "home_lang_en_desktop.png"))
    ctx.close()

    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    pg = ctx.new_page()
    walk(pg, "/recruit/", "recruit_mobile", [
        ("top", None), ("tracks", "#tracks"), ("pay", ".section-pay"), ("apply", "#apply")])
    walk(pg, "/", "home_mobile", [("top", None), ("pricing", "#pricing")])
    pg.goto(BASE + "/recruit/?lang=en", wait_until="networkidle")
    pg.add_style_tag(content=FREEZE)
    pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT, "recruit_mobile_en_top.png"))
    pg.click("#nav-toggle")
    pg.wait_for_timeout(300)
    pg.screenshot(path=os.path.join(OUT, "recruit_mobile_en_nav.png"))
    ctx.close()
    b.close()
