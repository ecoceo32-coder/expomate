#!/usr/bin/env python3
"""엑스포메이트 인력 게시판(coordinators.html) 빌드 스크립트.

data/coordinators.json 을 읽어 정적 HTML(coordinators.html)을 만든다.
JS 가 없어도 표가 그대로 보이고, JS 가 있으면 같은 데이터로 다시 그린다.

검증:
- 이름 마스킹(성 1자 + **)
- 연락처·이메일·URL·SNS 핸들 0건
- 이모지 0건
- role 값은 코디 / 통역 / 코디·통역 / 미구분 중 하나(선택, 미구분은 배지 없음)
- 경력내용 길이 경고

사용:
    python3 _tools/build_coordinators.py
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_network  # noqa: E402  (같은 _tools 폴더의 국가 집계·세계 지도 섹션 생성기)

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "coordinators.json"
OUT = ROOT / "coordinators.html"

MASK_RE = re.compile(r"^[가-힣A-Za-z]\*\*$")
ROLE_DISPLAY = ("코디", "통역", "코디·통역")
# 시트·자동화에서 쓰는 허용값. '미구분'은 받아 두되 배지는 달지 않는다.
ROLE_ALLOWED = ROLE_DISPLAY + ("미구분",)
BAD_PATTERNS = [
    (re.compile(r"\d{2,4}-\d{3,4}-\d{4}"), "전화번호"),
    (re.compile(r"0\d{1,2}[-.\s]?\d{3,4}[-.\s]?\d{4}"), "전화번호"),
    (re.compile(r"\(\d{3}\)\s*\d{3}-\d{4}"), "전화번호"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "이메일"),
    (re.compile(r"https?://|www\.", re.I), "URL"),
    (re.compile(r"(카톡|카카오|인스타|텔레그램|@[A-Za-z0-9_]{3,})"), "SNS"),
    (re.compile(r"\d{4}\s*년생|\d{2}\s*세|남성|여성|남자|여자"), "개인 신상"),
]
EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\u2b00-\u2bff\ufe0f]"
)

GROUPS = [
    ("domestic", "국내 인력", "코엑스·킨텍스 등 국내 전시회 현장에서 부스 방문·통역·상담을 맡을 수 있는 인력입니다."),
    ("us", "미주 현지 인력", "CES 2027을 비롯한 미주 전시회 현장에서 통역·바이어 상담·참관을 맡을 수 있는 현지 인력입니다."),
]


def esc(text: str) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def validate(people):
    problems = []
    warnings = []
    for p in people:
        name = p.get("name", "")
        if not MASK_RE.match(name):
            problems.append(f"마스킹 위반: {name!r} (성 1자 + ** 형식이어야 함)")
        if p.get("group") not in ("domestic", "us"):
            problems.append(f"group 오류: {name} -> {p.get('group')!r}")
        role = p.get("role")
        if role not in (None, "") and role not in ROLE_ALLOWED:
            problems.append(f"role 오류: {name} -> {role!r} (허용: {', '.join(ROLE_ALLOWED)})")
        blob = " ".join(str(p.get(k, "")) for k in ("name", "role", "region", "years", "career"))
        for rx, label in BAD_PATTERNS:
            m = rx.search(blob)
            if m:
                problems.append(f"{label} 노출: {name} -> {m.group(0)!r}")
        if EMOJI_RE.search(blob):
            problems.append(f"이모지: {name}")
        n = len(p.get("career", ""))
        if n > 110:
            warnings.append(f"경력내용 길이 {n}자(권장 60~100): {name}")
        elif n < 40:
            warnings.append(f"경력내용 길이 {n}자(원자료 부족): {name}")
    names = [p["name"] for p in people]
    if len(names) != len(set(names + [p["career"] for p in people])):
        pass
    return problems, warnings


def role_badge(p):
    role = p.get("role")
    if role not in ROLE_DISPLAY:
        return ""
    return f'<span class="role-badge">{esc(role)}</span>'


def row_html(p):
    code = build_network.country_code(p.get("region", ""))
    attr = f' data-country="{code}"' if code else ""
    return (
        f"        <tr{attr}>\n"
        f'          <td class="c-name" data-label="이름"><span class="c-name-text">{esc(p["name"])}</span>{role_badge(p)}</td>\n'
        f'          <td data-label="지역">{esc(p["region"])}</td>\n'
        f'          <td class="c-years" data-label="경력연수">{esc(p["years"])}</td>\n'
        f'          <td class="c-career" data-label="경력내용">{esc(p["career"])}</td>\n'
        "        </tr>\n"
    )


def render(data):
    people = data["people"]
    counts = {g: sum(1 for p in people if p["group"] == g) for g, _, _ in GROUPS}
    total = len(people)

    stats = (
        f'<li><strong data-count="domestic">{counts["domestic"]}</strong><span>국내 인력</span></li>'
        f'<li><strong data-count="us">{counts["us"]}</strong><span>미주 현지 인력</span></li>'
        f'<li><strong data-count="total">{total}</strong><span>등록 인원</span></li>'
    )

    sections = []
    for gid, title, desc in GROUPS:
        rows = "".join(row_html(p) for p in people if p["group"] == gid)
        sections.append(
            f'''  <section class="coord-section" id="{gid}">
    <div class="container">
      <h2>{title} <span class="coord-count" data-count-label="{gid}">{counts[gid]}명</span><span class="coord-count-sub" data-count-sub="{gid}"></span></h2>
      <p class="coord-desc">{desc}</p>
      <div class="coord-table-wrap">
        <table class="coord-table" data-group="{gid}">
          <caption class="visually-hidden">엑스포메이트 {title} 현황</caption>
          <thead>
            <tr>
              <th scope="col" class="c-name">이름</th>
              <th scope="col">지역</th>
              <th scope="col" class="c-years">경력연수</th>
              <th scope="col" class="c-career">경력내용</th>
            </tr>
          </thead>
          <tbody>
{rows}          </tbody>
        </table>
      </div>
    </div>
  </section>'''
        )

    return TEMPLATE.format(stats=stats, sections="\n\n".join(sections), updated=esc(data.get("updated", "")), network=NETWORK_PLACEHOLDER, filterbar=FILTER_BAR)


TEMPLATE = """<!DOCTYPE html>
<html lang="ko">
<head>
<!-- Google tag (gtag.js) GA4 -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-H2X9TV93GW"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', 'G-H2X9TV93GW');
</script>

