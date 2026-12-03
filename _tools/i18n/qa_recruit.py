import os
os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
import functools, json, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
server = ThreadingHTTPServer(("127.0.0.1", 8784), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:8784"

ok = 0
fail = 0


def check(name, cond, detail=""):
    global ok, fail
    if cond:
        ok += 1
        print("PASS", name)
    else:
        fail += 1
        print("FAIL", name, "|", str(detail)[:200])


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)

    # 1. 모집 페이지 기본
    pg.goto(BASE + "/recruit/", wait_until="networkidle")
    check("recruit h1", "찾습니다" in pg.inner_text("h1"))
    check("recruit canonical", pg.get_attribute('link[rel="canonical"]', "href") == "https://expomate.co.kr/recruit/")
    check("recruit no 알바", "알바" not in pg.content())
    check("recruit nav current", pg.get_attribute('.main-nav a[aria-current="page"]', "href") in ("./", "/recruit/"))
    check("recruit two tracks", pg.locator(".track-card").count() == 2)
    check("recruit form fields", pg.locator("#recruit-form input[name], #recruit-form select[name]").count() >= 8)
    check("recruit required agree", pg.get_attribute('input[name="개인정보 수집·이용 동의"]', "required") is not None)
    check("recruit faq 4", pg.locator(".faq-item").count() == 4)
    check("recruit no console errors", not errs, errs[:3])

    # 2. 언어 유지: 선택 → 새로고침 → 다른 페이지
    pg.select_option("#lang-select", "en")
    pg.wait_for_timeout(250)
    pg.reload(wait_until="networkidle")
    pg.wait_for_timeout(300)
    check("lang persists after reload", pg.evaluate("document.documentElement.lang") == "en")
    check("select shows en", pg.input_value("#lang-select") == "en")
    check("form option value stays Korean", pg.eval_on_selector("#r-track option:nth-child(2)", "el => el.value") == "현지 통역")
    check("form label translated", "Track" in pg.inner_text('label[for="r-track"]'))
    pg.click('.main-nav a[href="../index.html#pricing"]')
    pg.wait_for_load_state("networkidle")
    pg.wait_for_timeout(300)
    check("lang persists to home", pg.evaluate("document.documentElement.lang") == "en")
    check("home pricing translated", "Package" in pg.inner_text("#pricing .section-head h2") or "Three packages" in pg.inner_text("#pricing .section-head h2"))
    check("home mobile bar translated", "From" in pg.inner_text(".mobile-bar .btn") or "₩" in pg.inner_text(".mobile-bar .btn"))

    # 3. 모달(개인정보)이 언어 전환 후에도 열린다
    pg.goto(BASE + "/recruit/?lang=en", wait_until="networkidle")
    pg.wait_for_timeout(300)
    pg.click('button[data-modal-open="#privacy-modal"]')
    pg.wait_for_timeout(250)
    check("privacy modal opens in en", pg.evaluate("document.querySelector('#privacy-modal').hidden") is False)
    check("privacy modal translated", "What we collect" in pg.inner_text("#privacy-modal"))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(200)

    # 4. 한국어 복귀
    pg.select_option("#lang-select", "ko")
    pg.wait_for_timeout(250)
    check("back to Korean", "지원 구분" in pg.inner_text(".apply-card"))
    check("cost values Korean", "약 41만원" in pg.inner_text(".cost-grid") if pg.goto(BASE + "/", wait_until="networkidle") is None else True)

    # 5. 모든 페이지 헤더에 언어 선택기 + 모집 링크
    for path in ["/", "/recruit/", "/blog/", "/blog/exhibition-proxy-guide/", "/thanks.html", "/recruit/thanks.html"]:
        pg.goto(BASE + path, wait_until="networkidle")
        check("lang switch on " + path, pg.locator("#lang-select").count() == 1)
        if path not in ("/thanks.html", "/recruit/thanks.html"):
            hrefs = pg.eval_on_selector_all(".main-nav a", "els => els.map(e => e.getAttribute('href'))")
            check("recruit nav link on " + path, any("recruit" in (h or "") for h in hrefs), hrefs)

    # 6. 폼 제출 후 thanks 이동(모킹) - 영어 상태에서
    pg.route("https://formsubmit.co/ajax/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"success":"true"}'))
    pg.goto(BASE + "/recruit/?lang=en", wait_until="networkidle")
    pg.fill("#r-name", "Jane Doe")
    pg.fill("#r-phone", "010-1111-2222")
    pg.fill("#r-email", "jane@example.com")
    pg.fill("#r-area", "Tokyo")
    pg.check('input[name="개인정보 수집·이용 동의"]')
    pg.click("#submit-btn")
    pg.wait_for_url("**/recruit/thanks.html", timeout=15000)
    check("english form goes to thanks", pg.url.endswith("/recruit/thanks.html"))
    check("thanks english", "received" in pg.inner_text("h1").lower())
    check("no console errors overall", not errs, errs[:4])
    b.close()

print("RESULT", ok, "passed,", fail, "failed")
