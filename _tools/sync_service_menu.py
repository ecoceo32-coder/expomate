#!/usr/bin/env python3
"""기존 페이지의 '서비스' 드롭다운·푸터 서비스 링크를 4개 서비스 최신 목록으로 맞춘다.

- 신규 서비스 4개 디렉터리(follow-up-sales, local-branch, factory-audit, korea-concierge)는
  build_services.py 가 생성하므로 건너뛴다.
사용: python3 _tools/sync_service_menu.py
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVICE_DIRS = {"follow-up-sales", "local-branch", "factory-audit", "korea-concierge", "partner"}
PARTNER_BLURB = "해외 70% · 국내 50% · 현장 대행 파트너 상시 모집"
SERVICES = [
    ("follow-up-sales", "해외 바이어 발굴·영업 대행", "해외 바이어 조사 → 현지어 영업 접촉 → 미팅 주선 → 전시회 후속"),
    ("local-branch", "월 구독형 현지 지사 대행", "해외 거점에서 정기 오프라인 활동 · 월 20시간"),
    ("factory-audit", "해외 공장 실사·제품 소싱 대행", "계약·송금 전 1회성 현장 실재·시설 확인과 조사 보고서"),
    ("korea-concierge", "한국 대리참관·방한 의전", "해외 기업 대상 COEX·KINTEX·BEXCO 대리참관·방한 동행"),
]
SHORT = {
    "follow-up-sales": "해외 바이어 발굴·영업 대행",
    "local-branch": "월 구독형 현지 지사 대행",
    "factory-audit": "해외 공장 실사·제품 소싱 대행",
    "korea-concierge": "한국 대리참관·방한 의전",
}
DROP_RE = re.compile(r'(?P<indent>[ \t]*)<details class="nav-drop">.*?</details>', re.S)
FOOT_RE = re.compile(r'(<div class="footer-links">)(.*?)(</div>)', re.S)
SOFA_RE = re.compile(r'^([ \t]*)<a [^>]*>소개</a>[ \t]*$', re.M)


def dropdown(indent):
    pad = " " * len(indent)
    lines = [f'{indent}<details class="nav-drop">',
             f'{pad}  <summary>서비스</summary>',
             f'{pad}  <div class="nav-drop-menu">']
    for slug, name, blurb in SERVICES:
        lines.append(f'{pad}    <a href="/{slug}/">{name}<small>{blurb}</small></a>')
    lines.append(f'{pad}    <a href="/partner/">파트너 모집<small>{PARTNER_BLURB}</small></a>')
    lines += [f'{pad}  </div>', f'{indent}</details>']
    return "\n".join(lines)


def sync_nav(text):
    m = DROP_RE.search(text)
    if not m:
        return text, False
    indent = m.group("indent")
    new = dropdown(indent)
    if text[m.start():m.end()] == new:
        return text, False
    return text[:m.start()] + new + text[m.end():], True


def sync_footer(text):
    m = FOOT_RE.search(text)
    if not m:
        return text, False
    inner = m.group(2)
    s = SOFA_RE.search(inner)
    if not s:
        return text, False
    indent = s.group(1)
    # 소개 링크 뒤에 이미 있는 서비스 링크(있으면)는 지우고 새로 넣는다
    tail = inner[s.end():]
    for slug in SERVICE_DIRS:
        tail = re.sub(r'\n[ \t]*<a href="/' + re.escape(slug) + r'/"[^>]*>[^<]*</a>', '', tail)
    add = "".join(f'\n{indent}<a href="/{slug}/">{SHORT[slug]}</a>' for slug, _, _ in SERVICES)
    add += f'\n{indent}<a href="/partner/">파트너 모집</a>'
    new_inner = inner[:s.end()] + add + tail
    if new_inner == inner:
        return text, False
    return text[:m.start(2)] + new_inner + text[m.end(2):], True


def main():
    files = sorted(p for p in ROOT.rglob("*.html") if "/shots/" not in str(p))
    n1 = n2 = 0
    for p in files:
        rel = p.relative_to(ROOT)
        if rel.parts and rel.parts[0] in SERVICE_DIRS:
            continue
        text = p.read_text(encoding="utf-8")
        orig = text
        text, a = sync_nav(text)
        text, b = sync_footer(text)
        if text != orig:
            p.write_text(text, encoding="utf-8")
        n1 += a
        n2 += b
        if a or b:
            print(f"{rel}: nav={'+' if a else '-'} footer={'+' if b else '-'}")
    print(f"nav_synced={n1} footer_synced={n2}")


if __name__ == "__main__":
    main()
