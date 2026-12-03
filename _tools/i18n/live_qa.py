import os
os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
import json
from playwright.sync_api import sync_playwright

BASE = "https://expomate.co.kr"
ok = 0
fail = 0


def check(name, cond, detail=""):
    global ok, fail
    if cond:
        ok += 1
        print("PASS", name)
    else:
        fail += 1
        print("FAIL", name, "|", str(detail)[:300])


EXPECT = {
    "ko": {"h1": "찾습니다", "btn": "지원서 보내기"},
    "en": {"h1": "We are looking", "btn": "Apply"},
    "zh": {"h1": "招聘", "btn": "申请"},
    "ja": {"h1": "募集", "btn": "応募"},
    "vi": {"h1": "tuyển", "btn": "ứng tuyển"},
}

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)

    pg.goto(BASE + "/recruit/", wait_until="networkidle")
    check("live recruit 200/title", "찾습니다" in pg.inner_text("h1"), pg.inner_text("h1")[:80])
    check("canonical", pg.get_attribute('link[rel="canonical"]', "href") == "https://expomate.co.kr/recruit/")
    check("lang select has 5 options", pg.locator("#lang-select option").count() == 5)
    check("two tracks rendered", pg.locator(".track-card").count() == 2)
    check("form fields present", pg.locator("#recruit-form input[name], #recruit-form select[name], #recruit-form textarea[name]").count() >= 8,
          pg.locator("#recruit-form input[name], #recruit-form select[name], #recruit-form textarea[name]").count())
    check("submit button visible", pg.is_visible("#submit-btn"))
    check("agree checkbox required", pg.get_attribute('input[name="개인정보 수집·이용 동의"]', "required") is not None)

    # 5개 언어 전환 (각 언어에서 고유 문자열 확인 + 폼 라벨 번역 + 폼 값은 한국어 유지)
    for lang, exp in EXPECT.items():
        pg.goto(BASE + "/recruit/?lang=" + lang, wait_until="networkidle")
        pg.wait_for_timeout(400)
        html_lang = pg.evaluate("document.documentElement.lang")
        h1 = pg.inner_text("h1")
        btn = pg.inner_text("#submit-btn")
        arrow = pg.eval_on_selector("#r-track option:nth-child(2)", "el => el.value")
        label = pg.inner_text('label[for="r-track"]')
        nav = pg.inner_text(".main-nav")
        check(f"[{lang}] html lang", html_lang == lang, html_lang)
        check(f"[{lang}] h1 translated", exp["h1"].lower() in h1.lower(), h1)
        check(f"[{lang}] submit button translated", exp["btn"].lower() in btn.lower(), btn)
        check(f"[{lang}] select shows {lang}", pg.input_value("#lang-select") == lang, pg.input_value("#lang-select"))
        check(f"[{lang}] form option value stays Korean", arrow == "현지 통역", arrow)
        check(f"[{lang}] nav rendered", len(nav.strip()) > 5, nav)
        check(f"[{lang}] form labels translated" if lang != "ko" else f"[{lang}] form labels korean",
              (label != "지원 구분") if lang != "ko" else ("지원 구분" in label), label)
        pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "shots", "live_recruit_" + lang + ".png"),
                      full_page=False)

    # 언어 유지(새로고침)
    pg.goto(BASE + "/recruit/?lang=vi", wait_until="networkidle")
    pg.wait_for_timeout(300)
    pg.reload(wait_until="networkidle")
    pg.wait_for_timeout(300)
    check("vi persists after reload", pg.evaluate("document.documentElement.lang") == "vi", pg.evaluate("document.documentElement.lang"))

    # 폼 제출 경로 검증: formsubmit.co 요청을 가로채 실제 메일이 나가지 않게 함
    sent = {}

    def handle(route):
        sent["url"] = route.request.url
        sent["post"] = route.request.post_data
        route.fulfill(status=200, content_type="application/json", body='{"success":"true"}')

    pg.route("**formsubmit.co/**", handle)
    pg.goto(BASE + "/recruit/?lang=ko", wait_until="networkidle")
    pg.wait_for_timeout(300)
    pg.fill("#r-name", "QA 테스트")
    pg.fill("#r-phone", "010-0000-0000")
    pg.fill("#r-email", "qa-test@example.com")
    pg.fill("#r-area", "서울 · 코엑스")
    pg.check('input[name="개인정보 수집·이용 동의"]')
    pg.click("#submit-btn")
    try:
        pg.wait_for_timeout(2500)
    except Exception:
        pass
    print("INTERCEPTED:", json.dumps({k: (v[:300] if isinstance(v, str) else v) for k, v in sent.items()}, ensure_ascii=False))
    check("submit triggered formsubmit POST (intercepted, no mail sent)", "formsubmit.co" in sent.get("url", ""), sent.get("url"))
    check("post data carries form fields", sent.get("post") and "QA%20" in (sent.get("post") or "") or "QA" in (sent.get("post") or ""), (sent.get("post") or "")[:200])
    check("current url is thanks", pg.url.endswith("/recruit/thanks.html") or "thanks" in pg.url, pg.url)

    # thanks 페이지 확인
    r = pg.request.get(BASE + "/recruit/thanks.html")
    check("thanks 200", r.status == 200, r.status)

    check("no JS errors on live", not errs, errs[:4])
    b.close()

print("RESULT", ok, "passed,", fail, "failed")
