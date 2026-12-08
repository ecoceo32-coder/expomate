"""purge_contact.py — 전화번호·카카오톡 문의 제거 (2026-12-08 정주필 님 지시 "메일만")

HTML 페이지·JS·CSS·llms.txt·feed.xml 에서 전화번호와 카카오톡 안내를 지우고
이메일(info@expomate.co.kr)만 남긴다. i18n 사전(_tools/i18n/*.json)은 별도 스크립트에서 처리.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

MAIL = "info@expomate.co.kr"

# ---------------------------------------------------------------- 치환 규칙
LITERAL = [
    # 1) 푸터 사업자 정보: 대표전화 → 이메일
    (' · 대표전화 <span style="white-space:nowrap">02-3445-0599</span>',
     f' · 이메일 <a href="mailto:{MAIL}">{MAIL}</a>'),
    # 2) 푸터 링크: 카카오톡 상담 → 이메일 문의
    ('<a href="https://pf.kakao.com/_xdlvvX" target="_blank" rel="noopener">카카오톡 상담</a>',
     f'<a href="mailto:{MAIL}">이메일 문의</a>'),
    # 3) 개인정보 모달 안내문
    ('<p class="modal-small">개인정보 관련 문의는 카카오톡 상담 채널(pf.kakao.com/_xdlvvX)로 주십시오.</p>',
     f'<p class="modal-small">개인정보 관련 문의는 이메일({MAIL})로 주십시오.</p>'),
    # 4) 본문 문구
    ('카카오톡이나 이메일로', '이메일로'),
    ('카카오톡·이메일로', '이메일로'),
    ('급한 일정은 카카오톡 상담이 빠릅니다.', '급한 일정은 이메일로 먼저 알려 주십시오.'),
    ('급한 일정은 카카오톡 문의가 빠릅니다.', '급한 일정은 이메일로 먼저 알려 주십시오.'),
    # 5) thanks 페이지 버튼
    ('<a class="btn btn-primary" href="https://pf.kakao.com/_xdlvvX" target="_blank" rel="noopener">카카오톡으로 상담하기</a>',
     f'<a class="btn btn-primary" href="mailto:{MAIL}">이메일로 문의하기</a>'),
    ('<a class="btn btn-primary" href="https://pf.kakao.com/_xdlvvX" target="_blank" rel="noopener">카카오톡으로 문의하기</a>',
     f'<a class="btn btn-primary" href="mailto:{MAIL}">이메일로 문의하기</a>'),
]

# 폼 전송 실패 시 대체 링크에서 카카오톡 버튼 줄 삭제
DROP_LINES = [
    '<a class="btn btn-ghost btn-sm" href="https://pf.kakao.com/_xdlvvX" target="_blank" rel="noopener">카카오톡 상담</a>',
    '<a class="btn btn-ghost btn-sm" href="https://pf.kakao.com/_xdlvvX" target="_blank" rel="noopener">카카오톡 문의</a>',
]

# 상담 카드(문의 채널 안내 블록) — 카카오톡 상담/문의 → 이메일 문의
CARD_RE = re.compile(
    r'<a class="kakao-btn" href="https://pf\.kakao\.com/_xdlvvX" target="_blank" rel="noopener">\s*'
    r'<span class="kakao-icon" aria-hidden="true">TALK</span>\s*'
    r'<div><strong>카카오톡 (?:상담|문의)</strong><span>평일 09:00–18:00 · pf\.kakao\.com/_xdlvvX</span></div>\s*'
    r'</a>'
)
CARD_NEW = (
    f'<a class="contact-btn" href="mailto:{MAIL}">\n'
    f'          <span class="contact-icon" aria-hidden="true">MAIL</span>\n'
    f'          <div><strong>이메일 문의</strong><span>{MAIL}</span></div>\n'
    f'        </a>'
)

# 모바일 하단 고정 바의 카카오 아이콘 → 메일 아이콘
MOBILE_RE = re.compile(
    r'<a class="mobile-bar-kakao" href="https://pf\.kakao\.com/_xdlvvX" target="_blank" rel="noopener" aria-label="카카오톡 상담">\s*'
    r'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="[^"]*"/></svg>\s*'
    r'</a>'
)
MOBILE_NEW = (
    f'<a class="mobile-bar-mail" href="mailto:{MAIL}" aria-label="이메일 문의">\n'
    '    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5.5A1.5 1.5 0 0 1 4.5 4h15A1.5 1.5 0 0 1 21 5.5v13a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18.5v-13zm2.3.5 6.7 4.8L18.7 6H5.3zM19 7.9l-6.4 4.6a1 1 0 0 1-1.2 0L5 7.9V18h14V7.9z"/></svg>\n'
    '  </a>'
)

HTML_GLOB = re.compile(r'\.html$')
CANDIDATES = []
for dirpath, dirnames, filenames in os.walk('.'):
    dirnames[:] = [d for d in dirnames if d not in {'.git', 'work', 'shots', 'evidence', 'node_modules'}]
    for fn in filenames:
        if fn.endswith(('.html', '.js', '.css', '.xml', '.txt')) and not fn.startswith('verify'):
            CANDIDATES.append(os.path.join(dirpath, fn))
CANDIDATES = [p for p in CANDIDATES if not p.startswith('./_tools/i18n/strings.txt')]

report = {}
for path in sorted(CANDIDATES):
    text = open(path, encoding='utf-8').read()
    orig = text
    n = 0
    for old, new in LITERAL:
        cnt = text.count(old)
        if cnt:
            text = text.replace(old, new)
            n += cnt
    for line in DROP_LINES:
        # 줄 단위 삭제 (앞 공백 포함)
        pat = re.compile(r'[ \t]*' + re.escape(line) + r'\n')
        text, k = pat.subn('', text)
        n += k
    text, k = CARD_RE.subn(CARD_NEW, text)
    n += k
    text, k = MOBILE_RE.subn(MOBILE_NEW, text)
    n += k
    if text != orig:
        open(path, 'w', encoding='utf-8').write(text)
        report[path] = n

for p, n in report.items():
    print(f'{p}: {n}')
print('files changed:', len(report))
