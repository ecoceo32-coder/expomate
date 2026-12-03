import os
os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
import functools, json, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "shots")
os.makedirs(OUT, exist_ok=True)
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
server = ThreadingHTTPServer(("127.0.0.1", 8798), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:8798"

pages = [("/", "home"), ("/recruit/", "recruit"), ("/blog/", "blog"), ("/thanks.html", "thanks"), ("/recruit/thanks.html", "recruit_thanks")]

with sync_playwright() as p:
    b = p.chromium.launch()
    for width, height, tag in [(1440, 900, "desk"), (1024, 800, "lap"), (390, 844, "mob")]:
        ctx = b.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
        pg = ctx.new_page()
        errors = []
        pg.on("console", lambda m: errors.append(m.type + ": " + m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        for path, name in pages:
            pg.goto(BASE + path, wait_until="networkidle")
            info = pg.evaluate("""() => {
              const nav = document.querySelector('.main-nav');
              const sw = document.querySelector('.lang-switch');
              const hdr = document.querySelector('.header-inner');
              const r = el => el ? el.getBoundingClientRect() : null;
              const navLinks = nav ? [...nav.querySelectorAll('a')].filter(a=>a.offsetParent!==null).map(a=>({t:a.textContent.trim(),w:Math.round(a.getBoundingClientRect().width),top:Math.round(a.getBoundingClientRect().top)})) : [];
              const tops = [...new Set(navLinks.map(l=>l.top))];
              return {
                lang: document.documentElement.lang,
                headerScrollW: hdr ? hdr.scrollWidth : null,
                headerClientW: hdr ? hdr.clientWidth : null,
                navRows: tops.length,
                navRight: nav && nav.offsetParent!==null ? Math.round(nav.getBoundingClientRect().right) : null,
                swRight: sw ? Math.round(sw.getBoundingClientRect().right) : null,
                swVisible: sw ? sw.offsetParent !== null : false,
                bodyOverflow: document.documentElement.scrollWidth > document.documentElement.clientWidth,
                title: document.title
              };
            }""")
            print(tag, path, json.dumps(info, ensure_ascii=False))
            pg.screenshot(path=os.path.join(OUT, "verify_%s_%s.png" % (tag, name)))
        if errors:
            print("  CONSOLE ERRORS:", errors[:6])
        ctx.close()
    b.close()
