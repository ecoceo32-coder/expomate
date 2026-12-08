"""폼 백엔드(Formspree) 교체 로컬 검증 — 실제 메일 발송 없이 요청을 가로챈다.

- 성공 응답(200 {"ok":true}) → 각 폼의 thanks 페이지로 이동하는지
- 실패 응답(422) → 오류 문구와 이메일 대체 링크가 뜨는지
- 보내는 필드에 access_key 대신 Formspree 특수 필드가 올바로 실리는지
"""
import functools
import json
import os
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
server = ThreadingHTTPServer(("127.0.0.1", 8791), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:8791/"

results = []


def check(name, ok, detail=None):
    results.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + ("" if detail is None else " | " + str(detail)))


def fill_apply(page):
    page.fill("#f-company", "폼복구테스트")
    page.fill("#f-name", "테스트")
    page.fill("#f-phone", "010-0000-0000")
    page.fill("#f-email", "ecoceo32@gmail.com")
    page.fill("#f-expo", "테스트전시회")
    page.check('input[name="개인정보 수집·이용 동의"]')


def fill_recruit(page):
    page.fill("#r-name", "폼복구테스트")
    page.fill("#r-phone", "010-0000-0000")
    page.fill("#r-email", "ecoceo32@gmail.com")
    page.fill("#r-area", "서울 · 코엑스")
    page.check("#recruit-form input[name='개인정보 수집·이용 동의']")


with sync_playwright() as p:
    browser = p.chromium.launch()

    # 1) 대리참관 신청 — 성공 경로
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    page = ctx.new_page()
    sent = {}

    def ok_handler(route):
        req = route.request
        sent["url"] = req.url
        sent["body"] = req.post_data or ""
        sent["headers"] = req.headers
        route.fulfill(status=200, content_type="application/json",
                      headers={"Access-Control-Allow-Origin": "*"},
                      body=json.dumps({"next": "/thanks", "ok": True}))

    page.route("https://formspree.io/f/xoewvlbw*", ok_handler)
    page.goto(BASE, wait_until="load", timeout=45000)
    page.wait_for_timeout(600)
    fill_apply(page)
    page.click("#submit-btn")
    page.wait_for_url("**/thanks.html", timeout=20000)
    check("apply: thanks.html 이동", page.url.endswith("/thanks.html"), page.url)
    body = sent.get("body", "")
    check("apply: formspree 엔드포인트로 전송", sent.get("url", "").startswith("https://formspree.io/f/xoewvlbw"), sent.get("url"))
    check("apply: Accept: application/json", "application/json" in sent.get("headers", {}).get("accept", ""), sent.get("headers", {}).get("accept"))
    check("apply: subject 필드 전달", "subject=%5B%EC%97%91" in body or "subject=" in body, body[:160])
    check("apply: email 필드(회신주소) 전달", "email=ecoceo32%40gmail.com" in body, "")
    check("apply: honey/gotcha·_next 는 전송 제외", "_gotcha" not in body and "_next" not in body, "")
    ctx.close()

    # 2) 대리참관 신청 — 실패 경로
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    page = ctx.new_page()
    page.route("https://formspree.io/f/xoewvlbw*", lambda route: route.fulfill(
        status=422, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
        body=json.dumps({"ok": False, "errors": [{"field": "email", "message": "bad"}]})))
    page.goto(BASE, wait_until="load", timeout=45000)
    page.wait_for_timeout(600)
    fill_apply(page)
    page.click("#submit-btn")
    page.wait_for_timeout(1500)
    note = page.inner_text("#form-note")
    fallback_visible = page.evaluate("() => !document.querySelector('#form-fallback').hidden")
    check("apply 실패: 오류 안내 문구 표시", "전송이 확인되지 않았습니다" in note, note)
    check("apply 실패: 이메일 대체 링크 노출", fallback_visible, fallback_visible)
    check("apply 실패: thanks 로 가지 않음", page.url == BASE, page.url)
    ctx.close()

    # 3) 코디·통역 지원 — 성공 경로
    ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    page = ctx.new_page()
    sent2 = {}

    def ok_handler2(route):
        sent2["url"] = route.request.url
        sent2["body"] = route.request.post_data or ""
        route.fulfill(status=200, content_type="application/json",
                      headers={"Access-Control-Allow-Origin": "*"},
                      body=json.dumps({"next": "/thanks", "ok": True}))

    page.route("https://formspree.io/f/mgayvzqz*", ok_handler2)
    page.goto(BASE + "recruit/", wait_until="load", timeout=45000)
    page.wait_for_timeout(600)
    fill_recruit(page)
    page.click("#submit-btn")
    page.wait_for_url("**/recruit/thanks.html", timeout=20000)
    check("recruit: thanks.html 이동", page.url.endswith("/recruit/thanks.html"), page.url)
    check("recruit: formspree 엔드포인트로 전송", sent2.get("url", "").startswith("https://formspree.io/f/mgayvzqz"), sent2.get("url"))
    check("recruit: 성함·연락처 전달", "성함=" in sent2.get("body", "") or "%EC%84%B1%ED%95%A8=" in sent2.get("body", ""), sent2.get("body", "")[:160])
    ctx.close()

    browser.close()

server.shutdown()
failed = [r for r in results if not r[1]]
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
sys.exit(1 if failed else 0)
