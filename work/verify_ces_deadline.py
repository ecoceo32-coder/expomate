"""CES 2027 마감 카운트다운 배너 검증 + 스크린샷.

사용법:
  python3 work/verify_ces_deadline.py local   # 127.0.0.1:8791 정적 서버
  python3 work/verify_ces_deadline.py live    # https://expomate.co.kr/
"""
import functools
import json
import os
import re
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

MODE = sys.argv[1] if len(sys.argv) > 1 else "local"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "shots", "ces_deadline_%s" % ("live" if MODE == "live" else "local"))
os.makedirs(SHOTS, exist_ok=True)

SMARTSTORE = "https://smartstore.naver.com/globaltrans/products/13934725774"

if MODE == "local":
    handler = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
    server = ThreadingHTTPServer(("127.0.0.1", 8791), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    BASE = "http://127.0.0.1:8791/"
else:
    BASE = "https://expomate.co.kr/"

results = []


def check(name, ok, detail=""):
    results.append({"check": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("PASS " if ok else "FAIL ") + name + ("" if not detail else " | " + str(detail)[:260]))


READ = """() => {
  const bar = document.querySelector('.ces-deadline');
  if (!bar) return {found: false};
  const pay = bar.querySelector('.btn-ces-pay');
  const rese = bar.querySelector('.btn-ces-ghost');
  const r = bar.getBoundingClientRect();
  const hero = document.querySelector('.hero').getBoundingClientRect();
  const header = document.querySelector('.site-header').getBoundingClientRect();
  return {
    found: true,
    tag: (bar.querySelector('.ces-deadline-tag') || {}).innerText || '',
    title: (bar.querySelector('.ces-deadline-title') || {}).innerText || '',
    meta: (bar.querySelector('.ces-deadline-meta') || {}).innerText || '',
    dday: (bar.querySelector('[data-ces-dday]') || {}).innerText || '',
    label: (bar.querySelector('[data-ces-label]') || {}).innerText || '',
    payText: pay ? pay.innerText.trim() : '',
    payHref: pay ? pay.getAttribute('href') : '',
    payTarget: pay ? pay.getAttribute('target') : '',
    reseText: rese ? rese.innerText.trim() : '',
    reseHref: rese ? rese.getAttribute('href') : '',
    top: Math.round(r.top),
    height: Math.round(r.height),
    heroTop: Math.round(hero.top),
    gridTop: Math.round(document.querySelector('.hero-grid').getBoundingClientRect().top),
    barBottom: Math.round(r.bottom),
    headerBottom: Math.round(header.bottom),
    scrollW: document.documentElement.scrollWidth,
    clientW: document.documentElement.clientWidth,
    bg: getComputedStyle(bar).backgroundImage.slice(0, 60),
    text: bar.innerText
  };
}"""

with sync_playwright() as p:
    browser = p.chromium.launch()
    errs = []
    for label, vp, mobile in [
        ("desktop", {"width": 1440, "height": 1000}, False),
        ("mobile", {"width": 390, "height": 844}, True),
    ]:
        ctx = browser.new_context(viewport=vp, device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
        page = ctx.new_page()
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(1200)
        info = page.evaluate(READ)
        check("[%s] 배너 존재" % label, info.get("found"), info.get("title", ""))
        if info.get("found"):
            check("[%s] 카운트다운 D-day 값" % label, bool(re.match(r"^(D-\d+|D-DAY|종료)$", info["dday"].strip())), info["dday"])
            check("[%s] 라벨 텍스트" % label, info["label"].strip() == "개막까지", info["label"])
            check("[%s] 결제 버튼 → 스마트스토어" % label, info["payHref"] == SMARTSTORE and info["payTarget"] == "_blank", info["payHref"])
            check("[%s] 결제 버튼 문구(가격·VAT 표기)" % label, "10만원" in info["payText"] and "VAT" in info["payText"] and "결제" in info["payText"], info["payText"])
            check("[%s] 사전예약 버튼 → #apply" % label, info["reseHref"] == "#apply", info["reseHref"])
            check("[%s] 히어로 상단 배치(헤더 아래·히어로 본문 위)" % label, info["top"] >= info["headerBottom"] and info["barBottom"] <= info["gridTop"], "top=%s headerBottom=%s barBottom=%s gridTop=%s" % (info["top"], info["headerBottom"], info["barBottom"], info["gridTop"]))
            check("[%s] 가로 넘침 없음" % label, info["scrollW"] <= info["clientW"] + 1, "%s/%s" % (info["scrollW"], info["clientW"]))
            check("[%s] 전화번호 미노출" % label, not re.search(r"0\d{1,2}[-)\s]?\d{3,4}[-]\d{4}", info["text"]), info["text"])
            check("[%s] 카톡 문구 미노출" % label, "카카오" not in info["text"] and "카톡" not in info["text"] and "오픈채팅" not in info["text"])
            check("[%s] 이모지 없음" % label, not re.search("[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]", info["text"]), info["text"])
        page.screenshot(path=os.path.join(SHOTS, "home_%s.png" % label), full_page=False)
        # 배너만 확대 캡처
        bar = page.query_selector(".ces-deadline")
        if bar:
            bar.screenshot(path=os.path.join(SHOTS, "banner_%s.png" % label))
        # 언어 전환 동작 (영어)
        if label == "desktop":
            page.evaluate("() => window.ExpoMateI18n && window.ExpoMateI18n.set('en')")
            page.wait_for_timeout(500)
            en = page.evaluate(READ)
            check("[en] 라벨 영어 전환", en.get("label", "").strip() == "opens in", en.get("label", ""))
            check("[en] D-day 값(영어 표기)", bool(re.match(r"^(\d+ days|D-DAY|closed)$", en.get("dday", "").strip())), en.get("dday", ""))
            check("[en] 결제 버튼 영어", "on-site report" in en.get("payText", "") and "VAT" in en.get("payText", ""), en.get("payText", ""))
            page.screenshot(path=os.path.join(SHOTS, "home_desktop_en.png"))
            page.evaluate("() => window.ExpoMateI18n && window.ExpoMateI18n.set('ko')")
            page.wait_for_timeout(300)
        # 모바일 전체 페이지(배너+히어로)
        if label == "mobile":
            page.screenshot(path=os.path.join(SHOTS, "home_mobile_top.png"))
        ctx.close()
    browser.close()

check("콘솔 오류 없음", len(errs) == 0, "; ".join(errs[:3]))

summary = {"mode": MODE, "base": BASE, "shots": SHOTS, "pass": sum(1 for r in results if r["ok"]), "fail": sum(1 for r in results if not r["ok"]), "results": results}
out = os.path.join(ROOT, "work", "verify_ces_deadline_%s.json" % MODE)
json.dump(summary, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("\n%d pass / %d fail → %s" % (summary["pass"], summary["fail"], out))
sys.exit(0 if summary["fail"] == 0 else 1)
