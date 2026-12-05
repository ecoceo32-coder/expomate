import functools
import json
import os
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
server = ThreadingHTTPServer(("127.0.0.1", 8781), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()

BASE = "http://127.0.0.1:8781/"

def capture_full(pg, path, viewport_h=900, scale=1):
    """Scroll-and-stitch full page capture (avoids Chromium's tall-surface capture limits)."""
    pg.evaluate("""() => {
      const h = document.querySelector('.site-header'); if (h) h.style.visibility = 'hidden';
      const b = document.querySelector('.mobile-bar'); if (b) b.style.display = 'none';
    }""")
    pg.evaluate("window.scrollTo(0, 0)")
    pg.wait_for_timeout(300)
    total = pg.evaluate("document.documentElement.scrollHeight")
    width = pg.evaluate("document.documentElement.clientWidth")
    canvas = Image.new("RGB", (width * scale, total * scale), "white")
    target = 0
    last = -1
    i = 0
    while True:
        pg.evaluate(f"window.scrollTo(0, {target})")
        pg.wait_for_timeout(180)
        sy = pg.evaluate("window.scrollY")
        tmp = f"/tmp/expomate_seg_{i}.png"
        pg.screenshot(path=tmp)
        im = Image.open(tmp).convert("RGB")
        if scale != 1:
            im = im.resize((im.width * scale, im.height * scale), Image.LANCZOS)
        canvas.paste(im, (0, sy * scale))
        if sy + viewport_h >= total or sy == last:
            break
        last = sy
        target = sy + viewport_h
        i += 1
    canvas.save(path, optimize=True)
    pg.evaluate("(() => { const h = document.querySelector('.site-header'); if (h) h.style.visibility = ''; })()")
    pg.evaluate("window.scrollTo(0, 0)")

OUT_DIR = "work/expomate/shots"
DL_DIR = "/workspace/downloads"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(DL_DIR, exist_ok=True)

results = []
errors = []
failed_requests = []


def check(name, ok, detail=""):
    results.append({"check": name, "ok": bool(ok), "detail": str(detail)[:300]})
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail)[:160] if detail else ""))


