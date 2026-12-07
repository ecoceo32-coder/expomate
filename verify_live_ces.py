import json, os
os.environ["LD_LIBRARY_PATH"] = "/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

URL = "https://expomate.co.kr/blog/ces-2027-proxy-visit-cost/"
OUT = "work/expomate/shots"
os.makedirs(OUT, exist_ok=True)
res = []
def check(n, ok, d=""):
    res.append({"check": n, "ok": bool(ok), "detail": str(d)[:300]})
    print(("PASS " if ok else "FAIL ") + n + (" | " + str(d)[:200] if d else ""))

with sync_playwright() as p:
    b = p.chromium.launch(args=["--hide-scrollbars"])
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
    pg = ctx.new_page()
    cons, failed = [], []
    pg.on("console", lambda m: cons.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
    pg.on("response", lambda r: failed.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    pg.goto(URL, wait_until="load", timeout=60000)
    pg.wait_for_timeout(1200)
    st = pg.evaluate("""() => ({
      title: document.title,
      h1: document.querySelector('h1').innerText.replace(/\\s+/g,' '),
      canonical: document.querySelector('link[rel=canonical]').href,
      ld: Array.from(document.querySelectorAll('script[type="application/ld+json"]')).map(s => { try { return JSON.parse(s.textContent)['@graph'].map(g=>g['@type']); } catch(e){ return 'PARSE_ERROR'; } }),
      h2s: Array.from(document.querySelectorAll('.article-body h2')).map(h => h.innerText.trim()),
      tables: document.querySelectorAll('.table-wrap table').length,
      ctas: Array.from(document.querySelectorAll('.article-cta a, .callout a')).map(a => a.getAttribute('href')),
      toc: document.querySelectorAll('.aside-card ol a').length,
      emoji: Array.from(document.querySelector('.article-body').innerText).some(ch => { const c = ch.codePointAt(0); return (c>=0x1F300&&c<=0x1FAFF)||(c>=0x2600&&c<=0x27BF)||(c>=0x2B00&&c<=0x2BFF)||c===0xFE0F; }),
      imgsBad: Array.from(document.images).filter(i => !i.complete || i.naturalWidth === 0).length,
      width: [document.documentElement.scrollWidth, document.documentElement.clientWidth]
    })""")
    check("title", "CES 2027 대리참관 비용" in st["title"], st["title"])
    check("h1", "라이트 150만·스탠다드 200만" in st["h1"], st["h1"])
    check("canonical", st["canonical"] == URL, st["canonical"])
    check("json-ld types", st["ld"] == [["Article", "FAQPage", "BreadcrumbList"]], st["ld"])
    check("h2 count(본문 7장 + 요약·FAQ·CTA·관련)", len(st["h2s"]) == 11, st["h2s"])
    check("tables 3", st["tables"] == 3, st["tables"])
    check("CTA links", st["ctas"] == ["../../index.html#ces", "../../index.html#ces"], st["ctas"])
    check("toc links", st["toc"] == 8, st["toc"])
    check("no emoji in body", not st["emoji"], st["emoji"])
    check("images loaded", st["imgsBad"] == 0, st["imgsBad"])
    check("desktop no h-overflow", st["width"][0] <= st["width"][1] + 1, st["width"])
    check("console clean", not cons, cons[:5])
    check("no 4xx/5xx responses", not failed, failed[:5])

    # internal links resolve
    links = pg.evaluate("""() => Array.from(new Set(Array.from(document.querySelectorAll('a[href]')).map(a => a.href))).filter(h => h.startsWith('https://expomate.co.kr'))""")
    bad = []
    for l in links:
        r = ctx.request.get(l, timeout=30000)
        if r.status >= 400:
            bad.append(f"{r.status} {l}")
    check("internal links 200", not bad, bad)
    print("checked links:", len(links))

    # 폭 전체 스크린샷 (데스크톱)
    pg.screenshot(path=f"{OUT}/ces-cost-desktop-top.png")
    pg.evaluate("document.querySelector('.article-cta').scrollIntoView()")
    pg.wait_for_timeout(400)
    pg.screenshot(path=f"{OUT}/ces-cost-desktop-bottom.png")

    # 다른 글 상호 링크 확인
    pg.goto("https://expomate.co.kr/blog/ces-2027-remote-scouting/", wait_until="load", timeout=60000)
    pg.wait_for_timeout(600)
    ok = pg.evaluate("""() => ({callout: !!document.querySelector('.callout a[href="../ces-2027-proxy-visit-cost/"]'), related: !!document.querySelector('.related a[href="../ces-2027-proxy-visit-cost/"]')})""")
    check("기존 CES 글 → 새 글 링크", ok["callout"] and ok["related"], ok)

    bm = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    bmp = bm.new_page()
    mcons, mfail = [], []
    bmp.on("console", lambda m: mcons.append(f"{m.type}: {m.text}") if m.type == "error" else None)
    bmp.on("response", lambda r: mfail.append(f"{r.status} {r.url}") if r.status >= 400 else None)
    bmp.goto(URL, wait_until="load", timeout=60000)
    bmp.wait_for_timeout(1200)
    m = bmp.evaluate("""() => ({
      w: [document.documentElement.scrollWidth, document.documentElement.clientWidth],
      toc: getComputedStyle(document.querySelector('.article-aside')).display,
      h1: getComputedStyle(document.querySelector('h1')).fontSize,
      tableOverflow: Array.from(document.querySelectorAll('.table-wrap')).every(t => t.scrollWidth >= t.clientWidth),
      bar: !!document.querySelector('.mobile-bar a.btn')
    })""")
    check("mobile no h-overflow", m["w"][0] <= m["w"][1] + 1, m)
    check("mobile aside single column", m["toc"] == "grid", m["toc"])
    check("mobile table scrolls in box", m["tableOverflow"], m["tableOverflow"])
    check("mobile CTA bar", m["bar"], m["bar"])
    check("mobile console clean", not mcons, mcons[:5])
    check("mobile no 4xx/5xx", not mfail, mfail[:5])
    bmp.screenshot(path=f"{OUT}/ces-cost-mobile-top.png")
    bmp.evaluate("window.scrollTo(0, document.querySelector('#packages').offsetTop - 60)")
    bmp.wait_for_timeout(400)
    bmp.screenshot(path=f"{OUT}/ces-cost-mobile-packages.png")
    b.close()

json.dump(res, open("work/expomate/verify_live_report.json", "w"), ensure_ascii=False, indent=1)
fails = [r for r in res if not r["ok"]]
print(f"\n{len(res)-len(fails)}/{len(res)} passed")
