"""verify_live_terms.py — 배포 후 라이브(expomate.co.kr) 이용약관 페이지 검사

- /terms.html HTTP 200 · 조문 14개 · 부칙 렌더 · 사업자 정보·이메일 표시
- tel:·카카오톡·3445-0599 0건 · canonical/og:url 일치 · robots 색인 허용
- 사이트맵에 terms.html 포함 · 주요 페이지 푸터 '이용약관' 링크
"""
import json
import re
import sys
import urllib.request

BASE = "https://expomate.co.kr"
UA = "Mozilla/5.0 (compatible; ExpoMateCheck/1.0)"
BANNED = ["tel:", "카카오톡", "카톡", "3445-0599", "3445", "대표전화"]

results = []


def check(name, ok, detail=""):
    results.append({"check": name, "ok": bool(ok), "detail": str(detail)[:300]})
    print(("PASS " if ok else "FAIL ") + name + ((" | " + str(detail)[:180]) if detail else ""))


def get(path):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:  # noqa: BLE001
        return None, str(e)


def main():
    status, html = get("/terms.html?cb=20261208")
    check("terms HTTP 200", status == 200, status)
    if status != 200:
        print(json.dumps(results, ensure_ascii=False, indent=1))
        return 1

    heads = re.findall(r'<article class="legal-article" id="[^"]+">\s*<h2>(.*?)</h2>', html)
    clauses = [h for h in heads if re.match(r"제\d+조", h)]
    nums = [int(re.match(r"제(\d+)조", h).group(1)) for h in clauses]
    check("terms 조문 14개 렌더", nums == list(range(1, 15)), heads)
    check("terms 부칙 렌더", "부칙" in heads, heads[-1] if heads else "")
    toc_block = re.search(r'<nav class="legal-toc".*?</nav>', html, re.S)
    toc_links = re.findall(r'href="#([^"]+)"', toc_block.group(0)) if toc_block else []
    check("terms 목차 15개(제1~14조·부칙)",
          toc_block is not None and len(toc_links) == 15
          and toc_links[:14] == [f"article-{i}" for i in range(1, 15)] and toc_links[14] == "addendum",
          toc_links)

    biz_tokens = ["글로벌씨엔에스", "정주필", "211-08-02448", "제2012-서울서초-1425호",
                  "서울특별시 서초구 강남대로 365, 1709호 (서초동, 도씨에빛1차)", "info@expomate.co.kr"]
    check("terms 사업자 정보·이메일", all(t in html for t in biz_tokens),
          [t for t in biz_tokens if t not in html])
    bad = [t for t in BANNED if t in html]
    check("terms 전화·카톡·옛 번호 0건", not bad, bad)
    check("terms canonical", '<link rel="canonical" href="https://expomate.co.kr/terms.html">' in html, "")
    check("terms og:url", '<meta property="og:url" content="https://expomate.co.kr/terms.html">' in html, "")
    check("terms 색인 허용", "noindex" not in (re.search(r'<meta name="robots" content="([^"]+)"', html) or [None, ""])[1],
          "")

    status, sm = get("/sitemap.xml")
    locs = re.findall(r"<loc>(.*?)</loc>", sm)
    check("sitemap 200", status == 200, status)
    check("sitemap 에 terms.html", "https://expomate.co.kr/terms.html" in locs, len(locs))

    pages = [p.replace(BASE, "") or "/" for p in locs] + ["/thanks.html", "/recruit/thanks.html"]
    no_link, p200 = [], []
    for path in pages:
        st, body = get(path + ("?cb=20261208" if "?" not in path else ""))
        if st != 200:
            p200.append((path, st))
            continue
        if not re.search(r'<a class="link-btn" href="/terms.html"[^>]*>이용약관</a>', body):
            no_link.append(path)
    check("전 페이지 200", not p200, p200)
    check("전 페이지 푸터 '이용약관' 링크", not no_link, no_link)

    fails = [r for r in results if not r["ok"]]
    print(f"\n{len(results) - len(fails)}/{len(results)} passed")
    with open("work/expomate/verify_live_terms_report.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