<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>엑스포메이트 코디·통역 인력 현황 | 국내·미주 현지 인력</title>
<meta name="description" content="CES를 비롯한 국제 전시회에서 활동하는 엑스포메이트 코디·통역 인력 현황입니다. 국내 인력과 미주 현지 인력을 지역·경력연수·경력내용으로 정리했습니다. 배정·섭외 문의는 상담 폼으로 주세요.">
<meta name="author" content="글로벌씨엔에스">
<link rel="canonical" href="https://expomate.co.kr/coordinators.html">
<meta property="og:type" content="website">
<meta property="og:site_name" content="엑스포메이트 ExpoMate">
<meta property="og:title" content="엑스포메이트 코디·통역 인력 현황">
<meta property="og:description" content="국내 코디·통역 인력과 미주 현지 인력의 지역·경력연수·경력내용 현황.">
<meta property="og:url" content="https://expomate.co.kr/coordinators.html">
<meta property="og:locale" content="ko_KR">
<meta name="theme-color" content="#ffffff">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="assets/css/style.css?v=20261231b">
<link rel="stylesheet" href="assets/css/coordinators.css?v=20261226b">
<link rel="stylesheet" href="assets/css/network.css?v=20261226b">
</head>
<body id="top">

<header class="site-header" id="header">
  <div class="container header-inner">
    <a class="brand" href="/" aria-label="엑스포메이트 EXPOMATE 홈">
      <img class="brand-logo" src="assets/cns_expomate.png" alt="CNS | EXPOMATE" width="1260" height="380" decoding="async">
      <span class="brand-tag" aria-hidden="true">엑스포메이트 · 전시회 대리참관 서비스</span>
    </a>
    <nav class="main-nav" id="main-nav" aria-label="주 메뉴">
      <a href="/#about">소개</a>
      <details class="nav-drop">
        <summary>서비스</summary>
        <div class="nav-drop-menu">
          <a href="/follow-up-sales/">해외 바이어 발굴·영업 대행<small>바이어 DB 조사 → 현지어 영업 접촉 → 미팅 주선 → 전시회 후속</small></a>
          <a href="/local-branch/">월 구독형 현지 지사 대행<small>이미 확보한 해외 거점에서 정기 오프라인 활동 · 월 20시간</small></a>
          <a href="/factory-audit/">해외 공장 실사·제품 소싱 대행<small>계약·송금 전 1회성 현장 실재·시설 확인과 조사 보고서</small></a>
          <a href="/korea-concierge/">한국 대리참관·방한 의전<small>해외 기업 대상 COEX·KINTEX·BEXCO 대리참관·방한 동행</small></a>
        </div>
      </details>
      <a href="/#pricing">패키지·가격</a>
      <a href="/#schedule">전시회 일정</a>
      <a href="exhibitions/">전시회 정보</a>
      <a href="/#reports">현장 리포트</a>
      <a href="/#faq">FAQ</a>
      <a href="blog/">블로그</a>
      <a href="recruit/">코디·통역 지원</a>
      <a href="coordinators.html" aria-current="page">코디·통역 현황</a>
      <a class="btn btn-primary btn-sm nav-cta-mobile" href="/#apply">대리참관 신청</a>
    </nav>
    <a class="btn btn-primary btn-sm header-cta" href="/#apply">대리참관 신청</a>
    <button class="nav-toggle" id="nav-toggle" aria-label="메뉴 열기" aria-expanded="false" aria-controls="main-nav">
      <span></span><span></span><span></span>
    </button>
  </div>
