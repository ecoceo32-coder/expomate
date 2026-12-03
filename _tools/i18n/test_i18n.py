import os
os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
import functools, json, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "shots")
os.makedirs(OUT, exist_ok=True)
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
server = ThreadingHTTPServer(("127.0.0.1", 8797), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:8797"

FREEZE = """
  html, body { scroll-behavior: auto !important; }
  *, *::before, *::after { transition: none !important; animation: none !important; }
  .reveal { opacity: 1 !important; transform: none !important; }
"""

def capture_full(pg, path, viewport_h=900):
    pg.evaluate("""() => { const h=document.querySelector('.site-header'); if(h) h.style.visibility='hidden'; const b=document.querySelector('.mobile-bar'); if(b) b.style.display='none'; }""")
    pg.evaluate("window.scrollTo(0,0)"); pg.wait_for_timeout(300)
    total = pg.evaluate("document.documentElement.scrollHeight")
    width = pg.evaluate("document.documentElement.clientWidth")
    canvas = Image.new("RGB", (width, total), "white")
    target = 0; last = -1
    while True:
        pg.evaluate("window.scrollTo(0, %d)" % target); pg.wait_for_timeout(170)
        sy = pg.evaluate("window.scrollY")
        tmp = "/tmp/expomate_i18n_seg.png"
        pg.screenshot(path=tmp)
        canvas.paste(Image.open(tmp).convert("RGB"), (0, sy))
        if sy + viewport_h >= total or sy == last: break
        last = sy; target = sy + viewport_h
    canvas.save(path, optimize=True)
    pg.evaluate("""() => { const h=document.querySelector('.site-header'); if(h) h.style.visibility=''; const b=document.querySelector('.mobile-bar'); if(b) b.style.display=''; window.scrollTo(0,0); }""")
    pg.wait_for_timeout(250)

def header_info(pg):
    return pg.evaluate("""() => {
      const nav = document.querySelector('.main-nav');
      const hdr = document.querySelector('.header-inner');
      const navVisible = nav && getComputedStyle(nav).display !== 'none' && nav.getBoundingClientRect().height > 0;
      const vis = navVisible ? [...nav.querySelectorAll('a')].filter(a=>a.getBoundingClientRect().width>0 && getComputedStyle(a).display!=='none') : [];
      const links = vis.map(a=>a.textContent.trim());
      const tops = [...new Set(vis.map(a=>Math.round(a.getBoundingClientRect().top)))];
      return {lang: document.documentElement.lang,
              overflow: hdr.scrollWidth - hdr.clientWidth,
              rows: tops.length, links: links,
              store: localStorage.getItem('expomate_lang'),
              bodyOverflow: document.documentElement.scrollWidth > document.documentElement.clientWidth};
    }""")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)

    pg.goto(BASE + "/", wait_until="networkidle")
    pg.add_style_tag(content=FREEZE)
    print("ko:", json.dumps(header_info(pg), ensure_ascii=False))
    pg.select_option("#lang-select", "en")
    pg.wait_for_timeout(300)
    print("en:", json.dumps(header_info(pg), ensure_ascii=False))
    print("h1:", pg.inner_text("h1").replace("\n", " / "))
    print("hero fact:", pg.inner_text(".hero-facts"))
    print("pricing:", pg.inner_text(".price-grid article:first-child h3"))
    print("calc:", pg.inner_text("#result-amount"), "|", pg.inner_text("#result-breakdown"))
    pg.screenshot(path=os.path.join(OUT, "i18n_en_home_top.png"))
    capture_full(pg, os.path.join(OUT, "i18n_en_home_full.png"))

    # navigate to recruit: language should persist
    pg.click('.main-nav a[href="recruit/"]')
    pg.wait_for_load_state("networkidle")
    pg.add_style_tag(content=FREEZE)
    pg.wait_for_timeout(300)
    print("recruit after nav:", json.dumps(header_info(pg), ensure_ascii=False))
    print("recruit h1:", pg.inner_text("h1").replace("\n", " / "))
    print("recruit track:", pg.inner_text(".track-card h3"))
    print("recruit label:", pg.inner_text('label[for="r-area"]'))
    pg.screenshot(path=os.path.join(OUT, "i18n_en_recruit_top.png"))
    capture_full(pg, os.path.join(OUT, "i18n_en_recruit_full.png"))

    # switch to zh and check
    pg.select_option("#lang-select", "zh")
    pg.wait_for_timeout(200)
    print("zh recruit h1:", pg.inner_text("h1").replace("\n", " / "))
    pg.screenshot(path=os.path.join(OUT, "i18n_zh_recruit_top.png"))

    # ja on home via ?lang=ja (new page keeps storage? query overrides)
    pg.goto(BASE + "/?lang=ja", wait_until="networkidle")
    pg.add_style_tag(content=FREEZE)
    print("ja:", json.dumps(header_info(pg), ensure_ascii=False))
    print("ja h1:", pg.inner_text("h1").replace("\n", " / "))
    pg.screenshot(path=os.path.join(OUT, "i18n_ja_home_top.png"))

    # vi viewport mobile
    ctx2 = b.new_context(viewport={"width": 390, "height": 844})
    pg2 = ctx2.new_page()
    pg2.on("pageerror", lambda e: errs.append("mob: " + str(e)))
    pg2.goto(BASE + "/recruit/?lang=vi", wait_until="networkidle")
    pg2.add_style_tag(content=FREEZE)
    print("vi mob:", json.dumps(header_info(pg2), ensure_ascii=False))
    print("vi h1:", pg2.inner_text("h1").replace("\n", " / "))
    pg2.screenshot(path=os.path.join(OUT, "i18n_vi_mob_recruit_top.png"))
    capture_full(pg2, os.path.join(OUT, "i18n_vi_mob_recruit_full.png"), viewport_h=844)
    # open mobile menu to check nav rows
    pg2.click("#nav-toggle")
    pg2.wait_for_timeout(200)
    print("vi mob nav:", json.dumps(header_info(pg2), ensure_ascii=False))
    pg2.screenshot(path=os.path.join(OUT, "i18n_vi_mob_nav.png"))

    # back to ko check restore
    pg2.select_option("#lang-select", "ko")
    pg2.wait_for_timeout(200)
    print("back to ko h1:", pg2.inner_text("h1").replace("\n", " / "))
    print("errors:", errs[:8])
    b.close()
