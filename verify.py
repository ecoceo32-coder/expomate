import functools
import json
import os
import re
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
    check("CES prices 10만/150/200", ces["amounts"] == ["100,000", "1,500,000", "2,000,000"], ces["amounts"])
    check("CES categories 8", len(ces["cats"]) == 8, ces["cats"])
    check("CES new categories", "에너지·기후테크·배터리" in ces["cats"] and "반도체·컴퓨팅·보안" in ces["cats"], ces["cats"])
    check("CES plans 3 + report link", ces["plans"] == ["라이트", "스탠다드", "풀패키지"] and
          bool(page.query_selector('.ces-plan a[href*="smartstore"]')), ces["plans"])
    rep = page.evaluate("""() => ({
        first: document.querySelector('.ces-plan').getAttribute('class'),
        title: document.querySelector('.ces-plan h3').innerText.trim(),
        text: document.querySelector('.ces-plan').innerText.replace(/\\s+/g,' '),
        cols: getComputedStyle(document.querySelector('.ces-plans')).gridTemplateColumns,
        count: document.querySelectorAll('.ces-plans .ces-plan').length
    })""")
    check("report card first", "ces-plan-entry" in rep["first"] and rep["count"] == 3, rep["count"])
    check("report card 10만·PDF·48시간", "100,000" in rep["text"] and "PDF" in rep["text"] and "48시간" in rep["text"], rep["text"][:120])
    check("ces-plans 3 columns desktop", len(rep["cols"].split()) == 3, rep["cols"])
    sel = page.evaluate("""() => ({cat: Array.from(document.querySelectorAll('#f-category option')).map(o => o.value), pkg: Array.from(document.querySelectorAll('#f-package option')).map(o => o.value)})""")
    check("form category options 8", len(sel["cat"]) == 9 and "에너지·기후테크·배터리" in sel["cat"] and "반도체·컴퓨팅·보안" in sel["cat"], sel["cat"])
    check("form package has report", any("현장 리포트" in p and "10만원" in p for p in sel["pkg"]), sel["pkg"])
    ld = page.evaluate("""() => {
        const out = {offers: [], faq: ''};
        document.querySelectorAll('script[type="application/ld+json"]').forEach(s => {
            const g = JSON.parse(s.textContent)['@graph'] || [];
            g.forEach(n => {
                if (n['@type'] === 'Service' && n.offers) out.offers = n.offers.map(o => o.name + '|' + o.price);
                if (n['@type'] === 'FAQPage') (n.mainEntity || []).forEach(q => { if (q.name.indexOf('카테고리별') > -1) out.faq = q.acceptedAnswer.text; });
            });
        });
        return out;
    }""")
    check("json-ld report offer", any("CES 2027 카테고리 현장 리포트|100000" == o for o in ld["offers"]), ld["offers"])
    check("json-ld faq 7+1 cats", "에너지·기후테크·배터리" in ld["faq"] and "반도체·컴퓨팅·보안" in ld["faq"] and "현장 리포트 10만원" in ld["faq"], ld["faq"][:120])
    check("CES VAT note", "VAT 별도" in ces["note"], ces["note"])
    check("no old booth cap wording", not ces["banned"], ces["banned"])

    page.click('[data-ces-cat="스타트업·유레카파크"]')
    page.wait_for_timeout(200)
    st = page.evaluate("""() => ({cat: document.querySelector('#f-category').value, press: document.querySelector('[data-ces-cat=\"스타트업·유레카파크\"]').getAttribute('aria-pressed'), etc: !document.querySelector('#f-category-etc-wrap').hidden})""")
    check("CES category fills form", st["cat"] == "스타트업·유레카파크" and st["press"] == "true" and not st["etc"], st)

    page.click('[data-ces-cat="에너지·기후테크·배터리"]')
    page.wait_for_timeout(200)
    st = page.evaluate("""() => ({cat: document.querySelector('#f-category').value, press: document.querySelector('[data-ces-cat=\"에너지·기후테크·배터리\"]').getAttribute('aria-pressed'), prev: document.querySelector('[data-ces-cat=\"스타트업·유레카파크\"]').getAttribute('aria-pressed'), etc: !document.querySelector('#f-category-etc-wrap').hidden})""")
    check("new category fills form", st["cat"] == "에너지·기후테크·배터리" and st["press"] == "true" and st["prev"] == "false" and not st["etc"], st)

    page.click('[data-ces-cat="반도체·컴퓨팅·보안"]')
    page.wait_for_timeout(200)
    st = page.evaluate("""() => ({cat: document.querySelector('#f-category').value, press: document.querySelector('[data-ces-cat=\"반도체·컴퓨팅·보안\"]').getAttribute('aria-pressed')})""")
    check("2nd new category fills form", st["cat"] == "반도체·컴퓨팅·보안" and st["press"] == "true", st)

    page.click('[data-ces-cat="기타"]')
    page.wait_for_timeout(200)
    st = page.evaluate("""() => ({cat: document.querySelector('#f-category').value, etc: !document.querySelector('#f-category-etc-wrap').hidden})""")
    check("CES other field shows input", "직접 입력" in st["cat"] and st["etc"], st)
    page.fill("#f-category-etc", "기후테크")

    # 현장 리포트는 사전예약 버튼 대신 스마트스토어 결제 링크다(2026-12-13 변경)
    rep_link = page.evaluate("""() => {
        const a = document.querySelector('.ces-plan a[href*="smartstore"]');
        return {href: a ? a.getAttribute('href') : '', text: a ? a.innerText.replace(/\\s+/g,' ').trim() : ''};
    }""")
    check("report card links smartstore", "13934725774" in rep_link["href"] and "결제" in rep_link["text"], rep_link)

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
    check("filled form valid + action", st["valid"] and "formspree.io/f/xoewvlbw" in st["action"], st)

    # ---------- blog (desktop) ----------
    ctx.close()
    bctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    bp = bctx.new_page()
    blog_errors = []
    bp.on("console", lambda m: blog_errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    bp.goto("http://127.0.0.1:8781/blog/", wait_until="load", timeout=45000)
    bp.wait_for_timeout(700)
    cards = bp.evaluate("document.querySelectorAll('.post-grid .post-card').length")
    check("blog lists 9 posts", cards == 9, cards)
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

    # ---------- coordinators.html (인력 게시판) ----------
    cctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    cp = cctx.new_page()
    cerr = []
    cp.on("console", lambda m: cerr.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    resp = cp.goto("http://127.0.0.1:8781/coordinators.html", wait_until="load", timeout=45000)
    cp.wait_for_timeout(1200)
    check("coordinators page 200", resp is not None and resp.status == 200, resp.status if resp else "no response")

    head = cp.evaluate("""() => ({
        h1: document.querySelector('h1') ? document.querySelector('h1').innerText.replace(/\\s+/g,' ').trim() : '',
        lead: document.querySelector('.coord-lead') ? document.querySelector('.coord-lead').innerText.replace(/\\s+/g,' ').trim() : '',
        h2s: Array.from(document.querySelectorAll('.coord-section h2')).map(e => e.innerText.replace(/\\s+/g,' ').trim()),
        cols: Array.from(document.querySelectorAll('.coord-table[data-group=\"domestic\"] thead th')).map(e => e.innerText.trim()),
        colsUs: Array.from(document.querySelectorAll('.coord-table[data-group=\"us\"] thead th')).map(e => e.innerText.trim()),
        src: document.documentElement.getAttribute('data-coordinators-source'),
        rows: Array.from(document.querySelectorAll('.coord-table tbody tr')).map(r => Array.from(r.cells).map(c => c.innerText.trim())),
        counts: {
            domestic: document.querySelectorAll('.coord-table[data-group=\"domestic\"] tbody tr').length,
            us: document.querySelectorAll('.coord-table[data-group=\"us\"] tbody tr').length
        },
        robots: (document.querySelector('meta[name=robots]') || {}).content || '',
        canonical: (document.querySelector('link[rel=canonical]') || {}).href || '',
        navCount: Array.from(document.querySelectorAll('.main-nav a')).filter(a => (a.getAttribute('href') || '').endsWith('coordinators.html')).length,
        footCount: Array.from(document.querySelectorAll('.footer-links a')).filter(a => (a.getAttribute('href') || '').endsWith('coordinators.html')).length,
        menuText: Array.from(document.querySelectorAll('.main-nav a')).map(a => a.textContent.trim()),
        navLinks: Array.from(document.querySelectorAll('.main-nav a, .footer-links a')).map(a => a.getAttribute('href') || ''),
        bodyText: document.querySelector('main').innerText
    })""")
    check("coordinators h1", "코디·통역 인력" in head["h1"], head["h1"])
    check("coordinators intro 2~3 sentences", head["lead"].count(".") >= 2 and "국내" in head["lead"] and "미주" in head["lead"], head["lead"][:80])
    expect_counts = json.load(open(os.path.join(ROOT, "data/coordinators.json")))["people"]
    exp = {}
    for p_ in expect_counts:
        exp[p_["group"]] = exp.get(p_["group"], 0) + 1
    exp_total = len(expect_counts)
    check("coordinators two sections", head["h2s"] == [f"국내 인력 {exp['domestic']}명", f"미주 현지 인력 {exp['us']}명"], head["h2s"])
    check("coordinators columns", head["cols"] == ["이름", "지역", "경력연수", "경력내용"] and head["colsUs"] == head["cols"], head["cols"])
    check(f"coordinators counts {exp['domestic']}/{exp['us']} = {exp_total}", head["counts"] == {"domestic": exp["domestic"], "us": exp["us"]}, head["counts"])
    check("coordinators rendered from json", head["src"] == "json" and len(head["rows"]) == exp_total, head["src"])
    names = [r[0] for r in head["rows"]]
    mask_ok = all(re.fullmatch(r"[가-힣A-Za-z]\*\*", n) for n in names)
    check("coordinators names masked (성1자 + **)", mask_ok, [n for n in names if not re.fullmatch(r"[가-힣A-Za-z]\*\*", n)][:5])
    years_ok = all(r[2] for r in head["rows"])
    check("coordinators every row has years", years_ok, [r for r in head["rows"] if not r[2]][:2])
    career_lens = [len(r[3]) for r in head["rows"]]
    check("coordinators career lines 30~110 chars", min(career_lens) >= 30 and max(career_lens) <= 110, (min(career_lens), max(career_lens)))

    leak = re.findall(r"(01\d[-. ]?\d{3,4}[-. ]?\d{4}|\d{2,3}-\d{3,4}-\d{4}|[\w.+-]+@[\w-]+\.[\w.-]+|https?://|www\.|카톡|카카오|인스타|@[A-Za-z0-9_]{3,})", head["bodyText"])
    check("coordinators no contact strings", not leak, leak[:5])
    emoji = re.findall("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\u2b00-\u2bff\ufe0f]", head["bodyText"])
    check("coordinators no emoji", not emoji, emoji[:5])
    check("coordinators indexable (noindex 해제)", "noindex" not in head["robots"], head["robots"] or "none")
    check("coordinators canonical", head["canonical"] == "https://expomate.co.kr/coordinators.html", head["canonical"])
    check("coordinators 내비·푸터 링크 1개씩", head["navCount"] == 1 and head["footCount"] == 1, (head["navCount"], head["footCount"]))
    check("coordinators 메뉴 항목 '코디·통역 현황'", "코디·통역 현황" in head["menuText"] and head["menuText"].index("코디·통역 현황") == head["menuText"].index("코디·통역 지원") + 1, head["menuText"])
    check("coordinators console clean", not cerr, cerr[:3])

    cp.screenshot(path="work/expomate/shots/coordinators-desktop-1280.png")
    cctx.close()

    # 정적 폴백(JS 끔) — 표가 그대로 보여야 함
    nctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR", java_script_enabled=False)
    np_ = nctx.new_page()
    np_.goto("http://127.0.0.1:8781/coordinators.html", wait_until="load", timeout=45000)
    np_.wait_for_timeout(300)
    st = np_.evaluate("""() => ({
        rows: document.querySelectorAll('.coord-table tbody tr').length,
        first: document.querySelector('.coord-table tbody tr td') ? document.querySelector('.coord-table tbody tr td').innerText.trim() : ''
    })""")
    check("coordinators static rows without JS", st["rows"] == exp_total and st["first"].endswith("**"), st)
    nctx.close()

    # 모바일 390 — 카드형 접힘 + 가로 넘침 없음
    mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR")
    mp_ = mctx.new_page()
    mp_.goto("http://127.0.0.1:8781/coordinators.html", wait_until="load", timeout=45000)
    mp_.wait_for_timeout(1000)
    st = mp_.evaluate("""() => {
        const tr = document.querySelector('.coord-table tbody tr');
        const td = tr.querySelector('td');
        return {
            ov: document.documentElement.scrollWidth,
            cw: document.documentElement.clientWidth,
            theadHidden: getComputedStyle(document.querySelector('.coord-table thead')).display === 'none',
            rowDisplay: getComputedStyle(tr).display,
            label: getComputedStyle(td, '::before').content
        };
    }""")
    check("coordinators mobile no overflow", st["ov"] <= st["cw"] + 1, (st["ov"], st["cw"]))
    check("coordinators mobile card layout", st["theadHidden"] and st["rowDisplay"] == "block" and "이름" in st["label"], st)
    mp_.screenshot(path="work/expomate/shots/coordinators-mobile-390.png")
    mp_.evaluate("document.querySelector('#domestic').scrollIntoView()")
    mp_.wait_for_timeout(400)
    mp_.screenshot(path="work/expomate/shots/coordinators-mobile-390-cards.png")
    mctx.close()

    # 데이터 파일 + 사이트맵/내비 제외
    jctx = browser.new_context(locale="ko-KR")
    jp = jctx.new_page()
    jr = jp.goto("http://127.0.0.1:8781/data/coordinators.json", wait_until="load", timeout=45000)
    jdata = jp.evaluate("() => document.body.innerText")
    j = json.loads(jdata)
    check(f"coordinators.json 200 + {exp_total} people", jr.status == 200 and len(j["people"]) == exp_total, len(j["people"]))
    check("coordinators.json masked + no contact", all(re.fullmatch(r"[가-힣A-Za-z]\*\*", p["name"]) for p in j["people"]) and not re.search(r"@|010-|https?://", jdata), True)
    sm = jp.goto("http://127.0.0.1:8781/sitemap.xml", wait_until="load", timeout=30000)
    sm_txt = jp.evaluate("() => document.body.innerText")
    check("coordinators in sitemap", "coordinators.html" in sm_txt, sm_txt[:80])
    jctx.close()

    # ---------- 전화·카카오톡 제거 · 이메일 노출 · 메뉴 항목 (라이브) ----------
    PAGES_CHK = ["/", "/terms.html", "/exhibitions/", "/blog/", "/blog/kdex-2026-top3-companies/", "/blog/follow-up-after-exhibition/",
                 "/blog/exhibition-proxy-guide/", "/blog/ces-2027-remote-scouting/",
                 "/blog/ces-2027-proxy-visit-cost/", "/blog/b2b-exhibition-roi-cost/", "/blog/booth-visit-priority/",
                 "/recruit/", "/coordinators.html", "/thanks.html", "/recruit/thanks.html"]
    BANNED = ["3445", "tel:", "pf.kakao.com", "open.kakao.com", "카카오", "카톡", "대표전화",
              "미디어 파트너", "미디어 3사", "통역 협력", "CEO투데이", "AI투데이", "블록체인투데이", "글로벌번역"]
    cctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    cpage = cctx.new_page()
    bad_contact, no_mail, menu_bad, menu_absent = [], [], [], []
    for path in PAGES_CHK:
        resp = cpage.goto(BASE.rstrip("/") + path, wait_until="load", timeout=45000)
        cpage.wait_for_timeout(300)
        st = cpage.evaluate("() => ({html: document.documentElement.outerHTML, text: document.body.innerText, status: 0})")
        hits = [b for b in BANNED if b in st["html"] or b in st["text"]]
        if hits or resp is None or resp.status != 200:
            bad_contact.append((path, hits, resp.status if resp else None))
        if "info@expomate.co.kr" not in st["html"]:
            no_mail.append(path)
        if path in ("/thanks.html", "/recruit/thanks.html"):
            continue
        nav = cpage.evaluate("""() => {
            const links = [...document.querySelectorAll('.main-nav a')];
            const labels = links.map(a => a.textContent.trim());
            const idx = labels.indexOf('코디·통역 현황');
            return {labels, idx, href: idx >= 0 ? links[idx].getAttribute('href') : '', prev: idx > 0 ? labels[idx-1] : ''};
        }""")
        if nav["idx"] < 0 or not nav["href"].endswith("coordinators.html"):
            menu_absent.append(path)
        elif nav["prev"] != "코디·통역 지원":
            menu_bad.append((path, nav["labels"]))
    check("라이브: 전화·카카오톡·미디어 파트너 상호 0건 · 전 페이지 200", not bad_contact, bad_contact[:5])
    check("라이브: 전 페이지 이메일 노출", not no_mail, no_mail)
    check("라이브: 전 페이지 내비에 '코디·통역 현황'", not menu_absent, menu_absent)
    check("라이브: 메뉴 위치가 '코디·통역 지원' 바로 다음", not menu_bad, menu_bad[:3])

    # 좌석 스크린샷: 데스크톱 헤더·푸터, 모바일 햄버거 메뉴·푸터
    cpage.goto(BASE, wait_until="load", timeout=45000)
    cpage.wait_for_timeout(500)
    cpage.screenshot(path="work/expomate/shots/contact-desktop-header-1280.png", clip={"x": 0, "y": 0, "width": 1280, "height": 110})
    cpage.evaluate("document.querySelector('.site-footer').scrollIntoView({block:'end'})")
    cpage.wait_for_timeout(400)
    cpage.screenshot(path="work/expomate/shots/contact-desktop-footer-1280.png")
    cctx.close()

    mctx2 = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    mp2 = mctx2.new_page()
    mp2.goto(BASE, wait_until="load", timeout=45000)
    mp2.wait_for_timeout(500)
    mp2.click("#nav-toggle")
    mp2.wait_for_timeout(400)
    mp2.screenshot(path="work/expomate/shots/contact-mobile-390-menu.png")
    mp2.click("#nav-toggle")
    mp2.wait_for_timeout(300)
    mp2.evaluate("document.querySelector('.site-footer').scrollIntoView({block:'end'})")
    mp2.wait_for_timeout(400)
    mp2.screenshot(path="work/expomate/shots/contact-mobile-390-footer.png")
    ov2 = mp2.evaluate("() => ({s: document.documentElement.scrollWidth, c: document.documentElement.clientWidth})")
    check("모바일 390 가로 넘침 없음(연락처 정리 후)", ov2["s"] <= ov2["c"] + 1, ov2)
    mctx2.close()

    # ---------- 이용약관(terms.html) ----------
    tctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    tp = tctx.new_page()
    terr = []
    tp.on("console", lambda m: terr.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    tresp = tp.goto(BASE + "terms.html", wait_until="load", timeout=45000)
    tp.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
    tp.wait_for_timeout(500)
    check("terms HTTP 200", tresp is not None and tresp.status == 200, tresp.status if tresp else "no response")
    tst = tp.evaluate("""() => {
        const arts = [...document.querySelectorAll('article.legal-article')];
        const heads = arts.map(a => (a.querySelector('h2') || {}).innerText || '').map(s => s.replace(/\\s+/g,' ').trim());
        const clauses = heads.filter(h => /^제\\d+조/.test(h));
        const biz = document.querySelector('.legal-biz') ? document.querySelector('.legal-biz').innerText.replace(/\\s+/g,' ') : '';
        const canon = (document.querySelector('link[rel=canonical]') || {}).href || '';
        const ogurl = (document.querySelector('meta[property=\"og:url\"]') || {}).content || '';
        const robots = (document.querySelector('meta[name=robots]') || {}).content || '';
        const html = document.documentElement.outerHTML;
        const toc = [...document.querySelectorAll('nav.legal-toc a')].map(a => a.getAttribute('href'));
        const closings = [...document.querySelectorAll('article#addendum p')].map(p => p.innerText.trim());
        return {nArts: arts.length, heads, nClauses: clauses.length, biz, canon, ogurl, robots,
                tel: html.includes('tel:'), kakao: html.includes('카카오톡') || html.includes('카톡'),
                old: html.includes('3445-0599') || html.includes('3445'), toc, closings,
                h1: (document.querySelector('h1') || {}).innerText || '',
                overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth};
    }""")
    check("terms 조문 14개 렌더(부칙 1개 별도)", tst["nClauses"] == 14 and tst["nArts"] == 15, (tst["nClauses"], tst["nArts"]))
    check("terms 조문 번호 1~14 순서",
          [h.split()[0] for h in tst["heads"][:14]] == [f"제{i}조" for i in range(1, 15)], tst["heads"][:3])
    check("terms 부칙 렌더", tst["heads"][-1] == "부칙" and len(tst["closings"]) == 3, (tst["heads"][-1:], tst["closings"]))
    biz_ok = all(t in tst["biz"] for t in ["글로벌씨엔에스", "정주필", "211-08-02448",
                                           "제2012-서울서초-1425호", "강남대로 365, 1709호", "info@expomate.co.kr"])
    check("terms 사업자 정보·이메일 표시", biz_ok, tst["biz"][:120])
    check("terms 전화(tel:)·카톡·3445 0건", not tst["tel"] and not tst["kakao"] and not tst["old"],
          (tst["tel"], tst["kakao"], tst["old"]))
    check("terms canonical = og:url",
          tst["canon"] == "https://expomate.co.kr/terms.html" and tst["ogurl"] == tst["canon"],
          (tst["canon"], tst["ogurl"]))
    check("terms 검색 노출 허용", "noindex" not in tst["robots"], tst["robots"])
    check("terms 목차 15개 앵커", len(tst["toc"]) == 15 and all(h.startswith("#") for h in tst["toc"]), tst["toc"][:3])
    check("terms 데스크톱 가로 넘침 없음", tst["overflow"] <= 1, tst["overflow"])

    # 목차 앵커 클릭 → 해당 조문으로 이동(고정 헤더에 가리지 않음)
    tp.click('nav.legal-toc a[href="#article-8"]')
    tp.wait_for_timeout(700)
    anchor = tp.evaluate("""() => {
        const el = document.getElementById('article-8');
        const r = el.getBoundingClientRect();
        const hh = document.querySelector('.site-header').getBoundingClientRect().height;
        return {hash: location.hash, top: Math.round(r.top), header: Math.round(hh), visible: r.top < window.innerHeight};
    }""")
    check("terms 목차 앵커 이동(#article-8)",
          anchor["hash"] == "#article-8" and anchor["visible"] and -2 <= anchor["top"] <= anchor["header"] + 60, anchor)
    check("terms console clean", not terr, terr[:3])
    tp.evaluate("window.scrollTo(0,0)")
    tp.wait_for_timeout(500)
    tp.screenshot(path="work/expomate/shots/terms-desktop-1280-top.png")
    tp.click('nav.legal-toc a[href="#article-8"]')
    tp.wait_for_timeout(600)
    tp.screenshot(path="work/expomate/shots/terms-desktop-1280-article8.png")
    tp.evaluate("window.scrollTo(0,0)")
    tp.evaluate("document.querySelector('.legal-toc').style.position = 'static'")
    tp.wait_for_timeout(400)
    tp.screenshot(path="work/expomate/shots/terms-desktop-1280-full.png", full_page=True)
    tp.evaluate("document.querySelector('.legal-toc').style.position = ''")
    tctx.close()

    # 전 페이지 푸터 '이용약관' 링크(눌러서 이동되는지 포함)
    FOOT_PAGES = ["/", "/coordinators.html", "/exhibitions/", "/recruit/", "/thanks.html",
                  "/recruit/thanks.html", "/blog/", "/blog/exhibition-proxy-guide/",
                  "/blog/ces-2027-remote-scouting/", "/blog/ces-2027-proxy-visit-cost/",
                  "/blog/b2b-exhibition-roi-cost/", "/blog/booth-visit-priority/"]
    fctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    fp = fctx.new_page()
    no_link = []
    for path in FOOT_PAGES:
        r = fp.goto(BASE.rstrip("/") + path, wait_until="load", timeout=45000)
        fp.wait_for_timeout(250)
        st = fp.evaluate("""() => {
            const as = [...document.querySelectorAll('.footer-legal a, .footer-links a')];
            const hit = as.filter(a => a.textContent.trim() === '이용약관');
            return {count: hit.length, href: hit.length ? hit[0].getAttribute('href') : '', status: 0};
        }""")
        if (r is None or r.status != 200) or st["count"] < 1 or not st["href"].endswith("/terms.html"):
            no_link.append((path, st, r.status if r else None))
    check("전 페이지 푸터 '이용약관' 링크", not no_link, no_link[:4])

    fp.goto(BASE + "coordinators.html", wait_until="load", timeout=45000)
    fp.wait_for_timeout(300)
    fp.click('.footer-legal a[href="/terms.html"]')
    fp.wait_for_load_state("load")
    fp.wait_for_timeout(400)
    st = fp.evaluate("() => ({path: location.pathname, h1: (document.querySelector('h1')||{}).innerText||''})")
    check("푸터 링크 클릭 → /terms.html 이동", st["path"] == "/terms.html" and "이용약관" in st["h1"], st)
    fctx.close()

    # 모바일 390 — 약관 페이지
    tmctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, locale="ko-KR")
    tmp = tmctx.new_page()
    tmp.goto(BASE + "terms.html", wait_until="load", timeout=45000)
    tmp.evaluate("document.documentElement.style.scrollBehavior = 'auto'")
    tmp.wait_for_timeout(700)
    st = tmp.evaluate("""() => {
        const ov = document.documentElement.scrollWidth - document.documentElement.clientWidth;
        const toc = getComputedStyle(document.querySelector('nav.legal-toc')).position;
        const cols = getComputedStyle(document.querySelector('.legal-layout')).gridTemplateColumns.split(' ').length;
        return {ov, toc, cols, tocLinks: document.querySelectorAll('nav.legal-toc a').length};
    }""")
    check("terms 모바일 390 가로 넘침 없음", st["ov"] <= 1, st)
    check("terms 모바일 목차·본문 1단", st["cols"] == 1 and st["toc"] == "static" and st["tocLinks"] == 15, st)
    tmp.screenshot(path="work/expomate/shots/terms-mobile-390-top.png")
    tmp.evaluate("document.getElementById('article-8').scrollIntoView()")
    tmp.wait_for_timeout(400)
    tmp.screenshot(path="work/expomate/shots/terms-mobile-390-article8.png")
    tmp.evaluate("window.scrollTo(0,0)")
    tmp.evaluate("document.querySelector('.legal-toc').style.position = 'static'")
    tmp.wait_for_timeout(400)
    tmp.screenshot(path="work/expomate/shots/terms-mobile-390-full.png", full_page=True)
    tmp.evaluate("document.querySelector('.legal-toc').style.position = ''")
    tmctx.close()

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