</header>

<main>
  <section class="coord-hero">
    <div class="container">
      <p class="eyebrow"><span class="dot"></span> 인력 현황</p>
      <h1>엑스포메이트 <span class="hl">코디·통역 인력</span> 현황</h1>
      <p class="coord-lead">CES를 비롯한 국제 전시회에서 활동하는 코디·통역 인력 현황입니다. 국내 인력과 미주 현지 인력으로 나눠 지역·경력연수·경력내용을 정리했습니다. 배정·섭외 문의는 상담 폼으로 주시면 가능한 인력과 일정을 확인해 회신드립니다.</p>
      <ul class="coord-stats">{stats}</ul>
      <p class="coord-updated">기준일 {updated} · 이름은 개인정보 보호를 위해 성만 표기했습니다. 지원 희망 분야가 확인된 인력은 이름 아래에 표기했습니다.</p>
    </div>
  </section>

{network}

{filterbar}

{sections}

  <section class="coord-cta">
    <div class="container">
      <h2>배정·섭외 문의</h2>
      <p>전시회와 기간, 필요한 언어와 역할을 알려 주시면 해당 지역 인력의 가능 일정을 확인해 드립니다.</p>
      <a class="btn btn-primary btn-lg" href="/#apply">상담 폼으로 문의하기</a>
    </div>
  </section>
</main>

