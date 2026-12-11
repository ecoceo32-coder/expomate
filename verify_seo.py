"""ExpoMate — 정적 SEO/링크/구조 검사 (서버 불필요)."""
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from urllib.parse import urlparse, unquote

from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.abspath(__file__))
PAGES = [
    "index.html",
    "thanks.html",
    "blog/index.html",
    "blog/kdex-2026-top3-companies/index.html",
    "blog/follow-up-after-exhibition/index.html",
    "blog/exhibition-proxy-guide/index.html",
    "blog/ces-2027-remote-scouting/index.html",
    "blog/ces-2027-proxy-visit-cost/index.html",
    "blog/b2b-exhibition-roi-cost/index.html",
    "terms.html",
]
INDEXABLE = PAGES[:1] + PAGES[2:]

results = []


def check(name, ok, detail=""):
    results.append({"check": name, "ok": bool(ok), "detail": str(detail)[:400]})
    print(("PASS " if ok else "FAIL ") + name + (" | " + str(detail)[:200] if detail else ""))


def soup_of(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return BeautifulSoup(f.read(), "lxml")


# ---------- sitemap ----------
sm_path = os.path.join(ROOT, "sitemap.xml")
tree = ET.parse(sm_path)
ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
locs = [u.find("s:loc", ns).text for u in tree.getroot().findall("s:url", ns)]
check("sitemap well-formed", True, f"{len(locs)} urls")
check("sitemap has 16 urls", len(locs) == 16, locs)
expected = {
    "https://expomate.co.kr/": "index.html",
    "https://expomate.co.kr/exhibitions/": "exhibitions/index.html",
    "https://expomate.co.kr/blog/": "blog/index.html",
    "https://expomate.co.kr/blog/kdex-2026-top3-companies/": "blog/kdex-2026-top3-companies/index.html",
    "https://expomate.co.kr/blog/follow-up-after-exhibition/": "blog/follow-up-after-exhibition/index.html",
    "https://expomate.co.kr/blog/ces-2027-korea-booth-map/": "blog/ces-2027-korea-booth-map/index.html",
    "https://expomate.co.kr/blog/ces-2027-korea-exhibitors/": "blog/ces-2027-korea-exhibitors/index.html",
    "https://expomate.co.kr/blog/exhibition-report-template/": "blog/exhibition-report-template/index.html",
    "https://expomate.co.kr/blog/booth-visit-priority/": "blog/booth-visit-priority/index.html",
    "https://expomate.co.kr/blog/ces-2027-proxy-visit-cost/": "blog/ces-2027-proxy-visit-cost/index.html",
    "https://expomate.co.kr/recruit/": "recruit/index.html",
    "https://expomate.co.kr/blog/exhibition-proxy-guide/": "blog/exhibition-proxy-guide/index.html",
    "https://expomate.co.kr/blog/ces-2027-remote-scouting/": "blog/ces-2027-remote-scouting/index.html",
    "https://expomate.co.kr/blog/b2b-exhibition-roi-cost/": "blog/b2b-exhibition-roi-cost/index.html",
    "https://expomate.co.kr/coordinators.html": "coordinators.html",
    "https://expomate.co.kr/terms.html": "terms.html",
}
check("sitemap urls match pages", set(locs) == set(expected), locs)
check("sitemap 대상 파일 존재", all(os.path.exists(os.path.join(ROOT, p)) for p in expected.values()),
      [p for p in expected.values() if not os.path.exists(os.path.join(ROOT, p))])

robots = open(os.path.join(ROOT, "robots.txt"), encoding="utf-8").read()
check("robots allows all + sitemap", "Allow: /" in robots and "sitemap.xml" in robots, robots.replace("\n", " "))

# ---------- per page ----------
for rel in PAGES:
    page = soup_of(rel)
    is_indexable = rel in INDEXABLE
    title = page.title.get_text(strip=True) if page.title else ""
    desc = page.find("meta", attrs={"name": "description"})
    canonical = page.find("link", attrs={"rel": "canonical"})
    og_title = page.find("meta", attrs={"property": "og:title"})
    og_image = page.find("meta", attrs={"property": "og:image"})
    h1s = page.find_all("h1")

    check(f"{rel}: title length", 10 <= len(title) <= 70, f"{len(title)} / {title[:60]}")
    if is_indexable:
        check(f"{rel}: description", bool(desc) and 50 <= len(desc.get("content", "")) <= 200, len(desc.get("content", "")) if desc else 0)
    if is_indexable:
        check(f"{rel}: canonical", bool(canonical) and canonical.get("href", "").startswith("https://expomate.co.kr/"), canonical.get("href") if canonical else None)
        check(f"{rel}: og", bool(og_title) and bool(og_image), f"{bool(og_title)}/{bool(og_image)}")
        check(f"{rel}: single h1", len(h1s) == 1, len(h1s))
    else:
        check(f"{rel}: noindex", bool(page.find("meta", attrs={"name": "robots", "content": re.compile("noindex")})), "thanks")

    # duplicate ids
    ids = [el.get("id") for el in page.find_all(id=True)]
    dups = sorted({i for i in ids if ids.count(i) > 1})
    check(f"{rel}: unique ids", not dups, dups)

    # JSON-LD
    blocks = page.find_all("script", attrs={"type": "application/ld+json"})
    if is_indexable:
        check(f"{rel}: JSON-LD", len(blocks) >= 1, len(blocks))
    for i, b in enumerate(blocks):
        try:
            data = json.loads(b.string)
            types = []
            if "@graph" in data:
                types = [n.get("@type") for n in data["@graph"]]
            else:
                types = [data.get("@type")]
            check(f"{rel}: JSON-LD #{i+1} parses", True, types)
        except Exception as e:
            check(f"{rel}: JSON-LD #{i+1} parses", False, str(e))

    # links (내부 링크는 확장자 없는 디렉터리 URL만 — /index.html 링크는 중복 URL을 만든다)
    broken = []
    html_links = []
    for a in page.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith(("http://", "https://", "mailto:", "tel:")):
            continue
        path = href.split("#")[0].split("?")[0]
        frag = href.partition("#")[2]
        base = os.path.dirname(os.path.join(ROOT, rel))
        if path.endswith("index.html"):
            html_links.append(href)
        if path == "" and frag:
            # 같은 페이지 안의 앵커 (#article-1 등)
            target = os.path.join(ROOT, rel)
        elif path.startswith("/"):
            rel_path = path.lstrip("/")
            target = os.path.normpath(os.path.join(ROOT, rel_path)) if rel_path else ROOT
            if path.endswith("/") or not rel_path:
                target = os.path.join(target, "index.html")
        elif path in ("", "./"):
            target = os.path.join(base, "index.html") if rel.startswith("blog") else os.path.join(ROOT, "index.html")
        elif path.endswith("/"):
            target = os.path.normpath(os.path.join(base, path, "index.html"))
        else:
            target = os.path.normpath(os.path.join(base, path))
        if not os.path.exists(target):
            broken.append(href)
            continue
        if frag and os.path.isfile(target):
            tpage = BeautifulSoup(open(target, encoding="utf-8").read(), "lxml")
            if not tpage.find(id=frag):
                broken.append(href + " (anchor missing)")
    check(f"{rel}: internal links", not broken, broken[:8])
    check(f"{rel}: no index.html links", not html_links, html_links[:5])

# ---------- home specifics ----------
home = soup_of("index.html")
nav_links = [a.get_text(strip=True) for a in home.select("#main-nav a")]
check("home nav order front", nav_links[:8] == ["소개", "CES 2027", "패키지·가격", "전시회 일정", "전시회 정보", "현장 리포트", "FAQ", "블로그"], nav_links)
check("home nav order", nav_links[6:] == ["대리참관 신청"] or nav_links[-1] == "대리참관 신청", nav_links)

faq_items = home.select(".faq-item")
faq_schema = None
for b in home.find_all("script", attrs={"type": "application/ld+json"}):
    data = json.loads(b.string)
    for node in data.get("@graph", []):
        if node.get("@type") == "FAQPage":
            faq_schema = node
check("home visible FAQ = 11", len(faq_items) == 11, len(faq_items))
check("home FAQPage schema = 11", faq_schema and len(faq_schema["mainEntity"]) == 11, len(faq_schema["mainEntity"]) if faq_schema else None)

calc_btns = [b.get("data-package") for b in home.select(".seg-btn")]
check("calculator packages", calc_btns == ["기본", "골드", "프리미엄", "해외"], calc_btns)

# ---------- blog ----------
blog = soup_of("blog/index.html")
cards = blog.select(".post-grid .post-card")
check("blog has 9 post cards", len(cards) == 9, len(cards))
card_links = [c.select_one("h2 a")["href"] for c in cards]
check("blog card links", all(l.endswith("/") for l in card_links), card_links)

for rel, qcount in [
    ("blog/kdex-2026-top3-companies/index.html", 3),
    ("blog/exhibition-proxy-guide/index.html", 3),
    ("blog/ces-2027-remote-scouting/index.html", 3),
    ("blog/ces-2027-proxy-visit-cost/index.html", 5),
    ("blog/b2b-exhibition-roi-cost/index.html", 3),
]:
    page = soup_of(rel)
    graphs = []
    for b in page.find_all("script", attrs={"type": "application/ld+json"}):
        graphs += json.loads(b.string).get("@graph", [])
    types = [g.get("@type") for g in graphs]
    check(f"{rel}: Article schema", "Article" in types, types)
    check(f"{rel}: FAQPage schema", "FAQPage" in types, types)
    fp = [g for g in graphs if g.get("@type") == "FAQPage"][0]
    check(f"{rel}: FAQ count {qcount}", len(fp["mainEntity"]) == qcount, len(fp["mainEntity"]))
    check(f"{rel}: has CTA", bool(page.select_one(".article-cta a")), page.select_one(".article-cta a").get("href") if page.select_one(".article-cta a") else None)
    check(f"{rel}: has table", bool(page.select(".table-wrap table")), len(page.select(".table-wrap table")))

fails = [r for r in results if not r["ok"]]

# ---------- 연락처 정리(2026-12-08): 전화·카카오톡 0건 / 이메일 표기 ----------
import glob

SCAN_EXT = (".html", ".js", ".json", ".xml", ".txt", ".css")
BANNED = ["3445-0599", "3445", "tel:", "pf.kakao.com", "open.kakao.com",
          "카카오톡", "카톡", "대표전화", "전화 문의", "전화 상담",
          "미디어 파트너", "미디어 3사", "통역 협력", "CEO투데이", "AI투데이",
          "블록체인투데이", "글로벌번역"]
skip_dirs = {".git", "work", "shots", "evidence", "tool-results"}
# 배포되는 파일 = git 추적 파일만 대상으로 한다(작업용 임시 파일 제외)
import subprocess

tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
scan_files = [os.path.join(ROOT, p) for p in tracked
              if p.endswith(SCAN_EXT) and os.path.exists(os.path.join(ROOT, p))]

hits = []
for fp in scan_files:
    rel = os.path.relpath(fp, ROOT)
    if os.path.basename(rel).startswith("verify_"):
        continue  # 검사 보고서는 배포 문서가 아니다
    body = open(fp, encoding="utf-8", errors="ignore").read()
    for token in BANNED:
        if token in body:
            hits.append(rel)
            break
check("연락처·상호 정리: 전화·카카오톡·미디어 파트너 상호 0건", not hits, sorted(set(hits)))

ALL_HTML = [p for p in tracked
            if p.endswith(".html") and os.path.exists(os.path.join(ROOT, p))
            and not os.path.basename(p).startswith(("google", "naver"))]
no_mail = []
for rel in ALL_HTML:
    body = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    if "info@expomate.co.kr" not in body:
        no_mail.append(rel)
check("모든 페이지에 이메일 표기", not no_mail, no_mail)

# ---------- 메뉴: 코디·통역 현황(/coordinators.html) ----------
menu_bad = []
for rel in ALL_HTML:
    page = soup_of(rel)
    nav = page.select_one("#main-nav")
    if nav is None:
        continue  # thanks 페이지 등 내비 없는 페이지
    nav_ok = any(a.get_text(strip=True) == "코디·통역 현황" and a.get("href", "").endswith("coordinators.html")
                 for a in nav.find_all("a", href=True))
    foot = page.select_one(".footer-links")
    foot_ok = any(a.get_text(strip=True) == "코디·통역 현황" and a.get("href", "").endswith("coordinators.html")
                  for a in foot.find_all("a", href=True)) if foot else False
    if not (nav_ok and foot_ok):
        menu_bad.append(f"{rel} nav={nav_ok} footer={foot_ok}")
check("모든 페이지 내비·푸터에 '코디·통역 현황' 1개", not menu_bad, menu_bad)
check("모든 페이지 이메일 문의 링크", all(
    "mailto:info@expomate.co.kr" in open(os.path.join(ROOT, rel), encoding="utf-8").read() for rel in ALL_HTML), "")

# ---------- coordinators.html 색인 허용 ----------
coord = soup_of("coordinators.html")
robots_meta = coord.find("meta", attrs={"name": "robots"})
canon = coord.find("link", attrs={"rel": "canonical"})
check("coordinators robots noindex 제거", robots_meta is None or "noindex" not in (robots_meta.get("content") or ""),
      robots_meta.get("content") if robots_meta else "none")
check("coordinators canonical", canon is not None and canon.get("href") == "https://expomate.co.kr/coordinators.html",
      canon.get("href") if canon else None)
check("coordinators 사이트맵 포함", "https://expomate.co.kr/coordinators.html" in locs, len(locs))

# ---------- 이용약관(terms.html) ----------
terms_path = os.path.join(ROOT, "terms.html")
raw_terms = open(terms_path, encoding="utf-8").read()
terms = soup_of("terms.html")
heads = [h.get_text(" ", strip=True) for h in terms.select("article.legal-article h2")]
clauses = [h for h in heads if re.match(r"제\d+조", h)]
nums = [int(re.match(r"제(\d+)조", h).group(1)) for h in clauses]
check("terms 조문 14개 렌더", nums == list(range(1, 15)), heads)
check("terms 부칙 렌더", "부칙" in heads, heads[-1] if heads else "")
toc = terms.select("nav.legal-toc a")
toc_targets = [a["href"].lstrip("#") for a in toc]
check("terms 목차 15개·앵커 대상 존재",
      len(toc) == 15 and all(terms.find(id=t) is not None for t in toc_targets), toc_targets)
biz_el = terms.select_one(".legal-biz")
biz = biz_el.get_text(" ", strip=True) if biz_el else ""
for token in ["글로벌씨엔에스", "정주필", "211-08-02448", "제2012-서울서초-1425호",
              "서울특별시 서초구 강남대로 365, 1709호 (서초동, 도씨에빛1차)", "info@expomate.co.kr"]:
    check(f"terms 사업자 정보: {token[:16]}", token in biz, biz[:100])
check("terms text 에 이메일", "info@expomate.co.kr" in terms.get_text(" "), "")
bad_tokens = [t for t in ["tel:", "카카오톡", "카톡", "3445-0599", "3445", "대표전화"] if t in raw_terms]
check("terms 전화·카톡·옛 번호 0건", not bad_tokens, bad_tokens)
canon_terms = terms.find("link", attrs={"rel": "canonical"})
check("terms canonical", canon_terms is not None and canon_terms.get("href") == "https://expomate.co.kr/terms.html",
      canon_terms.get("href") if canon_terms else None)
og_url_terms = terms.find("meta", attrs={"property": "og:url"})
check("terms og:url", og_url_terms is not None and og_url_terms.get("content") == "https://expomate.co.kr/terms.html",
      og_url_terms.get("content") if og_url_terms else None)
robots_terms = terms.find("meta", attrs={"name": "robots"})
check("terms 색인 허용", robots_terms is not None and "noindex" not in (robots_terms.get("content") or ""),
      robots_terms.get("content") if robots_terms else None)
t8 = terms.find(id="article-8").get_text(" ", strip=True) if terms.find(id="article-8") else ""
check("terms 제8조 환불 구간(7일/30%/50%/당일/전액)",
      all(t in t8 for t in ["7일 전까지", "30%", "50%", "당일", "전액 환불"]), t8[:80])
check("terms 사이트맵 포함", "https://expomate.co.kr/terms.html" in locs, len(locs))

# ---------- 전 페이지 푸터에 '이용약관' 링크 ----------
no_terms = []
for rel in ALL_HTML:
    page = soup_of(rel)
    foot = page.select(".footer-legal a") + page.select(".footer-links a")
    if not any(a.get_text(strip=True) == "이용약관" and (a.get("href") or "").endswith("/terms.html") for a in foot):
        no_terms.append(rel)
check("모든 페이지 푸터에 '이용약관' 링크", not no_terms, no_terms)

fails = [r for r in results if not r["ok"]]
print(f"\n{len(results) - len(fails)}/{len(results)} passed")
with open(os.path.join(ROOT, "verify_seo_report.json"), "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=1)
sys.exit(0 if not fails else 1)
