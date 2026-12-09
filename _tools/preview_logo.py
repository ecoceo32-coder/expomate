"""로컬 파일(file://) 미리보기 — 새 EXPOMATE 로고 헤더/푸터 캡처."""
import os, sys, json
os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

ROOT = "/workspace/work/expomate"
OUT = f"{ROOT}/shots/logo-preview"
os.makedirs(OUT, exist_ok=True)
which = sys.argv[1] if len(sys.argv) > 1 else "desk"

JOBS = {
    "desk": ("desk", 1440, 900, 2, False, ["/index.html", "/coordinators.html", "/terms.html", "/blog/index.html",
                                            "/exhibitions/index.html", "/recruit/index.html", "/virtual-ces/index.html",
                                            "/thanks.html", "/blog/ces-2027-proxy-visit-cost/index.html"]),
    "t1024": ("t1024", 1024, 800, 2, False, ["/index.html", "/coordinators.html"]),
    "mob": ("mob", 390, 844, 3, True, ["/index.html", "/coordinators.html", "/terms.html", "/blog/index.html",
                                        "/virtual-ces/index.html", "/exhibitions/index.html"]),
}

label, w, h, dsf, mobile, pages = JOBS[which]
with sync_playwright() as p:
    b = p.chromium.launch(args=["--disable-dev-shm-usage"])
    ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=dsf, is_mobile=mobile, has_touch=mobile)
    pg = ctx.new_page()
    for path in pages:
        slug = path.strip("/").replace("/", "_").replace(".html", "") or "home"
        pg.goto("file://" + ROOT + path, wait_until="load", timeout=30000)
        pg.wait_for_timeout(1500)
        head_h = 96 if label != "mob" else 80
        pg.screenshot(path=f"{OUT}/{label}-{slug}-header.png", clip={"x": 0, "y": 0, "width": w, "height": head_h})
        info = pg.evaluate("""() => {
          const q=s=>document.querySelector(s); const r=e=>e?{x:Math.round(e.getBoundingClientRect().x),y:Math.round(e.getBoundingClientRect().y),w:Math.round(e.getBoundingClientRect().width),h:Math.round(e.getBoundingClientRect().height)}:null;
          const l=q('.brand-logo')||q('.vc-logo');
          return {logo:r(l), tag:r(q('.brand-tag')), brand:r(q('.brand')), nat:l?[l.naturalWidth,l.naturalHeight]:null,
                  overflowX: document.documentElement.scrollWidth > document.documentElement.clientWidth};
        }""")
        print(label, path, json.dumps(info, ensure_ascii=False), flush=True)
        # footer
        if pg.evaluate("() => !!document.querySelector('.site-footer')"):
            pg.evaluate("() => { const f=document.querySelector('.site-footer'); window.scrollTo({top:f.getBoundingClientRect().top+window.scrollY-30, behavior:'instant'}); }")
            pg.wait_for_timeout(350)
            pg.screenshot(path=f"{OUT}/{label}-{slug}-footer.png", clip={"x": 0, "y": 0, "width": w, "height": min(340, h)})
    ctx.close(); b.close()
print("done", which)
