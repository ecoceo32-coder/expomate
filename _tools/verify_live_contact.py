"""verify_live_contact.py — 배포 후 라이브(expomate.co.kr) 무쿠키 검사

- 사이트맵 전체 URL + 보조 페이지/에셋: HTTP 200
- 전화번호·카카오톡 문자열 0건 (HTML·JS·JSON·TXT·XML)
- 페이지마다 이메일·상담 폼 링크, 내비 '코디·통역 현황' 링크
- coordinators.html: meta robots noindex 없음 · canonical · sitemap 포함
"""
import json
import re
import sys
import urllib.request

BASE = "https://expomate.co.kr"
BANNED = ["3445-0599", "3445", "tel:", "pf.kakao.com", "open.kakao.com",
          "카카오톡", "카톡", "대표전화", "전화 문의", "전화 상담",
          "미디어 파트너", "미디어 3사", "통역 협력", "CEO투데이", "AI투데이",
          "블록체인투데이", "글로벌번역"]
UA = "Mozilla/5.0 (compatible; ExpoMateCheck/1.0)"

results = []


def check(name, ok, detail=""):
    results.append({"check": name, "ok": bool(ok), "detail": str(detail)[:300]})
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)[:180]) if detail else ""))


def get(path):
    url = BASE + path
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:  # noqa: BLE001
        return None, str(e)


status, sm = get("/sitemap.xml")
check("sitemap 200", status == 200, status)
locs = re.findall(r"<loc>(.*?)</loc>", sm)
check("sitemap 주요 URL 포함", len(locs) >= 10 and all(f"{BASE}{p}" in locs for p in
      ["/", "/terms.html", "/recruit/", "/coordinators.html", "/blog/"]), locs)
check("coordinators in sitemap", f"{BASE}/coordinators.html" in locs, len(locs))

PAGES = [u.replace(BASE, "") or "/" for u in locs] + ["/thanks.html", "/recruit/thanks.html"]
ASSETS = ["/assets/js/i18n.js", "/assets/js/main.js", "/assets/js/recruit.js",
          "/assets/css/style.css", "/feed.xml", "/llms.txt",
          "/_tools/i18n/en.json", "/_tools/i18n/zh.json", "/_tools/i18n/ja.json",
          "/_tools/i18n/vi.json", "/_tools/i18n/strings.txt", "/robots.txt"]

problems = []
pages_no_mail = []
pages_no_form = []
pages_no_menu = []
for path in PAGES:
    st, body = get(path)
    if st != 200:
        problems.append((path, "status", st))
        continue
    hits = [b for b in BANNED if b in body]
    if hits:
        problems.append((path, "banned", hits))
    if "info@expomate.co.kr" not in body:
        pages_no_mail.append(path)
    if path not in ("/thanks.html", "/recruit/thanks.html"):
        has_form = ("formspree.io/f/" in body) or ('id="apply"' in body) or ("#apply" in body)
        if not has_form:
            pages_no_form.append(path)
    if path not in ("/thanks.html", "/recruit/thanks.html"):
        if not re.search(r'href="[^"]*coordinators\.html"[^>]*>코디·통역 현황', body):
            pages_no_menu.append(path)

check("전 페이지 200 · 전화/카카오/미디어 파트너 상호 0건", not problems, problems[:6])
check("전 페이지 이메일 노출", not pages_no_mail, pages_no_mail)
check("전 페이지 상담·신청 폼 링크", not pages_no_form, pages_no_form)
check("전 페이지 내비 '코디·통역 현황' 링크", not pages_no_menu, pages_no_menu)

asset_bad = []
for path in ASSETS:
    st, body = get(path)
    if st != 200:
        asset_bad.append((path, "status", st))
        continue
    hits = [b for b in BANNED if b in body]
    if hits:
        asset_bad.append((path, hits))
check("에셋(JS·CSS·JSON·XML·TXT) 200 · 금지 문자열 0건", not asset_bad, asset_bad[:6])

st, coord = get("/coordinators.html")
m = re.search(r'<meta name="robots" content="([^"]*)"', coord)
canon = re.search(r'<link rel="canonical" href="([^"]*)"', coord)
check("coordinators meta robots 없음/색인 허용", (m is None) or ("noindex" not in m.group(1)), m.group(1) if m else "none")
check("coordinators canonical", bool(canon) and canon.group(1) == BASE + "/coordinators.html", canon.group(1) if canon else None)
check("coordinators 이메일·폼 안내", "info@expomate.co.kr" in coord and "#apply" in coord, "")

st, robots = get("/robots.txt")
check("robots.txt 200 · sitemap 안내", st == 200 and "sitemap.xml" in robots, robots.replace("\n", " ")[:80])

fails = [r for r in results if not r["ok"]]
print(f"\n{len(results) - len(fails)}/{len(results)} passed")
with open("work/expomate/verify_live_contact_report.json", "w", encoding="utf-8") as f:
    json.dump({"base": BASE, "results": results, "urls": locs}, f, ensure_ascii=False, indent=1)
sys.exit(0 if not fails else 1)
