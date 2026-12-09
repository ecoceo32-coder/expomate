#!/usr/bin/env python3
"""글로벌번역·아포스티유코리아 배너를 홈과 블로그 글에 삽입한다.

- 홈(index.html): </main> 앞, 푸터 바로 위 섹션
- 블로그 글(blog/*/index.html): <div class="related"> 앞 (본문 마지막·다음 글 링크 근처)
- 이미 들어 있으면(data-svc-banner) 건너뛴다. 관리자·신청·모집 페이지는 건드리지 않는다.
- CSS 파일 캐시 무효화를 위해 style.css?v= 값을 함께 올린다.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSS_VERSION_OLD = "style.css?v=20261209c"
CSS_VERSION_NEW = "style.css?v=20261210a"

CARDS = """        <a class="svc-card svc-card--trans" href="https://www.globaltrans.co.kr" target="_blank" rel="noopener noreferrer" aria-label="글로벌번역 - 해외 서류 번역·공증 (새 창)">
          <span class="svc-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3c2.6 2.7 2.6 15.3 0 18"/><path d="M12 21c-2.6-2.7-2.6-15.3 0-18"/></svg>
          </span>
          <span class="svc-body">
            <span class="svc-tag">번역·번역공증</span>
            <span class="svc-title">해외 서류 번역·공증, 글로벌번역</span>
            <span class="svc-desc">영어·중국어·일본어 등 40개 언어 번역·번역공증. 아포스티유까지 한 창구에서 처리합니다.</span>
            <span class="svc-go">globaltrans.co.kr<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17 17 7"/><path d="M9 7h8v8"/></svg></span>
          </span>
        </a>
        <a class="svc-card svc-card--apostille" href="https://apostille.co.kr" target="_blank" rel="noopener noreferrer" aria-label="아포스티유코리아 - 해외 제출 서류 아포스티유 대행 (새 창)">
          <span class="svc-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/><path d="M8.5 14.5l2.3 2.3 4.2-4.2"/></svg>
          </span>
          <span class="svc-body">
            <span class="svc-tag">아포스티유 대행</span>
            <span class="svc-title">아포스티유, 어디서 받으시나요?</span>
            <span class="svc-desc">해외 제출 서류 아포스티유를 대행합니다. 온라인으로 신청하고 진행 상황을 확인하세요.</span>
            <span class="svc-go">apostille.co.kr<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 17 17 7"/><path d="M9 7h8v8"/></svg></span>
          </span>
        </a>
"""

HOME_BLOCK = """  <!-- 함께 보면 좋은 서비스: 글로벌번역 · 아포스티유코리아 -->
  <section class="svc-section" id="services" data-svc-banner aria-labelledby="svc-title">
    <div class="container">
      <div class="svc-head">
        <p class="eyebrow">함께 보면 좋은 서비스</p>
        <h2 id="svc-title">해외 바이어·주최 측에 낼 서류, 번역·공증과 아포스티유까지</h2>
        <p>전시회 준비에 필요한 서류를 아래 두 서비스에서 처리하실 수 있습니다.</p>
      </div>
      <div class="svc-grid">
%s      </div>
      <p class="svc-note">각 서비스의 상담과 접수는 해당 사이트에서 진행됩니다.</p>
    </div>
  </section>
""" % CARDS

BLOG_BLOCK = """          <div class="svc-inline" data-svc-banner aria-labelledby="svc-blog-title">
            <p class="svc-inline-eyebrow" id="svc-blog-title">함께 보면 좋은 서비스</p>
            <p class="svc-inline-desc">해외 바이어·주최 측에 낼 서류가 있다면, 번역·공증과 아포스티유를 아래 서비스에서 처리할 수 있습니다.</p>
            <div class="svc-grid">
%s            </div>
          </div>

""" % CARDS


def write(path, html):
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)


def bump_css(html):
    return html.replace(CSS_VERSION_OLD, CSS_VERSION_NEW)


def main():
    changed = []

    home = os.path.join(ROOT, "index.html")
    html = open(home, encoding="utf-8").read()
    if "data-svc-banner" in html:
        print("skip home: already present")
    else:
        marker = "</main>"
        if marker not in html:
            sys.exit("home: </main> not found")
        html = html.replace(marker, HOME_BLOCK + marker, 1)
        html = bump_css(html)
        write(home, html)
        changed.append(home)

    for post in sorted(glob.glob(os.path.join(ROOT, "blog", "*", "index.html"))):
        html = open(post, encoding="utf-8").read()
        if "data-svc-banner" in html:
            print("skip", os.path.relpath(post, ROOT))
            continue
        marker = '<div class="related">'
        if marker not in html:
            print("skip (no related block):", os.path.relpath(post, ROOT))
            continue
        html = html.replace(marker, BLOG_BLOCK + marker, 1)
        html = bump_css(html)
        write(post, html)
        changed.append(post)

    for path in changed:
        print("updated", os.path.relpath(path, ROOT))
    print("total", len(changed))


if __name__ == "__main__":
    main()
