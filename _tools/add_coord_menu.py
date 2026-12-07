"""add_coord_menu.py — 메뉴·푸터에 '코디·통역 현황'(/coordinators.html) 항목 추가 (2026-12-08 지시)

- 각 페이지 main-nav(모바일 햄버거 메뉴 포함)와 푸터 링크 목록에서 `코디·통역 지원` 바로 다음 줄에 추가
- 페이지 깊이에 맞는 상대 경로 사용
- coordinators.html 자신의 내비 항목에는 aria-current="page"
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

PAGES = [
    "index.html",
    "recruit/index.html",
    "coordinators.html",
    "exhibitions/index.html",
    "blog/index.html",
    "blog/b2b-exhibition-roi-cost/index.html",
    "blog/booth-visit-priority/index.html",
    "blog/ces-2027-proxy-visit-cost/index.html",
    "blog/ces-2027-remote-scouting/index.html",
    "blog/exhibition-proxy-guide/index.html",
]

NAV_PAT = re.compile(r'^(\s*)<a href="((?:\.\./)*)recruit/">코디·통역 지원</a>$')

total = 0
for path in PAGES:
    lines = open(path, encoding="utf-8").read().split("\n")
    out = []
    added = 0
    for i, line in enumerate(lines):
        out.append(line)
        m = NAV_PAT.match(line)
        if m:
            indent, prefix = m.group(1), m.group(2)
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            is_nav = "nav-cta-mobile" in nxt
            cur = ' aria-current="page"' if (is_nav and path == "coordinators.html") else ""
            out.append(f'{indent}<a href="{prefix}coordinators.html"{cur}>코디·통역 현황</a>')
            added += 1
            continue
        # recruit/index.html: 지원 페이지 자신은 href="./"
        m2 = re.match(r'^(\s*)<a href="\./"((?: aria-current="page")?)>코디·통역 지원</a>$', line)
        if m2:
            indent = m2.group(1)
            out.append(f'{indent}<a href="../coordinators.html">코디·통역 현황</a>')
            added += 1
    if added:
        open(path, "w", encoding="utf-8").write("\n".join(out))
        print(path, "added", added)
        total += added
print("total", total)