<footer class="site-footer">
  <div class="container footer-inner">
    <div class="footer-brand">
      <span class="brand">
        <img class="brand-logo" src="assets/cns_expomate.png" alt="CNS | EXPOMATE" width="1260" height="380" decoding="async">
        <span class="brand-tag" aria-hidden="true">엑스포메이트 · 전시회 대리참관 서비스</span>
      </span>
      <p class="footer-blurb">바쁜 대표님 대신, 전시장을 뜁니다</p>
    </div>
    <div class="footer-info">
      <p>운영 글로벌씨엔에스 · 대표 정주필 · 사업자등록번호 211-08-02448 · 통신판매업신고 제 2012-서울서초-1425호</p>
      <p>서울시 서초구 강남대로 365, 1709호 (서초동, 도씨에빛1차) · 이메일 <a href="mailto:info@expomate.co.kr">info@expomate.co.kr</a></p>
    </div>
    <div class="footer-links">
      <a href="/#about">소개</a>
      <a href="/follow-up-sales/">해외 바이어 발굴·영업 대행</a>
      <a href="/local-branch/">월 구독형 현지 지사 대행</a>
      <a href="/factory-audit/">해외 공장 실사·제품 소싱 대행</a>
      <a href="/korea-concierge/">한국 대리참관·방한 의전</a>
      <a href="/#pricing">패키지·가격</a>
      <a href="/#schedule">전시회 일정</a>
      <a href="/#reports">현장 리포트</a>
      <a href="/#faq">FAQ</a>
      <a href="blog/">블로그</a>
      <a href="recruit/">코디·통역 지원</a>
      <a href="coordinators.html">코디·통역 현황</a>
      <a href="mailto:info@expomate.co.kr">이메일 문의</a>
    </div>
  </div>
  <div class="container footer-bottom">
    <p>© <span id="year">2026</span> EXPOMATE. All rights reserved.</p>
    <p class="footer-legal"><a class="link-btn" href="/terms.html">이용약관</a></p>
  </div>
</footer>

<script src="assets/vendor/d3-array.min.js?v=20261226b" defer></script>
<script src="assets/vendor/d3-geo.min.js?v=20261226b" defer></script>
<script src="assets/vendor/topojson-client.min.js?v=20261226b" defer></script>
<script src="assets/js/network.js?v=20261226b" defer></script>
<script src="assets/js/main.js?v=20261231b" defer></script>
<script src="assets/js/coordinators.js?v=20261226b" defer></script>
</body>
</html>
"""

NETWORK_PLACEHOLDER = "<!-- NETWORK_SECTION -->"

FILTER_BAR = """  <div class="coord-filter" id="coord-filter" data-coord-filter hidden>
    <div class="container">
      <div class="coord-filter-inner">
        <span class="coord-filter-label">선택한 지역</span>
        <img class="coord-filter-flag" data-filter-flag src="assets/flags/kr.svg" alt="" width="28" height="20">
        <strong class="coord-filter-name" data-filter-name></strong>
        <span class="coord-filter-count" data-filter-count></span>
        <a class="coord-filter-map" href="#network">지도로 돌아가기</a>
        <button type="button" class="coord-filter-clear" data-filter-clear>전체 보기</button>
      </div>
    </div>
  </div>"""


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    problems, warnings = validate(data["people"])
    for w in warnings:
        print("WARN " + w)
    if problems:
        for p in problems:
            print("FAIL " + p)
        print(f"\n{len(problems)} 문제 — HTML을 만들지 않았습니다.")
        return 1

    net = build_network.build(data)
    build_network.write_json(net)
    section = build_network.section_html(net, "filter")
    html = render(data).replace(NETWORK_PLACEHOLDER, section.rstrip("\n"))
    OUT.write_text(html, encoding="utf-8")
    build_network.inject_index(net)

    counts = {g: sum(1 for p in data["people"] if p["group"] == g) for g, _, _ in GROUPS}
    print(f"OK coordinators.html 생성: 국내 {counts['domestic']}명 · 미주 {counts['us']}명 · 합계 {len(data['people'])}명")
    print(f"OK data/network.json 갱신: {net['countryCount']}개국 · {net['cityCount']}개 지역")
    return 0


if __name__ == "__main__":
    sys.exit(main())
