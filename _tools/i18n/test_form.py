import os
os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
import functools, json, threading, urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "evidence")
os.makedirs(OUT, exist_ok=True)
handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
server = ThreadingHTTPServer(("127.0.0.1", 8791), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:8791"

captured = {}


def handle(route):
    req = route.request
    captured["body"] = req.post_data
    captured["headers"] = dict(req.headers)
    route.fulfill(status=200, content_type="application/json", body='{"success":"true","message":"ok"}')


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 1000})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.route("https://formsubmit.co/ajax/**", handle)

    pg.goto(BASE + "/recruit/", wait_until="networkidle")

    # 트랙 빠른 선택
    pg.click('[data-select-track="현지 통역"]')
    pg.wait_for_timeout(700)
    print("track select:", pg.eval_on_selector("#r-track", "el => el.value"))

    pg.select_option("#r-track", "현지 통역")
    pg.fill("#r-name", "테스트 지원자")
    pg.fill("#r-phone", "010-1234-5678")
    pg.fill("#r-email", "test@example.com")
    pg.fill("#r-area", "일본 도쿄 · 도쿄빅사이트")
    pg.select_option("#r-lang", "일본어")
    pg.select_option("#r-level", "비즈니스 통역 가능")
    pg.fill("#r-intro", "CES 2025 통역 3회, 도쿄 거주 5년.")
    pg.check('input[name="개인정보 수집·이용 동의"]')
    pg.screenshot(path=os.path.join(OUT, "recruit_form_filled.png"))
    pg.click("#submit-btn")
    pg.wait_for_url("**/recruit/thanks.html", timeout=20000)
    pg.wait_for_load_state("networkidle")
    print("landed:", pg.url)
    print("thanks h1:", pg.inner_text("h1"))
    pg.screenshot(path=os.path.join(OUT, "recruit_form_thanks.png"))

    data = urllib.parse.parse_qs(captured.get("body", ""))
    picked = {k: v[0] for k, v in data.items() if k in (
        "_subject", "_template", "_next", "_replyto", "email", "지원 구분", "성함", "연락처",
        "이메일", "거주 지역·활동 가능 전시장", "가능 외국어", "통역 수준", "경력·자기소개",
        "개인정보 수집·이용 동의", "유입경로")}
    print("payload:", json.dumps(picked, ensure_ascii=False, indent=1))
    print("replyto header:", captured.get("headers", {}).get("content-type"))
    print("errors:", errs[:5])
    b.close()
