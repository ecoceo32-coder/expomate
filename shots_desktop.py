import functools
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
server = ThreadingHTTPServer(("127.0.0.1", 8782), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:8782"
OUT = "work/expomate/shots"
os.makedirs(OUT, exist_ok=True)
os.makedirs("/workspace/downloads", exist_ok=True)

FREEZE = """
  html, body { scroll-behavior: auto !important; }
  *, *::before, *::after { transition: none !important; animation: none !important; }
  .reveal { opacity: 1 !important; transform: none !important; }
"""


def load(page, path="/"):
    page.set_default_timeout(10000)
    page.goto(BASE + path, wait_until="load", timeout=45000)
    page.wait_for_selector("h1", timeout=15000)
    page.add_style_tag(content=FREEZE)
    page.wait_for_timeout(350)
    page.evaluate("""async () => {
        const step = window.innerHeight * 0.7;
        for (let y = 0; y < document.body.scrollHeight; y += step) {
            window.scrollTo({ top: y, behavior: 'instant' });
            await new Promise(r => setTimeout(r, 60));
        }
        window.scrollTo({ top: 0, behavior: 'instant' });
    }""")
    page.wait_for_timeout(400)
    page.evaluate("""async () => {
        await Promise.all(Array.from(document.images).map(img => img.decode().catch(() => {})));
    }""")


def goto(page, y):
    page.evaluate("(y) => window.scrollTo({ top: y, behavior: 'instant' })", y)
    try:
        page.wait_for_function("(y) => Math.abs(window.scrollY - y) < 2", arg=y, timeout=4000)
    except Exception:
        pass
    page.wait_for_timeout(150)


def stitch(page, path, vh):
    page.add_style_tag(content=".site-header{visibility:hidden!important}.mobile-bar{display:none!important}")
    page.evaluate("window.scrollTo({ top: 0, behavior: 'instant' })")
    page.wait_for_timeout(200)
    total = page.evaluate("document.documentElement.scrollHeight")
    width = page.evaluate("document.documentElement.clientWidth")
    canvas = Image.new("RGB", (width, total), "white")
    y = 0
    last = -1
    i = 0
    while True:
        goto(page, y)
        sy = page.evaluate("window.scrollY")
        tmp = f"/tmp/exm_{i}.png"
        page.screenshot(path=tmp)
        canvas.paste(Image.open(tmp).convert("RGB"), (0, sy))
        if sy + vh >= total or sy == last:
            break
        last = sy
        y = sy + vh
        i += 1
    canvas.save(path, optimize=True)
    print("saved", path, canvas.size, flush=True)


def section_shot(page, selector, path, offset=0):
    page.evaluate("""(sel) => {
        const el = document.querySelector(sel);
        window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY + %d, behavior: 'instant' });
    }""" % offset, selector)
    page.wait_for_timeout(350)
    page.screenshot(path=path)
    print("saved", path, flush=True)


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--force-device-scale-factor=1", "--hide-scrollbars", "--disable-dev-shm-usage"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    page = ctx.new_page()
    load(page, "/")
    page.evaluate("window.scrollTo({ top: 0, behavior: 'instant' })")
    page.wait_for_timeout(250)
    page.screenshot(path=f"{OUT}/home_hero.png")
    stitch(page, "/workspace/downloads/expomate_desktop.png", 900)
    for sel, name, off in [("#pricing","home_pricing",0),("#calculator","home_calc",-80),("#reports","home_reports",0),("#apply","home_apply",0),("#blog","home_blog",0)]:
        section_shot(page, sel, f"{OUT}/{name}.png", off)
    page.evaluate("window.scrollTo({ top: 0, behavior: 'instant' })")
    page.click(".hero-actions [data-modal-open]")
    page.wait_for_timeout(700)
    page.locator("#sample-modal .modal-dialog").screenshot(path=f"{OUT}/home_modal_basic.png")
    page.click('.sample-tab[data-tab="gold"]')
    page.wait_for_timeout(500)
    page.locator("#sample-modal .modal-dialog").screenshot(path=f"{OUT}/home_modal_gold.png")
    page.keyboard.press("Escape")
    ctx.close()

    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    page = ctx.new_page()
    load(page, "/blog/")
    page.screenshot(path=f"{OUT}/blog_index_top.png")
    stitch(page, f"{OUT}/blog_index_full.png", 900)
    ctx.close()

    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    page = ctx.new_page()
    load(page, "/blog/exhibition-proxy-guide/")
    page.screenshot(path=f"{OUT}/blog_article_top.png")
    section_shot(page, "#difference", f"{OUT}/blog_article_table.png", -100)
    stitch(page, f"{OUT}/blog_article_full.png", 900)
    ctx.close()
    browser.close()
print("desktop done", flush=True)