with sync_playwright() as p:
    browser = p.chromium.launch(args=["--force-device-scale-factor=1", "--hide-scrollbars"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    page = ctx.new_page()
    page.on("console", lambda m: errors.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
    page.on("requestfailed", lambda r: failed_requests.append(f"{r.url} :: {r.failure}"))
    page.goto(BASE, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_selector("#result-amount", timeout=15000)
    page.wait_for_timeout(600)

    # lazy 이미지와 reveal을 모두 깨우기 위해 끝까지 스크롤
    page.evaluate("""async () => {
        const step = window.innerHeight * 0.8;
        for (let y = 0; y < document.body.scrollHeight; y += step) {
            window.scrollTo(0, y);
            await new Promise(r => setTimeout(r, 90));
        }
        window.scrollTo(0, document.body.scrollHeight);
    }""")
    page.wait_for_timeout(900)
    page.evaluate("window.scrollTo(0,0)")
    page.wait_for_timeout(400)

    # ---------- images ----------
    imgs = page.evaluate("""() => Array.from(document.images).map(i => ({src: i.getAttribute('src'), w: i.naturalWidth, h: i.naturalHeight, complete: i.complete}))""")
    bad = [i for i in imgs if not i["complete"] or i["w"] == 0]
    check("all images loaded", not bad, json.dumps(bad, ensure_ascii=False))
    check("image count", len(imgs) >= 6, len(imgs))

    # ---------- CES 2027 pre-reservation section ----------
    page.evaluate("document.querySelector('#ces').scrollIntoView()")
    page.wait_for_timeout(500)
    ces = page.evaluate("""() => ({
        h2: document.querySelector('#ces h2').innerText.replace(/\\s+/g,' ').trim(),
        amounts: Array.from(document.querySelectorAll('.ces-plan .price strong')).map(e => e.innerText.trim()),
        cats: Array.from(document.querySelectorAll('[data-ces-cat]')).map(e => e.textContent.trim()),
        plans: Array.from(document.querySelectorAll('[data-ces-plan]')).map(e => e.getAttribute('data-ces-plan')),
        note: document.querySelector('.ces-note').innerText.trim(),
        banned: /10곳|10개 업체|5곳당/.test(document.body.innerText)
    })""")
    check("CES section heading", "CES 2027" in ces["h2"] and "카테고리" in ces["h2"], ces["h2"])
    check("CES prices 150/200", ces["amounts"] == ["1,500,000", "2,000,000"], ces["amounts"])
    check("CES categories 6", len(ces["cats"]) == 6, ces["cats"])
    check("CES three plans", ces["plans"] == ["라이트", "스탠다드", "풀패키지"], ces["plans"])
    check("CES VAT note", "VAT 별도" in ces["note"], ces["note"])
    check("no old booth cap wording", not ces["banned"], ces["banned"])

    page.click('[data-ces-cat="스타트업·유레카파크"]')
    page.wait_for_timeout(200)
    st = page.evaluate("""() => ({cat: document.querySelector('#f-category').value, press: document.querySelector('[data-ces-cat=\"스타트업·유레카파크\"]').getAttribute('aria-pressed'), etc: !document.querySelector('#f-category-etc-wrap').hidden})""")
    check("CES category fills form", st["cat"] == "스타트업·유레카파크" and st["press"] == "true" and not st["etc"], st)

    page.click('[data-ces-cat="기타"]')
    page.wait_for_timeout(200)
    st = page.evaluate("""() => ({cat: document.querySelector('#f-category').value, etc: !document.querySelector('#f-category-etc-wrap').hidden})""")
    check("CES other field shows input", "직접 입력" in st["cat"] and st["etc"], st)
    page.fill("#f-category-etc", "기후테크")

    page.click('[data-ces-plan="스탠다드"]')
    page.wait_for_timeout(900)
    st = page.evaluate("""() => ({expo: document.querySelector('#f-expo').value, pkg: document.querySelector('#f-package').value, cat: document.querySelector('#f-category').value})""")
    check("CES plan fills form", st["expo"] == "CES 2027" and "스탠다드" in st["pkg"] and "200만원" in st["pkg"], st)
    check("CES category kept with plan", "직접 입력" in st["cat"], st)

    # ---------- calculator ----------
    def calc_state():
        return page.evaluate("""() => ({
            amount: document.querySelector('#result-amount').innerText.replace(/\\s+/g,' ').trim(),
            vat: document.querySelector('#result-vat-line').innerText.trim(),
            breakdown: document.querySelector('#result-breakdown').innerText.trim(),
            cta: document.querySelector('#calc-cta').innerText.trim()
        })""")

    s = calc_state()
    check("calc default basic", "300,000" in s["amount"] and "330,000" in s["vat"], s)
    check("calc breakdown default", "1일 기준" in s["breakdown"] and "10곳" not in s["breakdown"], s["breakdown"])

    page.select_option("#calc-expo", "소프트웨어브 2026")
    page.wait_for_timeout(200)
    s = calc_state()
    check("calc exhibition breakdown", "소프트웨어브 2026" in s["breakdown"] and "300,000" in s["amount"], s)

    page.click('.seg-btn[data-package="골드"]')
    page.wait_for_timeout(200)
    s = calc_state()
    check("calc gold = 500,000 / 550,000", "500,000" in s["amount"] and "550,000" in s["vat"], s)
    check("calc no extra charge", "초과" not in s["breakdown"] and "5곳" not in s["breakdown"], s["breakdown"])

    page.click('.seg-btn[data-package="프리미엄"]')
    page.wait_for_timeout(200)
    s = calc_state()
    check("calc premium = 1,000,000", "1,000,000" in s["amount"], s)

    page.select_option("#calc-expo", "CES 2027")
    page.wait_for_timeout(200)
    s = calc_state()
    check("calc overseas exhibition quote", "별도 견적" in s["amount"] and "해외 견적" in s["cta"], s)
    page.select_option("#calc-expo", "국내 전시회")
    page.wait_for_timeout(200)

    page.click('.seg-btn[data-package="해외"]')
    page.wait_for_timeout(200)
    s = calc_state()
    check("calc overseas quote", "별도 견적" in s["amount"] and "해외 견적" in s["cta"], s)

    # reset to basic
    page.click('.seg-btn[data-package="기본"]')
    page.select_option("#calc-expo", "국내 전시회")

    # ---------- filters ----------
    page.click('.chip[data-filter="it"]')
    page.wait_for_timeout(250)
    vis = page.evaluate("""() => Array.from(document.querySelectorAll('.expo-card')).filter(c => !c.classList.contains('is-hidden')).map(c => c.querySelector('h3').innerText)""")
    check("filter IT·AI shows 3", len(vis) == 3, vis)
    page.click('.chip[data-filter="global"]')
    page.wait_for_timeout(200)
    vis = page.evaluate("""() => Array.from(document.querySelectorAll('.expo-card')).filter(c => !c.classList.contains('is-hidden')).map(c => c.querySelector('h3').innerText)""")
    check("filter overseas shows CES only", vis == ["CES 2027"], vis)
    page.click('.chip[data-filter="all"]')

    # ---------- exhibition -> form ----------
    page.click('.expo-card:nth-child(2) .expo-cta')
    page.wait_for_timeout(900)
    vals = page.evaluate("""() => ({expo: document.querySelector('#f-expo').value, pkg: document.querySelector('#f-package').value, amount: document.querySelector('#result-amount').innerText})""")
    check("CES card sets exhibition", vals["expo"] == "CES 2027", vals)
    check("CES card sets light package", "라이트" in vals["pkg"] and "150" in vals["pkg"], vals)

    # ---------- modal ----------
    page.evaluate("window.scrollTo(0,0)")
    page.wait_for_timeout(400)
    page.click('.hero-actions [data-modal-open]')
    page.wait_for_timeout(350)
    st = page.evaluate("""() => ({hidden: document.querySelector('#sample-modal').hidden, body: getComputedStyle(document.body).overflow})""")
    check("sample modal opens", st["hidden"] is False and st["body"] == "hidden", st)
    page.click('.sample-tab[data-tab="gold"]')
    page.wait_for_timeout(250)
    st = page.evaluate("""() => ({gold: !document.querySelector('#panel-gold').hidden, basic: !document.querySelector('#panel-basic').hidden})""")
    check("modal gold tab", st["gold"] and not st["basic"], st_inner := st)
    page.keyboard.press("Escape")
    page.wait_for_timeout(250)
    st = page.evaluate("""() => ({hidden: document.querySelector('#sample-modal').hidden, body: getComputedStyle(document.body).overflow})""")
    check("modal closes with ESC", st["hidden"] is True and st["body"] != "hidden", st)

    # ---------- FAQ ----------
    page.evaluate("document.querySelectorAll('.faq-item')[1].open = true")
    page.wait_for_timeout(250)
    st = page.evaluate("""() => Array.from(document.querySelectorAll('.faq-item')).map(d => d.open)""")
    check("FAQ single open", st[1] is True and st[0] is False, st)

    # ---------- form validation ----------
    page.evaluate("document.querySelector('#apply').scrollIntoView()")
    page.wait_for_timeout(400)
    n_before = page.url
    page.click("#submit-btn")
    page.wait_for_timeout(600)
    st = page.evaluate("""() => ({url: location.href, valid: document.querySelector('#apply-form').checkValidity(), note: document.querySelector('#form-note').innerText})""")
    check("form blocks empty submit", st["url"].startswith(BASE) and st["valid"] is False, st)
    check("form shows error note", "확인" in st["note"], st["note"])

    # fill required fields (not submitting)
    page.fill("#f-company", "테스트 주식회사")
    page.fill("#f-name", "홍길동")
    page.fill("#f-phone", "010-1234-5678")
    page.fill("#f-email", "test@example.com")
    page.fill("#f-expo", "소프트웨이브 2026")
    page.check('input[name="개인정보 수집·이용 동의"]')
    st = page.evaluate("""() => ({valid: document.querySelector('#apply-form').checkValidity(), action: document.querySelector('#apply-form').action})""")
    check("filled form valid + action", st["valid"] and "formsubmit.co/ecoceo32@gmail.com" in st["action"], st)

    # ---------- blog (desktop) ----------
    ctx.close()
    bctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    bp = bctx.new_page()
    blog_errors = []
    bp.on("console", lambda m: blog_errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    bp.goto("http://127.0.0.1:8781/blog/", wait_until="load", timeout=45000)
    bp.wait_for_timeout(700)
    cards = bp.evaluate("document.querySelectorAll('.post-grid .post-card').length")
    check("blog lists 4 posts", cards == 4, cards)
    bp.click('.post-card h2 a[href="exhibition-proxy-guide/"]')
    bp.wait_for_load_state("load")
    bp.wait_for_timeout(500)
    st = bp.evaluate("""() => ({url: location.pathname, h1: document.querySelector('h1') ? document.querySelector('h1').innerText.replace(/\s+/g,' ') : '', cta: document.querySelector('.article-cta a') ? document.querySelector('.article-cta a').getAttribute('href') : ''})""")
    check("blog article opens", "exhibition-proxy-guide" in st["url"] and "전시회 대리참관" in st["h1"], st)
    check("article CTA points to apply", st["cta"].endswith("#apply"), st)
    check("blog console clean", not blog_errors, blog_errors[:3])

    # ---------- blog (mobile) ----------
    bm = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR")
    bmp = bm.new_page()
    bmp.goto("http://127.0.0.1:8781/blog/exhibition-proxy-guide/", wait_until="load", timeout=45000)
    bmp.wait_for_timeout(600)
    ow = bmp.evaluate("""() => ({scroll: document.documentElement.scrollWidth, client: document.documentElement.clientWidth})""")
    check("blog mobile no horizontal overflow", ow["scroll"] <= ow["client"] + 1, ow)
    bmp.click("#nav-toggle")
    bmp.wait_for_timeout(250)
    check("blog mobile nav opens", bmp.evaluate("document.querySelector('#main-nav').classList.contains('is-open')"))

    browser.close()

print("\n--- console errors ---")
print(json.dumps(errors, ensure_ascii=False, indent=1))
print("--- failed requests ---")
print(json.dumps(failed_requests, ensure_ascii=False, indent=1))
fails = [r for r in results if not r["ok"]]
print(f"\n{len(results) - len(fails)}/{len(results)} passed")
with open("work/expomate/verify_report.json", "w") as f:
    json.dump({"results": results, "console": errors, "failed_requests": failed_requests}, f, ensure_ascii=False, indent=1)
sys.exit(0 if not fails else 1)
