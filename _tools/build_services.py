#!/usr/bin/env python3
"""엑스포메이트 신규 서비스 랜딩 4종 빌드 스크립트.

- follow-up-sales/index.html   : 해외 바이어 발굴·영업 대행 (바이어 DB 조사 → 현지어 접촉 → 미팅 주선 → 전시회 후속)
- local-branch/index.html      : 월 구독형 현지 지사 대행 (거점 인력 월 20시간 · 오프라인 실행·기존 거래처 관리)
- factory-audit/index.html     : 해외 공장 실사·제품 소싱 대행 (계약·송금 전 1회성 현장 확인·조사 보고서)
- korea-concierge/index.html   : 해외기업 한국 대리참관·방한 의전 (한·영)

공통 헤더/푸터/문의 폼/모달을 같은 템플릿으로 생성한다.
사용:  python3 _tools/build_services.py
"""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://expomate.co.kr"
VER = "20261231b"

GA = """<!-- Google tag (gtag.js) GA4 -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-X2X9TV93GW"></script>"""

# 실제 GA ID
GA = """<!-- Google tag (gtag.js) GA4 -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-H2X9TV93GW"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-H2X9TV93GW');
</script>"""

# (slug, 메뉴 짧은 이름, 정식 서비스명, 요금 요약, 메뉴 설명, 모바일바 요금)
SERVICES = [
    ("follow-up-sales", "해외 바이어 발굴·영업 대행", "해외 바이어 발굴·영업 대행", "100만 원부터",
     "해외 바이어 조사 → 현지어 영업 접촉 → 미팅 주선 → 전시회 후속", "1건 100만 원부터"),
    ("local-branch", "월 구독형 현지 지사 대행", "월 구독형 현지 지사 대행", "월 120만 원",
     "해외 거점에서 정기 오프라인 활동 · 월 20시간", "월 120만 원"),
    ("factory-audit", "해외 공장 실사·제품 소싱 대행", "해외 공장 실사·제품 소싱 대행", "건당 150만~500만 원",
     "계약·송금 전 1회성 현장 실재·시설 확인과 조사 보고서", "건당 150만 원부터"),
    ("korea-concierge", "한국 대리참관·방한 의전", "해외기업 한국 대리참관·방한 의전", "일 70만~100만 원",
     "해외 기업 대상 COEX·KINTEX·BEXCO 대리참관·방한 동행", "일 70만~100만 원"),
]


def esc(s):
    return html.escape(s, quote=True)


def ld_json(obj):
    return '<script type="application/ld+json">\n' + json.dumps(obj, ensure_ascii=False, indent=2) + "\n</script>"


def head(title, desc, keywords, path, og_image, og_title, extra_head=""):
    url = BASE + path
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
{GA}

<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="keywords" content="{esc(keywords)}">
<meta name="author" content="글로벌씨엔에스">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="canonical" href="{url}">
<link rel="alternate" type="application/rss+xml" title="엑스포메이트 블로그 RSS" href="{BASE}/feed.xml">
<meta property="og:type" content="website">
<meta property="og:site_name" content="엑스포메이트 ExpoMate">
<meta property="og:title" content="{esc(og_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}{og_image}">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(og_title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="theme-color" content="#ffffff">
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="../assets/css/style.css?v={VER}">
<link rel="stylesheet" href="../assets/css/services.css?v={VER}">
{extra_head}
</head>
<body id="top">
"""


PARTNER_MENU_BLURB = "해외 70% · 국내 50% · 현장 대행 파트너 상시 모집"


def header(current_slug, cta_href="#inquiry", cta_label="문의하기", partner_current=False):
    items = []
    for slug, _short, _full, _price, blurb, _m in SERVICES:
        cur = ' aria-current="page"' if slug == current_slug else ""
        items.append(f'          <a href="/{slug}/"{cur}>{esc(_full)}<small>{esc(blurb)}</small></a>')
    pcur = ' aria-current="page"' if partner_current else ""
    items.append(f'          <a href="/partner/"{pcur}>파트너 모집<small>{esc(PARTNER_MENU_BLURB)}</small></a>')
    submenu = "\n".join(items)
    return f"""<header class="site-header" id="header">
  <div class="container header-inner">
    <a class="brand" href="/" aria-label="엑스포메이트 EXPOMATE 홈">
      <img class="brand-logo" src="../assets/cns_expomate.png" alt="CNS | EXPOMATE" width="1260" height="380" decoding="async">
      <span class="brand-tag" aria-hidden="true">엑스포메이트 · 전시회 대리참관 서비스</span>
    </a>
    <nav class="main-nav" id="main-nav" aria-label="주 메뉴">
      <a href="/#about">소개</a>
      <details class="nav-drop">
        <summary>서비스</summary>
        <div class="nav-drop-menu">
{submenu}
        </div>
      </details>
      <a href="/#pricing">패키지·가격</a>
      <a href="/#schedule">전시회 일정</a>
      <a href="/exhibitions/">전시회 정보</a>
      <a href="/#reports">현장 리포트</a>
      <a href="/#faq">FAQ</a>
      <a href="/blog/">블로그</a>
      <a href="/recruit/">코디·통역 지원</a>
      <a href="/coordinators.html">코디·통역 현황</a>
      <a class="btn btn-primary btn-sm nav-cta-mobile" href="{cta_href}">{cta_label}</a>
    </nav>
    <a class="btn btn-primary btn-sm header-cta" href="{cta_href}">{cta_label}</a>
    <div class="lang-switch">
      <svg class="lang-globe" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.7 3.8 9S14.5 18.4 12 21c-2.5-2.6-3.8-5.7-3.8-9S9.5 5.6 12 3z"/></svg>
      <select class="lang-select" id="lang-select" aria-label="언어 선택 / Language">
        <option value="ko">한국어</option>
        <option value="en">English</option>
        <option value="zh">中文</option>
        <option value="ja">日本語</option>
        <option value="vi">Tiếng Việt</option>
      </select>
    </div>
    <button class="nav-toggle" id="nav-toggle" aria-label="메뉴 열기" aria-expanded="false" aria-controls="main-nav">
      <span></span><span></span><span></span>
    </button>
  </div>
</header>
"""


def footer():
    svc_links = "\n".join(
        [f'      <a href="/{slug}/">{short}</a>' for slug, short, _f, _p, _b, _m in SERVICES]
        + ['      <a href="/partner/">파트너 모집</a>']
    )
    return f"""<footer class="site-footer">
  <div class="container footer-inner">
    <div class="footer-brand">
      <span class="brand">
        <img class="brand-logo" src="../assets/cns_expomate.png" alt="CNS | EXPOMATE" width="1260" height="380" decoding="async">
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
{svc_links}
      <a href="/#pricing">패키지·가격</a>
      <a href="/exhibitions/">전시회 정보</a>
      <a href="/blog/">블로그</a>
      <a href="/recruit/">코디·통역 지원</a>
      <a href="/coordinators.html">코디·통역 현황</a>
      <a href="mailto:info@expomate.co.kr">이메일 문의</a>
    </div>
  </div>
  <div class="container footer-bottom">
    <p>© <span id="year">2026</span> EXPOMATE. All rights reserved.</p>
    <p class="footer-legal"><button type="button" class="link-btn" data-modal-open="#privacy-modal">개인정보 처리방침</button> · <a class="link-btn" href="/terms.html#article-8">환불 규정</a> · <a class="link-btn" href="/terms.html">이용약관</a></p>
  </div>
</footer>
"""


PRIVACY_MODAL = """<!-- 개인정보 모달 -->
<div class="modal" id="privacy-modal" hidden>
  <div class="modal-backdrop" data-close></div>
  <div class="modal-dialog" role="dialog" aria-modal="true" aria-labelledby="privacy-title">
    <div class="modal-head">
      <h3 id="privacy-title">개인정보 수집·이용 동의</h3>
      <button type="button" class="modal-close" data-close aria-label="닫기">×</button>
    </div>
    <div class="modal-content">
      <h4>수집 항목</h4>
      <p>회사명, 담당자명, 연락처, 이메일, 문의 내용, 서비스별 상담 항목(관심 패키지, 희망 국가, 확인할 공급사, 희망 일정 등).</p>
      <h4>이용 목적</h4>
      <p>서비스 견적 안내와 상담, 문의 응대, 서비스 수행과 결과물 전달.</p>
      <h4>보유 기간</h4>
      <p>수집일로부터 <strong>6개월</strong> 후 지체 없이 파기합니다. 관련 법령에 보존 의무가 있는 경우 해당 기간 동안 보관합니다.</p>
      <h4>동의 거부</h4>
      <p>동의를 거부할 수 있으며, 이 경우 문의 접수와 상담이 제한됩니다.</p>
      <p class="modal-small">개인정보 관련 문의는 이메일(info@expomate.co.kr)로 주십시오.</p>
    </div>
    <div class="modal-foot"><button type="button" class="btn btn-outline" data-close>확인</button></div>
  </div>
</div>
"""


def mobile_bar(price_note):
    return f"""<!-- 모바일 하단 고정 CTA -->
<div class="mobile-bar">
  <a class="mobile-bar-mail" href="mailto:info@expomate.co.kr" aria-label="이메일 문의">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5.5A1.5 1.5 0 0 1 4.5 4h15A1.5 1.5 0 0 1 21 5.5v13a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18.5v-13zm2.3.5 6.7 4.8L18.7 6H5.3zM19 7.9l-6.4 4.6a1 1 0 0 1-1.2 0L5 7.9V18h14V7.9z"/></svg>
  </a>
  <a class="btn btn-primary btn-block" href="#inquiry">문의하기 <span>{price_note}</span></a>
</div>
"""


def scripts():
    return f"""<script src="../assets/js/i18n.js?v=20261231b" defer></script>
<script src="../assets/js/intake.js?v=20261215a" defer></script>
<script src="../assets/js/main.js?v={VER}" defer></script>
<script src="../assets/js/service-inquiry.js?v={VER}" defer></script>
</body>
</html>
"""


def inquiry_form(form_id, form_name, fields_html, note_text):
    return f"""        <form id="{form_id}" data-inquiry-form data-site="expomate" data-form-name="{esc(form_name)}" data-mail-subject="[엑스포메이트] {esc(form_name)}" action="https://script.google.com/macros/s/AKfycbzUdCHz-QzJ_j--yq1klr6GLsvODcN6lSFvLZ2AtEyr4Tjj36pgZISmFRJFI0fgggoC/exec" method="POST" novalidate>
          <input type="text" name="_gotcha" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true" data-spam-trap>
          <input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true" data-spam-trap>

          <div class="form-grid">
{fields_html}
          </div>

          <label class="check">
            <input type="checkbox" name="개인정보 수집·이용 동의" value="동의" required>
            <span><strong>[필수]</strong> 개인정보 수집·이용에 동의합니다. (6개월 보관 후 파기) <button type="button" class="link-btn" data-modal-open="#privacy-modal">내용 보기</button></span>
          </label>

          <button type="submit" class="btn btn-primary btn-lg btn-block">문의하기</button>
          <p class="form-note" role="status">{note_text}</p>
          <div class="form-fallback" hidden>
            <p>페이지가 바뀌지 않으면 아래로도 보내실 수 있습니다.</p>
            <p class="form-fallback-links">
              <a class="btn btn-ghost btn-sm" data-inquiry-mail href="mailto:info@expomate.co.kr">이메일로 문의 보내기</a>
            </p>
          </div>
        </form>
        <div class="sp-success" data-inquiry-success role="status" hidden>
          문의가 접수되었습니다. 영업일 기준 1일 안에 <strong data-inquiry-email></strong> 또는 연락처로 답변드리겠습니다.<br>
          <button type="button" class="link-btn" data-inquiry-reset style="margin-top:8px">다른 문의 보내기</button>
        </div>"""


def faq_block(faqs):
    rows = []
    for q, a in faqs:
        rows.append(
            f"""        <details class="faq-item">
          <summary><span>{q}</span><span class="faq-icon" aria-hidden="true"></span></summary>
          <div class="faq-answer"><p>{a}</p></div>
        </details>"""
        )
    return "\n".join(rows)


def faq_ld(page_url, faqs):
    return {
        "@type": "FAQPage",
        "@id": page_url + "#faq",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faqs
        ],
    }


def breadcrumb_ld(page_url, name):
    return {
        "@type": "BreadcrumbList",
        "@id": page_url + "#breadcrumb",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "엑스포메이트", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": name, "item": page_url},
        ],
    }


def org_node():
    return {
        "@type": ["Organization", "ProfessionalService"],
        "@id": BASE + "/#org",
        "name": "글로벌씨엔에스",
        "alternateName": "엑스포메이트",
        "url": BASE + "/",
        "email": "info@expomate.co.kr",
        "logo": BASE + "/assets/cns_expomate.png",
    }


def field_text(fid, label, name, required=True, type_="text", placeholder="", autocomplete="", wide=False, extra=""):
    req = ' <span class="req">*</span>' if required else ' <span class="opt">선택</span>'
    req_attr = " required" if required else ""
    ac = f' autocomplete="{autocomplete}"' if autocomplete else ""
    ph = f' placeholder="{esc(placeholder)}"' if placeholder else ""
    wide_cls = " form-field-wide" if wide else ""
    return f"""            <div class="form-field{wide_cls}">
              <label for="{fid}">{label}{req}</label>
              <input type="{type_}" id="{fid}" name="{esc(name)}"{req_attr}{ac}{ph}{extra}>
            </div>"""


def field_select(fid, label, name, options, required=False, wide=False):
    req = ' <span class="req">*</span>' if required else ' <span class="opt">선택</span>'
    req_attr = " required" if required else ""
    opts = "\n".join(f'                <option value="{esc(o)}">{o}</option>' for o in options)
    wide_cls = " form-field-wide" if wide else ""
    return f"""            <div class="form-field{wide_cls}">
              <label for="{fid}">{label}{req}</label>
              <select id="{fid}" name="{esc(name)}"{req_attr}>
{opts}
              </select>
            </div>"""


def field_textarea(fid, label, name, placeholder="", rows=3):
    return f"""            <div class="form-field form-field-wide">
              <label for="{fid}">{label} <span class="opt">선택</span></label>
              <textarea id="{fid}" name="{esc(name)}" rows="{rows}" placeholder="{esc(placeholder)}"></textarea>
            </div>"""


def related_block(current_slug):
    cards = []
    for slug, _short, full, price, blurb, _m in SERVICES:
        if slug == current_slug:
            continue
        cards.append(
            f"""        <a class="sp-related-card" href="/{slug}/">
          <span>다른 서비스</span>
          <strong>{full}</strong>
          <small>{blurb} · {price} · 자세히 보기</small>
        </a>"""
        )
    return f"""  <!-- 관련 서비스 -->
  <section class="sp-section is-alt" aria-labelledby="sp-related-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 함께 보면 좋은 서비스</p>
        <h2 id="sp-related-title">상황에 맞는 다른 서비스</h2>
      </div>
      <div class="sp-cards">
{chr(10).join(cards)}
      </div>
      <p class="sp-meta" style="text-align:center">이 서비스를 직접 맡을 현장 대행 파트너를 상시 모집합니다. <a href="/partner/" style="color:var(--brand);font-weight:700">파트너 모집·지원 보기</a></p>
    </div>
  </section>
"""


def inquiry_section(title, copy_html, form_id, form_title, form_name, fields, note_text, photo=""):
    photo_html = ""
    if photo:
        photo_html = f'''        <div class="apply-photo">
          <img src="{photo[0]}" width="{photo[1]}" height="{photo[2]}" alt="{esc(photo[3])}" loading="lazy">
        </div>
'''
    return f"""  <!-- 문의하기 -->
  <section class="section section-apply sp-inquiry" id="inquiry" aria-labelledby="inquiry-title">
    <div class="container apply-grid">
      <div class="apply-copy sp-inquiry-copy">
        <p class="eyebrow"><span class="dot"></span> 문의하기</p>
        <h2 id="inquiry-title">{title}</h2>
        {copy_html}
        <a class="contact-btn" href="mailto:info@expomate.co.kr">
          <span class="contact-icon" aria-hidden="true">MAIL</span>
          <div><strong>이메일 문의</strong><span>info@expomate.co.kr</span></div>
        </a>
        <ul class="apply-points">
          <li>상담과 견적 안내는 무료입니다.</li>
          <li>문의만으로 결제되지 않습니다.</li>
          <li>세금계산서 발행을 요청하실 수 있습니다.</li>
        </ul>
{photo_html}      </div>

      <div class="apply-card">
        <div class="apply-card-head">
          <h3>{form_title}</h3>
          <p><span class="req">*</span> 표시는 필수 항목입니다.</p>
        </div>
{inquiry_form(form_id, form_name, fields, note_text)}
      </div>
    </div>
  </section>
"""


# ---------------------------------------------------------------------------
# 1) 해외 바이어 발굴·영업 대행
# ---------------------------------------------------------------------------
def page_follow_up():
    slug = "follow-up-sales"
    path = f"/{slug}/"
    url = BASE + path
    title = "해외 바이어 발굴·영업 대행 | 바이어 DB 조사·현지어 접촉·미팅 주선·전시회 후속 — 엑스포메이트"
    desc = ("온라인·원격으로 해외 바이어를 조사하고 현지어로 영업 접촉, 미팅 주선, 전시회 후속 팔로업까지 진행합니다. "
            "바이어 50곳 조사 100만 원, 바이어 100곳 조사+1차 접촉 200만 원, 월간 해외영업·전시회 후속 대행 300만 원(VAT 별도).")
    keywords = "해외 바이어 발굴, 바이어 발굴 대행, 해외영업 대행, 전시회 후속영업, 바이어 DB 조사, 현지어 영업 메일, 화상미팅 주선, 엑스포메이트"

    faqs = [
        ("바이어 조사는 어떻게 하나요?",
         "품목과 국가를 기준으로 온라인에서 해외 바이어·유통사 후보를 찾아 사업 내용과 연락처를 정리합니다. 조사 결과는 바이어 리스트로 드립니다."),
        ("어떤 국가까지 가능한가요?",
         "품목에 맞는 국가를 상담에서 정하고, 해당 국가의 현지 언어로 접촉합니다. 현지 오프라인 방문이 필요하면 별도 서비스로 안내드립니다."),
        ("전시회에서 받은 명함만 있어도 되나요?",
         "네. 명함과 리드 목록을 넘겨 주시면 정리해 현지어로 다시 연락합니다. 월간 해외영업·전시회 후속 대행(300만 원)에 전시회 명함 3개월 집중 관리가 포함됩니다."),
        ("메일은 어떤 언어로 보내나요?",
         "담당자가 속한 국가에 맞는 현지 언어로 보냅니다. 메일 문구는 보내기 전에 확인하실 수 있습니다."),
        ("미팅이 잡히면 누가 참석하나요?",
         "화상미팅 자리에는 고객사 담당자가 참석합니다. 필요한 통역은 별도로 협의할 수 있습니다."),
        ("계약이나 매출을 보장하나요?",
         "아니요. 계약 체결이나 매출 성사를 보장하지 않습니다. 저희는 바이어 조사·영업 접촉·미팅 주선·후속 보고까지 수행하고, 진행 내용을 보고서로 정리해 드립니다."),
    ]

    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": "해외 바이어 발굴·영업 대행", "description": desc,
             "inLanguage": "ko-KR", "isPartOf": {"@id": BASE + "/#website"}},
            {"@type": "Service", "@id": url + "#service", "name": "해외 바이어 발굴·영업 대행",
             "serviceType": "해외 바이어 발굴·영업 대행 (아웃바운드)", "url": url, "description": desc,
             "provider": {"@id": BASE + "/#org"},
             "areaServed": {"@type": "Country", "name": "대한민국"},
             "audience": {"@type": "BusinessAudience", "name": "해외 바이어 발굴과 전시회 후속영업이 필요한 한국 수출기업·스타트업"},
             "offers": [
                 {"@type": "Offer", "name": "바이어 50곳 조사", "price": "1000000", "priceCurrency": "KRW",
                  "description": "1회, VAT 별도", "url": url + "#pricing"},
                 {"@type": "Offer", "name": "바이어 100곳 조사 + 1차 접촉", "price": "2000000", "priceCurrency": "KRW",
                  "description": "1회, VAT 별도", "url": url + "#pricing"},
                 {"@type": "Offer", "name": "월간 해외영업·전시회 후속 대행", "price": "3000000", "priceCurrency": "KRW",
                  "description": "월, VAT 별도 · 전시회 명함 3개월 집중 관리 포함", "url": url + "#pricing"},
             ]},
            org_node(),
            breadcrumb_ld(url, "해외 바이어 발굴·영업 대행"),
            faq_ld(url, faqs),
        ],
    }

    fields = "\n".join([
        field_text("f-company", "회사명", "회사명", True, placeholder="예) ○○테크", autocomplete="organization"),
        field_text("f-name", "담당자명", "담당자명", True, placeholder="홍길동", autocomplete="name"),
        field_text("f-email", "이메일", "이메일", True, type_="email", placeholder="name@company.com", autocomplete="email"),
        field_text("f-phone", "연락처", "연락처", False, type_="tel", placeholder="010-0000-0000", autocomplete="tel"),
        field_select("f-package", "관심 패키지", "관심 패키지",
                     ["바이어 50곳 조사 (100만원)", "바이어 100곳 조사 + 1차 접촉 (200만원)",
                      "월간 해외영업·전시회 후속 대행 (300만원)", "상담 후 결정"], False, True),
        field_text("f-product", "품목·국가", "품목·국가", False, placeholder="예: 화장품 · 미국·일본", wide=True),
        field_textarea("f-message", "문의 내용", "요청사항", "찾고 있는 바이어 유형, 받아 온 명함·리드 수, 원하는 진행 기간 등을 적어 주세요."),
    ])

    body = f"""<main>
  <!-- HERO -->
  <section class="sp-hero">
    <div class="container sp-hero-grid">
      <div class="sp-hero-copy">
        <p class="eyebrow"><span class="dot"></span> 신규 서비스 · 해외 바이어 발굴·영업 대행</p>
        <h1>해외 바이어,<br><span class="hl">찾아서 조사하고</span><br>현지어로 먼저 연락합니다</h1>
        <p class="sp-lead">전시회에서 받은 명함만으로는 거래가 이어지지 않습니다. 해외 바이어 후보를 온라인으로 조사하고, 현지 언어로 영업 접촉과 미팅 주선, 전시회 후속 팔로업까지 원격으로 진행합니다.</p>
        <div class="sp-actions">
          <a class="btn btn-primary btn-lg" href="#inquiry">문의하기</a>
          <a class="btn btn-ghost btn-lg" href="mailto:info@expomate.co.kr">이메일 문의</a>
        </div>
        <ul class="sp-facts" aria-label="핵심 요약">
          <li><strong>3단계 패키지</strong><span>조사 → 접촉 → 월간 대행</span></li>
          <li><strong>100만 원부터</strong><span>바이어 50곳 조사 · VAT 별도</span></li>
          <li><strong>300만 원</strong><span>월간 해외영업·전시회 후속</span></li>
        </ul>
      </div>
      <figure class="sp-visual">
        <img src="../assets/booth.jpg" width="1200" height="800" alt="전시회 부스에서 명함을 주고받는 두 비즈니스 담당자" fetchpriority="high">
        <figcaption class="sp-chip">
          <span>해외 바이어 발굴·영업 대행</span>
          <strong>1건 1,000,000원부터</strong>
          <small>VAT 별도 · 범위별 협의 · 온라인·원격 진행</small>
        </figcaption>
      </figure>
    </div>
  </section>

  <!-- 대상 고객 -->
  <section class="sp-section" aria-labelledby="target-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 대상 고객</p>
        <h2 id="target-title">전시회는 다녀왔는데,<br class="pc-only">그다음 연락을 못 하고 있으신가요?</h2>
        <p>해외 전시회에서 받은 명함과 리드를 이어 가거나, 전시회 없이도 온라인으로 해외 바이어를 찾아 접촉해야 하는 한국 기업을 위한 서비스입니다.</p>
      </div>
      <div class="sp-cards">
        <article class="sp-card">
          <span class="sp-num">01</span>
          <h3>전시회에서 명함만 받아 온 기업</h3>
          <p>받은 명함과 리드를 정리해 현지어로 다시 연락하고, 화상미팅까지 이어 가고 싶습니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">02</span>
          <h3>신규 바이어를 직접 찾아야 하는 수출기업</h3>
          <p>전시회에 나가지 않아도 온라인으로 해외 바이어 후보를 조사하고 먼저 접촉하고 싶습니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">03</span>
          <h3>해외영업 전담 인력이 없는 스타트업·중소기업</h3>
          <p>바이어 조사, 현지어 메일, 화상미팅 일정 잡기를 맡을 사람이 필요합니다.</p>
        </article>
      </div>
    </div>
  </section>

  <!-- 진행 프로세스 -->
  <section class="sp-section is-alt" aria-labelledby="process-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 진행 프로세스 · 온라인·원격</p>
        <h2 id="process-title">바이어 조사부터 전시회 후속까지,<br class="pc-only">네 단계로 진행합니다</h2>
        <p>모두 온라인과 원격으로 진행합니다. 고객사가 해 주실 일은 품목과 희망 국가, 가지고 계신 명함·리드를 넘겨 주시는 것뿐입니다.</p>
      </div>
      <div class="sp-steps">
        <article class="step">
          <span class="step-num">1</span>
          <h3>바이어 DB 조사</h3>
          <p>품목과 국가에 맞는 해외 바이어·유통사 후보를 온라인으로 찾아 조사하고 우선순위를 정리합니다.</p>
          <span class="step-out">바이어 조사 리스트</span>
        </article>
        <article class="step">
          <span class="step-num">2</span>
          <h3>현지어 영업 접촉</h3>
          <p>담당자에게 현지 언어로 소개·제안 메일을 보내고 회신을 받아냅니다.</p>
          <span class="step-out">1차 접촉·회신 기록</span>
        </article>
        <article class="step">
          <span class="step-num">3</span>
          <h3>미팅 주선</h3>
          <p>관심을 보인 바이어와 화상미팅 일정을 잡습니다.</p>
          <span class="step-out">화상미팅 일정</span>
        </article>
        <article class="step">
          <span class="step-num">4</span>
          <h3>전시회 후속·보고</h3>
          <p>전시회 명함과 리드를 집중 관리하고, 주간·최종 보고서로 정리합니다.</p>
          <span class="step-out">주간·최종 보고서</span>
        </article>
      </div>
    </div>
  </section>

  <!-- 3단계 패키지 -->
  <section class="sp-section" id="pricing" aria-labelledby="price-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 3단계 패키지</p>
        <h2 id="price-title">필요한 만큼만 고르는 세 가지 패키지</h2>
        <p>모든 금액은 VAT 별도이며 범위별 협의가 가능합니다. 품목·국가·바이어 수에 따라 상담에서 범위와 금액을 확정합니다.</p>
      </div>
      <div class="price-grid sp-price-three">
        <article class="price-card">
          <span class="price-tag">1회 · 조사</span>
          <h3>바이어 50곳 조사</h3>
          <p class="price"><strong>1,000,000</strong><span>원</span><small>1회 · VAT 별도</small></p>
          <p class="price-for">해외 바이어 후보 50곳 DB 조사</p>
          <ul class="price-list">
            <li>바이어·유통사 후보 <b>50곳</b> DB 조사</li>
            <li>기본 정보·연락처·사업 내용 정리</li>
            <li>우선순위 분류</li>
            <li>조사 결과 리스트(엑셀)</li>
          </ul>
        </article>
        <article class="price-card">
          <span class="price-tag">1회 · 조사 + 접촉</span>
          <h3>바이어 100곳 조사 + 1차 접촉</h3>
          <p class="price"><strong>2,000,000</strong><span>원</span><small>1회 · VAT 별도</small></p>
          <p class="price-for">조사에 더해 현지어로 1차 접촉 메일 발송</p>
          <ul class="price-list">
            <li>바이어·유통사 후보 <b>100곳</b> DB 조사</li>
            <li>현지어 소개·제안 메일 <b>1차 발송</b></li>
            <li>회신 정리</li>
            <li>접촉 결과 리포트</li>
          </ul>
        </article>
        <article class="price-card featured">
          <span class="price-ribbon">전시회 후속 포함</span>
          <span class="price-tag">월간 · 반복</span>
          <h3>월간 해외영업·전시회 후속 대행</h3>
          <p class="price"><strong>3,000,000</strong><span>원</span><small>월 · VAT 별도</small></p>
          <p class="price-for">월간 해외영업 + 전시회 명함 3개월 집중 관리 포함</p>
          <ul class="price-list">
            <li>월간 바이어 발굴·현지어 영업 접촉</li>
            <li>전화 팔로업·화상미팅 주선</li>
            <li><b>전시회 명함·리드 3개월 집중 관리</b> (현지어 메일 1~3차)</li>
            <li>주간 리포트·최종 파이프라인 보고서</li>
          </ul>
        </article>
      </div>
      <div class="sp-note">
        <strong>안내</strong>
        <ul>
          <li>표시 금액은 VAT 별도 기준 요금입니다. 바이어 수·국가·진행 범위에 따라 조정하며 계약 전 상담에서 확정합니다.</li>
          <li>수행 범위는 <strong>조사·영업 접촉·미팅 주선·전시회 후속 보고</strong>까지입니다. 계약 체결이나 매출 성사를 보장하지 않습니다.</li>
          <li>계약·최종 단가 협상은 고객사가 직접 진행합니다. 화상미팅 통역과 현지 방문·공장 실사는 별도 협의입니다.</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- 포함 / 불포함 -->
  <section class="sp-section is-alt" aria-labelledby="scope-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 포함 · 불포함 범위</p>
        <h2 id="scope-title">무엇을 해 드리고, 무엇은 하지 않나요</h2>
        <p>범위를 분명히 해 두고 시작합니다. 아래는 패키지에 공통으로 포함되는 일과, 고객사에서 직접 하시거나 별도 협의가 필요한 일입니다.</p>
      </div>
      <div class="sp-scope">
        <article class="sp-scope-card">
          <h3>포함되는 것 <span class="chip">INCLUDED</span></h3>
          <ul class="sp-list">
            <li><strong>해외 바이어·유통사 DB 조사</strong> 및 리스트 정리</li>
            <li><strong>현지어 영업 접촉 메일</strong> 발송·회신 정리</li>
            <li><strong>화상미팅 주선</strong></li>
            <li><strong>전시회 명함·리드 후속 관리</strong> (월간 대행 시 3개월 집중 관리)</li>
            <li><strong>주간·최종 보고서</strong> 전달</li>
          </ul>
        </article>
        <article class="sp-scope-card is-out">
          <h3>포함되지 않는 것 <span class="chip">NOT INCLUDED</span></h3>
          <ul class="sp-list">
            <li><strong>계약·최종 단가 협상</strong> — 고객사가 직접 진행합니다</li>
            <li>화상미팅 자리에서의 <strong>통역</strong> — 별도 협의</li>
            <li><strong>현지 방문·공장 실사</strong> — 별도 서비스(<a href="/factory-audit/">해외 공장 실사·제품 소싱 대행</a>)</li>
            <li>샘플 제작·운송비, 항공·숙박 등 <strong>실비</strong></li>
          </ul>
        </article>
      </div>
      <div class="sp-note">
        <strong>다른 서비스와의 역할 구분</strong>
        <ul>
          <li><strong>해외 바이어 발굴·영업 대행(이 페이지)</strong> — 온라인·원격으로 바이어를 조사하고 영업 접촉·미팅을 주선합니다.</li>
          <li><a href="/local-branch/">월 구독형 현지 지사 대행</a> — 이미 확보한 해외 거점에서의 정기 오프라인 활동(샘플 전달·매장 방문·거래처 현장 확인)을 맡습니다.</li>
          <li><a href="/factory-audit/">해외 공장 실사·제품 소싱 대행</a> — 계약·송금 전에 현지 공장을 직접 방문해 실재·시설을 확인합니다.</li>
          <li><a href="/korea-concierge/">해외기업 한국 대리참관·방한 의전</a> — 해외 기업이 한국 전시회·현장을 방문할 때 동행합니다.</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- FAQ -->
  <section class="sp-section" id="faq" aria-labelledby="faq-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> FAQ</p>
        <h2 id="faq-title">자주 묻는 질문</h2>
      </div>
      <div class="faq-wrap">
        <div class="faq-list">
{faq_block(faqs)}
        </div>
      </div>
    </div>
  </section>
"""
    body += inquiry_section(
        "품목과 국가만 알려 주십시오.",
        "<p>아래 양식을 보내주시면 영업일 기준 1일 안에 담당자가 연락드립니다. 이메일로 먼저 보내셔도 됩니다.</p>",
        "followup-form", "해외 바이어 발굴·영업 문의", "해외 바이어 발굴·영업 문의", fields,
        "영업일 기준 1일 안에 이메일 또는 연락처로 답변드립니다. 문의만으로 결제되지 않습니다.",
        photo=("../assets/report.jpg", 1200, 800, "노트북과 명함, 보고서가 놓인 업무 책상"),
    )
    body += related_block(slug)
    body += "</main>\n"

    return head(title, desc, keywords, path, "/assets/booth.jpg",
                "해외 바이어 발굴·영업 대행 | 100만 원부터 — 엑스포메이트", ld_json(ld)) + header(slug) + body + footer() + mobile_bar("1건 100만 원부터") + PRIVACY_MODAL + scripts()


# ---------------------------------------------------------------------------
# 2) 월 구독형 현지 지사 대행
# ---------------------------------------------------------------------------
def page_local_branch():
    slug = "local-branch"
    path = f"/{slug}/"
    url = BASE + path
    title = "월 구독형 현지 지사 대행 | 미국·일본·싱가포르·UAE 거점 인력 월 20시간 오프라인 활동 — 엑스포메이트"
    desc = ("이미 확보한 해외 거점에서의 정기 오프라인 활동. 미국·일본·싱가포르·아랍에미리트 거점 인력이 월 20시간 전담으로 "
            "샘플 전달·매장·전시장 방문·기존 거래처 현장 확인·월간 리포트를 맡습니다. 월 120만 원(VAT 별도), 시간·활동 단위 수행.")
    keywords = "현지 지사 대행, 월 구독형 현지 지사, 해외 거점 인력, 오프라인 영업 지원, 샘플 전달 대행, 매장 방문 대행, 기존 거래처 관리, 미국 일본 싱가포르 UAE, 엑스포메이트"

    faqs = [
        ("현지 법인 설립도 대행하나요?",
         "법인 설립·세무·법률 자문은 이 서비스에 포함되지 않습니다. 필요하시면 관련 파트너를 안내해 드립니다."),
        ("월 20시간은 어떻게 쓰이나요?",
         "샘플 전달, 매장·전시장 방문, 기존 거래처 현장 확인 등 오프라인 활동에 사용하고, 사용 내역은 월간 보고서로 정리해 드립니다."),
        ("신규 바이어 발굴도 해 주나요?",
         "이 서비스는 이미 확보한 거래처의 현장 활동과 오프라인 실행에 집중합니다. 신규 바이어 조사와 대량 아웃바운드 영업 접촉은 별도의 해외 바이어 발굴·영업 대행에서 다룹니다."),
        ("성과를 보장하나요?",
         "아니요. 매출이나 계약 성사를 보장하지 않습니다. 계약한 월 20시간 동안 정해진 활동을 수행한 내용을 기준으로 보고합니다."),
        ("어느 나라에서 쓸 수 있나요?",
         "미국, 일본, 싱가포르, 아랍에미리트 거점을 기본으로 합니다. 다른 국가는 상담 시 가능 여부를 확인해 드립니다."),
        ("어떤 보고를 받나요?",
         "그달에 진행한 방문·샘플 전달·현장 확인 내용과 다음 달 계획을 월간 활동 보고서로 드립니다."),
    ]

    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": "월 구독형 현지 지사 대행", "description": desc,
             "inLanguage": "ko-KR", "isPartOf": {"@id": BASE + "/#website"}},
            {"@type": "Service", "@id": url + "#service", "name": "월 구독형 현지 지사 대행",
             "serviceType": "해외 거점 현지 지사 대행 (월 구독·오프라인 활동)", "url": url, "description": desc,
             "provider": {"@id": BASE + "/#org"},
             "areaServed": {"@type": "Country", "name": "대한민국"},
             "audience": {"@type": "BusinessAudience", "name": "이미 확보한 해외 거래처의 정기 오프라인 활동이 필요한 한국 수출기업"},
             "offers": {"@type": "Offer", "price": "1200000", "priceCurrency": "KRW", "url": url + "#inquiry",
                        "description": "월 20시간 기준, VAT 별도, 시간·활동 단위 수행",
                        "priceSpecification": {"@type": "PriceSpecification", "price": 1200000, "priceCurrency": "KRW", "valueAddedTaxIncluded": False}}},
            org_node(),
            breadcrumb_ld(url, "월 구독형 현지 지사 대행"),
            faq_ld(url, faqs),
        ],
    }

    fields = "\n".join([
        field_text("f-company", "회사명", "회사명", True, placeholder="예) ○○테크", autocomplete="organization"),
        field_text("f-name", "담당자명", "담당자명", True, placeholder="홍길동", autocomplete="name"),
        field_text("f-email", "이메일", "이메일", True, type_="email", placeholder="name@company.com", autocomplete="email"),
        field_text("f-phone", "연락처", "연락처", False, type_="tel", placeholder="010-0000-0000", autocomplete="tel"),
        field_select("f-region", "관심 거점", "관심 거점",
                     ["미국", "일본", "싱가포르", "아랍에미리트", "아직 정하지 않음"], False, True),
        field_textarea("f-message", "문의 내용", "요청사항", "취급 품목, 이미 거래 중인 현지 거래처, 방문이 필요한 매장·전시장 등을 적어 주세요."),
    ])

    body = f"""<main>
  <!-- HERO -->
  <section class="sp-hero">
    <div class="container sp-hero-grid">
      <div class="sp-hero-copy">
        <p class="eyebrow"><span class="dot"></span> 신규 서비스 · 월 구독형 현지 지사 대행</p>
        <h1>이미 확보한 해외 거점에서,<br><span class="hl">현지 지사</span>처럼<br>월 20시간 움직입니다</h1>
        <p class="sp-lead">현지 법인을 세우기엔 부담스럽지만 이미 확보한 거래처의 정기적인 오프라인 활동이 필요할 때 쓰는 월 구독 서비스입니다. 미국·일본·싱가포르·아랍에미리트 거점 인력이 월 20시간 전담으로 샘플 전달, 매장·전시장 방문, 기존 거래처 현장 확인을 맡습니다.</p>
        <div class="sp-actions">
          <a class="btn btn-primary btn-lg" href="#inquiry">문의하기</a>
          <a class="btn btn-ghost btn-lg" href="mailto:info@expomate.co.kr">이메일 문의</a>
        </div>
        <ul class="sp-facts" aria-label="핵심 요약">
          <li><strong>월 20시간</strong><span>거점 인력 전담 배정</span></li>
          <li><strong>월 120만 원</strong><span>VAT 별도</span></li>
          <li><strong>4개국</strong><span>미국·일본·싱가포르·UAE</span></li>
        </ul>
      </div>
      <figure class="sp-visual">
        <img src="../assets/report.jpg" width="1200" height="800" alt="노트북과 보고서, 명함이 놓인 업무 책상" fetchpriority="high">
        <figcaption class="sp-chip">
          <span>월 구독형 현지 지사 대행</span>
          <strong>월 1,200,000원</strong>
          <small>VAT 별도 · 월 20시간 · 시간·활동 단위 수행</small>
        </figcaption>
      </figure>
    </div>
  </section>

  <!-- 역할 구분 -->
  <section class="sp-section" aria-labelledby="role-title">
    <div class="container">
      <div class="sp-note" style="margin-top:0">
        <strong>이 서비스가 하는 일과 하지 않는 일</strong>
        <ul>
          <li><strong>합니다</strong> — 이미 확보한 해외 거점에서의 <strong>정기 오프라인 실행</strong>: 샘플 전달, 매장·전시장 방문, 기존 거래처 현장 확인, 월간 리포트.</li>
          <li><strong>하지 않습니다</strong> — 신규 바이어를 찾아 대량으로 영업 메일을 보내는 아웃바운드 영업. 그 일은 <a href="/follow-up-sales/">해외 바이어 발굴·영업 대행</a>에서 다룹니다.</li>
          <li>계약·송금 전 공장 한 곳을 직접 방문해 확인하는 일은 <a href="/factory-audit/">해외 공장 실사·제품 소싱 대행</a>입니다.</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- 대상 고객 -->
  <section class="sp-section is-alt" aria-labelledby="target-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 대상 고객</p>
        <h2 id="target-title">현지 법인을 세우기엔 이르고,<br class="pc-only">거래처 관리는 하고 싶을 때</h2>
        <p>현지 법인 설립 전에 이미 확보한 거래처의 정기적인 오프라인 활동이 필요한 한국 수출기업을 위한 월 구독형 서비스입니다.</p>
      </div>
      <div class="sp-cards">
        <article class="sp-card">
          <span class="sp-num">01</span>
          <h3>이미 거래처가 있는 수출기업</h3>
          <p>현지 거래처의 현장 확인과 샘플 전달, 매장 방문을 꾸준히 해 줄 사람이 필요합니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">02</span>
          <h3>현지 법인 설립 전 단계 기업</h3>
          <p>법인을 세우기 전에 거점 인력으로 정기적인 오프라인 활동을 시작하고 싶습니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">03</span>
          <h3>전시회 이후 현지 관리가 필요한 기업</h3>
          <p>전시회에서 만난 거래처에 샘플을 전달하고, 매장·전시장 방문이 필요합니다.</p>
        </article>
      </div>
    </div>
  </section>

  <!-- 월 20시간 활동 범위 -->
  <section class="sp-section" aria-labelledby="scope-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 월 20시간 활동 범위 · 현지 오프라인</p>
        <h2 id="scope-title">한 달 20시간, 이 네 가지를 합니다</h2>
        <p>거점 인력이 한 달 동안 정해진 시간만큼 현지에서 직접 움직이며, 무엇을 했는지 모두 월간 보고서로 남깁니다.</p>
      </div>
      <div class="sp-cards sp-cards--4">
        <article class="sp-card">
          <span class="sp-num">01</span>
          <h3>샘플 전달</h3>
          <p>준비하신 샘플과 자료를 거래처·바이어에게 직접 전달합니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">02</span>
          <h3>매장·전시장 방문</h3>
          <p>매장과 전시장을 방문해 진열과 현장 반응을 확인합니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">03</span>
          <h3>기존 거래처 현장 확인</h3>
          <p>이미 거래 중인 거래처의 현장 이슈를 확인하고, 필요한 내용을 정리해 알려 드립니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">04</span>
          <h3>월간 활동 보고서</h3>
          <p>한 달 동안 진행한 활동과 결과를 정리해 월간 보고서로 드립니다.</p>
        </article>
      </div>
      <div class="sp-note">
        <strong>이 점을 꼭 확인해 주십시오</strong>
        <ul>
          <li>이 서비스는 <strong>월 20시간의 시간·활동 단위 수행</strong> 계약입니다.</li>
          <li><strong>매출이나 계약 성사를 보장하지 않습니다.</strong> 정해진 시간 동안 수행한 활동과 결과를 월간 보고서로 정리해 드립니다.</li>
          <li>법인 설립·세무·법률 자문은 포함되지 않습니다. 필요하시면 별도 파트너를 안내해 드립니다.</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- 거점 국가 -->
  <section class="sp-section is-alt" aria-labelledby="region-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 거점 국가</p>
        <h2 id="region-title">미국·일본·싱가포르·아랍에미리트 거점</h2>
        <p>글로벌씨엔스가 운영하는 엑스포메이트·LOCAL INTERP 통합 네트워크는 28개국 76개 지역, 중복 등록을 제외한 411명 규모입니다(2026-12-31 기준). 그중 주요 4개 거점을 기본으로 운영합니다.</p>
      </div>
      <div class="sp-cards sp-cards--4">
        <article class="sp-card">
          <img class="sp-country-flag" src="../assets/flags/us.svg" alt="미국 국기" width="34" height="24" loading="lazy">
          <h3>미국</h3>
          <p>라스베이거스·뉴욕·로스앤젤레스 등 거점</p>
          <p class="sp-meta">영어 · 한국어 · 중국어 · 스페인어</p>
        </article>
        <article class="sp-card">
          <img class="sp-country-flag" src="../assets/flags/jp.svg" alt="일본 국기" width="34" height="24" loading="lazy">
          <h3>일본</h3>
          <p>도쿄·오사카·교토 거점</p>
          <p class="sp-meta">일본어 · 한국어 · 영어</p>
        </article>
        <article class="sp-card">
          <img class="sp-country-flag" src="../assets/flags/sg.svg" alt="싱가포르 국기" width="34" height="24" loading="lazy">
          <h3>싱가포르</h3>
          <p>싱가포르 거점</p>
          <p class="sp-meta">영어 · 중국어 · 한국어 · 일본어</p>
        </article>
        <article class="sp-card">
          <img class="sp-country-flag" src="../assets/flags/ae.svg" alt="아랍에미리트 국기" width="34" height="24" loading="lazy">
          <h3>아랍에미리트</h3>
          <p>두바이·아부다비·샤르자 거점</p>
          <p class="sp-meta">아랍어 · 영어 · 한국어 · 중국어</p>
        </article>
      </div>
    </div>
  </section>

  <!-- 기준 요금 -->
  <section class="sp-section" id="pricing" aria-labelledby="price-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 기준 요금</p>
        <h2 id="price-title">월 120만 원, 월 20시간</h2>
        <p>시간과 활동을 기준으로 계약하는 월 구독형 서비스입니다. 표시 금액은 기준 요금이며 VAT 별도입니다.</p>
      </div>
      <div class="sp-price-grid">
        <article class="sp-price-card">
          <span class="price-tag">월 기준</span>
          <h3>월 구독형 현지 지사 대행</h3>
          <p class="price"><strong>1,200,000</strong><span>원</span><small>월 · VAT 별도</small></p>
          <p class="price-for">월 20시간 기준 · 시간·활동 단위 수행</p>
          <ul class="sp-list">
            <li>거점 인력 월 20시간 전담 배정</li>
            <li>샘플 전달·매장·전시장 방문</li>
            <li>기존 거래처 현장 확인</li>
            <li>월간 활동 보고서</li>
          </ul>
        </article>
        <aside class="sp-price-side">
          <h3>계약 전에 확인하실 내용</h3>
          <p>월 20시간의 시간·활동 단위 수행 계약입니다. 계약한 시간 안에서 무엇을 했는지 월간 보고서로 정리해 드리며, 매출이나 계약 성사를 보장하지 않습니다.</p>
          <ul class="sp-facts">
            <li><strong>VAT 별도</strong><span>세금계산서 발행 가능</span></li>
            <li><strong>월 단위</strong><span>시간·활동 조정 협의</span></li>
            <li><strong>월간 보고서</strong><span>활동 내역 정리</span></li>
          </ul>
          <div class="sp-actions">
            <a class="btn btn-primary" href="#inquiry">문의하기</a>
            <a class="btn btn-ghost" href="mailto:info@expomate.co.kr">이메일 문의</a>
          </div>
        </aside>
      </div>
      <div class="sp-note">
        <strong>포함되지 않는 것</strong>
        <ul>
          <li>신규 바이어 발굴·대량 아웃바운드 영업 (별도 서비스: <a href="/follow-up-sales/">해외 바이어 발굴·영업 대행</a>)</li>
          <li>공장 실사·품질 검사 (별도 서비스: <a href="/factory-audit/">해외 공장 실사·제품 소싱 대행</a>)</li>
          <li>법인 설립·세무·법률 자문 (별도 파트너 안내 가능)</li>
          <li>항공·숙박·교통 등 출장 실비, 샘플·제품 제작 및 운송비</li>
          <li>매출·계약 성사 보장</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- FAQ -->
  <section class="sp-section is-alt" id="faq" aria-labelledby="faq-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> FAQ</p>
        <h2 id="faq-title">자주 묻는 질문</h2>
      </div>
      <div class="faq-wrap">
        <div class="faq-list">
{faq_block(faqs)}
        </div>
      </div>
    </div>
  </section>
"""
    body += inquiry_section(
        "관심 거점과 품목만 알려 주십시오.",
        "<p>아래 양식을 보내주시면 영업일 기준 1일 안에 담당자가 연락드립니다. 이메일로 먼저 보내셔도 됩니다.</p>",
        "branch-form", "현지 지사 대행 문의", "월 구독형 현지 지사 대행 문의", fields,
        "영업일 기준 1일 안에 이메일 또는 연락처로 답변드립니다. 문의만으로 결제되지 않습니다.",
    )
    body += related_block(slug)
    body += "</main>\n"

    return head(title, desc, keywords, path, "/assets/report.jpg",
                "월 구독형 현지 지사 대행 | 월 120만 원 — 엑스포메이트", ld_json(ld)) + header(slug) + body + footer() + mobile_bar("월 120만 원") + PRIVACY_MODAL + scripts()


# ---------------------------------------------------------------------------
# 3) 해외 공장 실사·제품 소싱 대행
# ---------------------------------------------------------------------------
def page_factory_audit():
    slug = "factory-audit"
    path = f"/{slug}/"
    url = BASE + path
    title = "해외 공장 실사·제품 소싱 대행 | 계약·송금 전 현장 실재·시설 확인, 실사 보고서 — 엑스포메이트"
    desc = ("해외 공급사와 계약·송금하기 전에 현지에서 공장·사무실의 실재와 시설을 직접 확인합니다. "
            "시설 사진·동영상, 샘플 구매·확인, 미팅 동행, 실사 보고서까지 1회성으로 진행. 건당 150만~500만 원(VAT·출장 실비 별도). "
            "품질 인증·합격 판정·제조 보증이 아닌 현장 실재·시설 확인 및 조사 보고서 제공입니다.")
    keywords = "해외 공장 실사, 공장 실사 대행, 제품 소싱 대행, 공급사 현장 확인, 해외 제조사 확인, 샘플 구매 대행, 실사 보고서, 엑스포메이트"

    faqs = [
        ("공장 실사는 무엇을 확인하나요?",
         "공장과 사무실이 실제로 있는지, 시설과 설비가 어떤지 직접 방문해 확인합니다. 시설 사진과 동영상을 남기고 실사 보고서로 정리해 드립니다."),
        ("품질 인증이나 합격 판정도 해 주나요?",
         "아니요. 저희는 현장의 실재와 시설을 확인하고 조사 보고서를 드리는 서비스입니다. 품질 인증, 합격 판정, 제조 보증은 제공하지 않습니다. 인증·검사는 별도의 전문 기관을 통해 진행해 주십시오."),
        ("어느 나라 공장까지 가능한가요?",
         "한국·미국·일본·싱가포르·아랍에미리트는 현지 인력 풀을 기반으로 바로 진행할 수 있습니다. 중국·베트남·독일 등 그 밖의 국가는 일정과 현지 인력을 확인한 뒤 진행 여부를 안내드립니다."),
        ("샘플도 사 올 수 있나요?",
         "현장에서 샘플을 구매해 확인하고 전달할 수 있습니다. 제품 가격과 운송비는 실비로 별도 안내드립니다."),
        ("요금은 어떻게 정해지나요?",
         "건당 150만~500만 원이며 VAT와 출장 실비는 별도입니다. 국가, 이동 거리, 방문할 공장 수, 일정에 따라 범위를 정합니다."),
        ("오더메이트와는 어떻게 다른가요?",
         "오더메이트(ordermate.io.kr)는 제조사와 바이어를 잇는 B2B 매칭 서비스입니다. 엑스포메이트는 현장 방문·실사·소싱 조사에만 집중합니다."),
    ]

    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": "해외 공장 실사·제품 소싱 대행", "description": desc,
             "inLanguage": "ko-KR", "isPartOf": {"@id": BASE + "/#website"}},
            {"@type": "Service", "@id": url + "#service", "name": "해외 공장 실사·제품 소싱 대행",
             "serviceType": "해외 공장 실사·제품 소싱 조사 대행", "url": url, "description": desc,
             "provider": {"@id": BASE + "/#org"},
             "areaServed": {"@type": "Country", "name": "대한민국"},
             "audience": {"@type": "BusinessAudience", "name": "해외 공급사와 계약·송금 전 현장 확인이 필요한 한국 기업"},
             "offers": {"@type": "Offer", "priceCurrency": "KRW", "url": url + "#pricing",
                        "description": "건당 150만~500만 원, VAT·출장 실비 별도",
                        "priceSpecification": {"@type": "PriceSpecification", "minPrice": 1500000, "maxPrice": 5000000,
                                               "priceCurrency": "KRW", "valueAddedTaxIncluded": False}}},
            org_node(),
            breadcrumb_ld(url, "해외 공장 실사·제품 소싱 대행"),
            faq_ld(url, faqs),
        ],
    }

    fields = "\n".join([
        field_text("f-company", "회사명", "회사명", True, placeholder="예) ○○테크", autocomplete="organization"),
        field_text("f-name", "담당자명", "담당자명", True, placeholder="홍길동", autocomplete="name"),
        field_text("f-email", "이메일", "이메일", True, type_="email", placeholder="name@company.com", autocomplete="email"),
        field_text("f-phone", "연락처", "연락처", False, type_="tel", placeholder="010-0000-0000", autocomplete="tel"),
        field_text("f-country", "공장 국가", "공장 국가", False, placeholder="예: 베트남, 중국, 독일", autocomplete="country-name"),
        field_select("f-count", "확인할 공급사 수", "확인할 공급사 수",
                     ["1곳", "2~3곳", "4곳 이상", "아직 정하지 않음"], False, True),
        field_text("f-dates", "희망 일정", "희망 일정", False, placeholder="예: 2027년 2월 중", wide=True),
        field_textarea("f-message", "문의 내용", "요청사항", "공급사 이름·링크, 확인하고 싶은 항목, 샘플 구매 필요 여부 등을 적어 주세요."),
    ])

    body = f"""<main>
  <!-- HERO -->
  <section class="sp-hero">
    <div class="container sp-hero-grid">
      <div class="sp-hero-copy">
        <p class="eyebrow"><span class="dot"></span> 신규 서비스 · 해외 공장 실사·제품 소싱 대행</p>
        <h1>계약하고 송금하기 전에,<br><span class="hl">공장 문 앞까지</span><br>가서 확인합니다</h1>
        <p class="sp-lead">온라인으로만 보던 해외 공급사가 실제로 있는지, 시설과 규모가 이야기와 같은지 눈으로 확인해 드립니다. 공장·사무실 실재 확인부터 시설 사진·동영상, 샘플 구매·확인, 미팅 동행, 실사 보고서까지 1회성으로 진행합니다.</p>
        <div class="sp-actions">
          <a class="btn btn-primary btn-lg" href="#inquiry">문의하기</a>
          <a class="btn btn-ghost btn-lg" href="mailto:info@expomate.co.kr">이메일 문의</a>
        </div>
        <ul class="sp-facts" aria-label="핵심 요약">
          <li><strong>건당 150만~500만 원</strong><span>VAT·출장 실비 별도</span></li>
          <li><strong>1회성</strong><span>계약·송금 전 현장 검증</span></li>
          <li><strong>5개국 즉시</strong><span>한국·미국·일본·싱가포르·UAE</span></li>
        </ul>
      </div>
      <figure class="sp-visual">
        <img src="../assets/factory-audit.jpg" width="1344" height="756" alt="밝은 공장 안에서 안전모를 쓴 두 담당자가 태블릿을 보며 설비를 확인하는 모습" fetchpriority="high">
        <figcaption class="sp-chip">
          <span>해외 공장 실사·제품 소싱 대행</span>
          <strong>건당 1,500,000~5,000,000원</strong>
          <small>VAT·출장 실비 별도 · 1회성 현장 확인</small>
        </figcaption>
      </figure>
    </div>
  </section>

  <!-- 대상 고객 -->
  <section class="sp-section" aria-labelledby="target-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 대상 고객</p>
        <h2 id="target-title">계약·송금 전에 한 번은<br class="pc-only">눈으로 확인하고 싶을 때</h2>
        <p>해외 공급사와 계약하거나 돈을 보내기 전에, 현장을 직접 확인해야 안심되는 한국 기업을 위한 1회성 현장 조사 서비스입니다.</p>
      </div>
      <div class="sp-cards">
        <article class="sp-card">
          <span class="sp-num">01</span>
          <h3>첫 거래 전에 공급사를 확인하려는 기업</h3>
          <p>온라인에서만 본 공장이 실제로 있는지, 규모와 시설이 설명과 같은지 확인하고 싶습니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">02</span>
          <h3>해외 소싱을 시작하는 기업</h3>
          <p>새 공급사 후보를 눈으로 보고, 샘플을 확인한 뒤 계약을 결정하고 싶습니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">03</span>
          <h3>기존 공급사의 현장 상태가 궁금한 기업</h3>
          <p>거래 중인 공급사의 시설과 현장 상태를 직접 확인하고 기록해 두고 싶습니다.</p>
        </article>
      </div>
    </div>
  </section>

  <!-- 진행 프로세스 -->
  <section class="sp-section is-alt" aria-labelledby="process-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 진행 프로세스 · 1회성</p>
        <h2 id="process-title">의뢰부터 실사 보고서까지,<br class="pc-only">네 단계로 진행합니다</h2>
        <p>현지 인력이 공장과 사무실을 직접 방문해 확인한 내용을 사진·영상과 함께 실사 보고서로 정리해 드립니다.</p>
      </div>
      <div class="sp-steps">
        <article class="step">
          <span class="step-num">1</span>
          <h3>의뢰·요건 정리</h3>
          <p>공급사 후보와 확인할 항목, 일정을 상담에서 정리합니다.</p>
          <span class="step-out">실사 체크리스트</span>
        </article>
        <article class="step">
          <span class="step-num">2</span>
          <h3>현장 방문·실재 확인</h3>
          <p>현지 인력이 공장·사무실을 직접 방문해 시설과 설비를 확인합니다.</p>
          <span class="step-out">방문 확인 기록</span>
        </article>
        <article class="step">
          <span class="step-num">3</span>
          <h3>사진·영상·샘플</h3>
          <p>시설 사진과 동영상을 촬영하고, 필요하면 샘플을 구매해 확인합니다.</p>
          <span class="step-out">사진·영상·샘플</span>
        </article>
        <article class="step">
          <span class="step-num">4</span>
          <h3>미팅 동행·실사 보고서</h3>
          <p>공급사 미팅에 동행하고, 확인한 내용을 실사 보고서로 정리해 드립니다.</p>
          <span class="step-out">실사 보고서</span>
        </article>
      </div>
    </div>
  </section>

  <!-- 포함 / 불포함 + 법적 범위 -->
  <section class="sp-section" aria-labelledby="scope-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 포함 · 불포함 · 확인 범위</p>
        <h2 id="scope-title">현장 실재·시설 확인과 조사 보고서까지</h2>
        <p>이 서비스는 <strong>현장 실재·시설 확인 및 조사 보고서 제공</strong>입니다. 품질 인증·합격 판정·제조 보증이 아닙니다.</p>
      </div>
      <div class="sp-scope">
        <article class="sp-scope-card">
          <h3>하는 일 <span class="chip">INCLUDED</span></h3>
          <ul class="sp-list">
            <li><strong>공장·사무실 실재 확인</strong> — 주소지 방문, 시설·설비 확인</li>
            <li><strong>시설 사진·동영상 촬영</strong></li>
            <li><strong>샘플 구매·확인</strong> (제품 가격·운송비는 실비)</li>
            <li><strong>공급사 미팅 동행</strong></li>
            <li><strong>실사 보고서</strong> 정리·전달</li>
          </ul>
        </article>
        <article class="sp-scope-card is-out">
          <h3>하지 않는 일 <span class="chip">NOT INCLUDED</span></h3>
          <ul class="sp-list">
            <li><strong>품질 인증·합격 판정·제조 보증</strong> — 별도 전문 기관에서 진행</li>
            <li>법률·세무 자문</li>
            <li>계약·가격 협상 대행 (고객사가 직접 진행)</li>
            <li>제품 제작·운송 대행</li>
            <li>항공·숙박·교통 등 <strong>출장 실비</strong></li>
          </ul>
        </article>
      </div>
      <div class="sp-note">
        <strong>확인 범위에 대한 안내</strong>
        <ul>
          <li>저희가 드리는 것은 현장을 직접 방문해 확인한 사실과 시설 사진·영상, 조사 보고서입니다.</li>
          <li>제품의 품질 인증, 합격 판정, 제조 보증은 제공하지 않습니다. 필요한 검사·인증은 별도의 전문 기관을 통해 진행해 주십시오.</li>
          <li>촬영이 금지된 구역은 사전에 확인하며, 촬영 가능한 범위 안에서 사진과 영상을 남깁니다.</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- 국가별 진행 가능 여부 -->
  <section class="sp-section is-alt" aria-labelledby="country-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 국가별 진행 가능 여부</p>
        <h2 id="country-title">5개국은 바로, 그 밖의 국가는 확인 후 진행</h2>
        <p>현지 인력 풀이 있는 국가는 바로 진행할 수 있습니다. 그 밖의 국가는 일정과 현지 인력을 확인한 뒤 진행 여부를 정직하게 안내드립니다.</p>
      </div>
      <div class="sp-cards sp-cards--2">
        <article class="sp-card">
          <span class="sp-kicker">즉시 진행 가능</span>
          <h3>한국 · 미국 · 일본 · 싱가포르 · 아랍에미리트</h3>
          <p>현지 인력 풀을 기반으로 바로 일정을 잡을 수 있습니다.</p>
          <ul class="sp-list sp-flag-list">
            <li><img src="../assets/flags/kr.svg" alt="" width="22" height="16" loading="lazy"> 한국</li>
            <li><img src="../assets/flags/us.svg" alt="" width="22" height="16" loading="lazy"> 미국</li>
            <li><img src="../assets/flags/jp.svg" alt="" width="22" height="16" loading="lazy"> 일본</li>
            <li><img src="../assets/flags/sg.svg" alt="" width="22" height="16" loading="lazy"> 싱가포르</li>
            <li><img src="../assets/flags/ae.svg" alt="" width="22" height="16" loading="lazy"> 아랍에미리트</li>
          </ul>
        </article>
        <article class="sp-card">
          <span class="sp-kicker">일정·현지 인력 확인 후 진행</span>
          <h3>중국 · 베트남 · 독일 등 그 밖의 국가</h3>
          <p>현지 인력 상황과 일정을 먼저 확인합니다. 진행이 어려우면 솔직하게 안내드리고, 가능한 일정이 잡히면 그때 범위와 금액을 정합니다.</p>
          <ul class="sp-list sp-flag-list">
            <li><img src="../assets/flags/cn.svg" alt="" width="22" height="16" loading="lazy"> 중국</li>
            <li><img src="../assets/flags/vn.svg" alt="" width="22" height="16" loading="lazy"> 베트남</li>
            <li><img src="../assets/flags/de.svg" alt="" width="22" height="16" loading="lazy"> 독일</li>
            <li>그 밖의 국가는 상담 시 확인</li>
          </ul>
        </article>
      </div>
      <div class="sp-note">
        <strong>오더메이트와의 역할 구분</strong>
        <ul>
          <li><a href="https://ordermate.io.kr/" target="_blank" rel="noopener">오더메이트(ordermate.io.kr)</a>는 제조사와 바이어를 잇는 B2B 매칭 서비스입니다.</li>
          <li>엑스포메이트는 <strong>현장 방문·실사·소싱 조사</strong>에만 집중합니다. 매칭이 아니라, 가서 확인하고 조사 보고서를 드리는 일입니다.</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- 기준 요금 -->
  <section class="sp-section" id="pricing" aria-labelledby="price-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 기준 요금</p>
        <h2 id="price-title">건당 150만~500만 원, 범위에 따라 안내</h2>
        <p>1회성 현장 조사 기준입니다. 국가와 이동 거리, 방문할 공장 수, 일정에 따라 범위를 정하고 상담에서 확정합니다.</p>
      </div>
      <div class="sp-price-grid">
        <article class="sp-price-card">
          <span class="price-tag">건당 · 1회성</span>
          <h3>해외 공장 실사·제품 소싱 대행</h3>
          <p class="price"><strong>1,500,000~5,000,000</strong><span>원</span><small>건당 · VAT 별도</small></p>
          <p class="price-for">VAT·출장 실비 별도 · 국가·공장 수·일정에 따라 협의</p>
          <ul class="sp-list">
            <li>공장·사무실 실재 확인 및 시설 확인</li>
            <li>시설 사진·동영상 촬영</li>
            <li>샘플 구매·확인</li>
            <li>공급사 미팅 동행 및 실사 보고서</li>
          </ul>
        </article>
        <aside class="sp-price-side">
          <h3>요금에 포함되지 않는 것</h3>
          <p>표시 금액은 서비스 요금입니다. 아래 실비는 별도로 안내드립니다.</p>
          <ul class="sp-list">
            <li>항공·숙박·교통 등 출장 실비</li>
            <li>샘플 제품 가격·운송비</li>
            <li>품질 검사·인증 수수료 (별도 전문 기관)</li>
            <li>계약·가격 협상 대행</li>
          </ul>
          <div class="sp-actions">
            <a class="btn btn-primary" href="#inquiry">문의하기</a>
            <a class="btn btn-ghost" href="mailto:info@expomate.co.kr">이메일 문의</a>
          </div>
        </aside>
      </div>
    </div>
  </section>

  <!-- FAQ -->
  <section class="sp-section is-alt" id="faq" aria-labelledby="faq-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> FAQ</p>
        <h2 id="faq-title">자주 묻는 질문</h2>
      </div>
      <div class="faq-wrap">
        <div class="faq-list">
{faq_block(faqs)}
        </div>
      </div>
    </div>
  </section>
"""
    body += inquiry_section(
        "공장 국가와 공급사만 알려 주십시오.",
        "<p>아래 양식을 보내주시면 영업일 기준 1일 안에 담당자가 연락드립니다. 이메일로 먼저 보내셔도 됩니다.</p>",
        "audit-form", "공장 실사·소싱 문의", "해외 공장 실사·제품 소싱 문의", fields,
        "영업일 기준 1일 안에 이메일 또는 연락처로 답변드립니다. 문의만으로 결제되지 않습니다.",
    )
    body += related_block(slug)
    body += "</main>\n"

    return head(title, desc, keywords, path, "/assets/factory-audit.jpg",
                "해외 공장 실사·제품 소싱 대행 | 건당 150만~500만 원 — 엑스포메이트", ld_json(ld)) + header(slug) + body + footer() + mobile_bar("건당 150만 원부터") + PRIVACY_MODAL + scripts()


# ---------------------------------------------------------------------------
# 4) 해외기업 한국 대리참관·방한 의전
# ---------------------------------------------------------------------------
def page_korea_concierge():
    slug = "korea-concierge"
    path = f"/{slug}/"
    url = BASE + path
    title = "해외기업 한국 대리참관·방한 의전 | COEX·KINTEX·BEXCO 대리참관·순차통역 — 엑스포메이트"
    desc = ("해외 기업을 위한 한국 현장 서비스. COEX·KINTEX·BEXCO 전시회 대리참관(부스 방문·자료·명함·사진·영상·요약 리포트)과 "
            "방한 의전(공항 안내·공장·본사 동행·순차통역·회의록). 일 70만~100만 원, VAT·실비 별도.")
    keywords = "한국 전시회 대리참관, 방한 의전, 코엑스 대리참관, 킨텍스 대리참관, 벡스코 대리참관, 순차통역, 해외기업 한국 방문, Korea proxy booth visit, Korea visit concierge"

    faqs = [
        ("한국어를 못 해도 의전이 되나요?",
         "네. 순차통역으로 회의와 현장 안내를 도와드립니다. 주요 언어는 영어·중국어·일본어·아랍어입니다."),
        ("하루 일정에 전시회와 방문을 함께 넣을 수 있나요?",
         "가능합니다. 다만 이동 거리와 일정에 맞춰 범위를 조정하며, 사전 상담에서 하루 동선을 정합니다."),
        ("요금에 입장료와 교통비가 포함되나요?",
         "아니요. 일 70만~100만 원은 서비스 요금이며(VAT 별도), 입장료·교통·숙박·식비 등 실비는 별도입니다."),
        ("공장 방문 시 사진 촬영은 되나요?",
         "공장마다 촬영 금지 구역이 있어 방문 전에 미리 확인합니다. 촬영 가능한 범위 안에서 사진과 영상을 남깁니다."),
        ("해외 결제는 어떻게 하나요?",
         "카드 결제나 송금으로 진행하며, 통화와 금액은 계약 전에 안내드립니다."),
        ("최소 하루만 쓸 수 있나요?",
         "하루 단위로 신청하실 수 있습니다. 여러 날 일정은 범위별로 협의합니다."),
    ]

    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": "해외기업 한국 대리참관·방한 의전", "description": desc,
             "inLanguage": ["ko-KR", "en"], "isPartOf": {"@id": BASE + "/#website"}},
            {"@type": "Service", "@id": url + "#service", "name": "해외기업 한국 대리참관·방한 의전",
             "serviceType": "한국 전시회 대리참관 및 방한 의전", "url": url, "description": desc,
             "provider": {"@id": BASE + "/#org"},
             "areaServed": {"@type": "Country", "name": "대한민국"},
             "availableLanguage": ["ko", "en", "zh", "ja", "ar"],
             "audience": {"@type": "BusinessAudience", "name": "한국 전시회 참관·방한 방문이 필요한 해외 기업"},
             "offers": {"@type": "Offer", "priceCurrency": "KRW", "url": url + "#inquiry",
                        "description": "일 70만~100만 원, VAT·실비 별도 (약 USD 490~700)",
                        "priceSpecification": {"@type": "PriceSpecification", "minPrice": 700000, "maxPrice": 1000000,
                                               "priceCurrency": "KRW", "valueAddedTaxIncluded": False}}},
            org_node(),
            breadcrumb_ld(url, "해외기업 한국 대리참관·방한 의전"),
            faq_ld(url, faqs),
        ],
    }

    fields = "\n".join([
        field_text("f-company", "회사명 / Company", "회사명", True, placeholder="Company name", autocomplete="organization"),
        field_text("f-name", "담당자명 / Contact name", "담당자명", True, placeholder="Your name", autocomplete="name"),
        field_text("f-email", "이메일 / Email", "이메일", True, type_="email", placeholder="name@company.com", autocomplete="email"),
        field_text("f-phone", "연락처 / Phone", "연락처", False, type_="tel", placeholder="+1 000 000 0000", autocomplete="tel"),
        field_text("f-country", "국가 / Country", "국가", False, placeholder="예: United States"),
        field_select("f-need", "필요한 서비스 / Service needed", "필요한 서비스",
                     ["한국 전시회 대리참관", "방한 의전", "둘 다", "아직 정하지 않음"], False, True),
        field_text("f-dates", "희망 일정 / Preferred dates", "희망 일정", False, placeholder="예: 2027-02-10 ~ 02-12", wide=True),
        field_textarea("f-message", "문의 내용 / Message", "요청사항", "전시회명·방문처·참석 인원·통역 언어 등을 적어 주세요."),
    ])

    body = f"""<main>
  <!-- HERO -->
  <section class="sp-hero">
    <div class="container sp-hero-grid">
      <div class="sp-hero-copy">
        <p class="eyebrow"><span class="dot"></span> 신규 서비스 · 해외기업 한국 대리참관·방한 의전</p>
        <h1>한국 전시회도, 공장 방문도<br><span class="hl">한국에 있는 우리 팀</span>이<br>함께 움직입니다</h1>
        <p class="sp-lead">코엑스·킨텍스·벡스코 전시회를 대신 참관하거나, 한국의 공장·본사·파트너를 방문할 때 동행과 순차통역까지 맡습니다. 해외 기업이 한국에서 겪는 일정과 언어의 벽을 옆에서 풀어 드립니다.</p>
        <div class="sp-actions">
          <a class="btn btn-primary btn-lg" href="#inquiry">문의하기</a>
          <a class="btn btn-ghost btn-lg" href="#en" lang="en">English</a>
          <a class="btn btn-ghost btn-lg" href="mailto:info@expomate.co.kr">이메일 문의</a>
        </div>
        <ul class="sp-facts" aria-label="핵심 요약">
          <li><strong>2가지</strong><span>대리참관 · 방한 의전</span></li>
          <li><strong>일 70만~100만 원</strong><span>VAT·실비 별도 · 약 USD 490~700</span></li>
          <li><strong>COEX·KINTEX·BEXCO</strong><span>주요 전시장</span></li>
        </ul>
      </div>
      <figure class="sp-visual">
        <img src="../assets/consulting.jpg" width="1200" height="900" alt="밝은 회의실에서 한국 담당자와 해외 기업 담당자가 마주 앉아 상담하는 모습" fetchpriority="high">
        <figcaption class="sp-chip">
          <span>한국 대리참관 · 방한 의전</span>
          <strong>일 700,000~1,000,000원</strong>
          <small>VAT·실비 별도 · 약 USD 490~700</small>
        </figcaption>
      </figure>
    </div>
  </section>

  <!-- 두 가지 옵션 -->
  <section class="sp-section" aria-labelledby="option-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 2가지 옵션 · 해외 기업(인바운드)</p>
        <h2 id="option-title">한국 전시회 대리참관, 방한 의전</h2>
        <p>해외에서 오지 않고 한국 전시회를 보는 방법과, 직접 방한했을 때 함께 움직이는 방법이 있습니다. 한 일정에 두 가지를 함께 넣을 수도 있습니다.</p>
      </div>
      <div class="sp-cards sp-cards--2">
        <article class="sp-card">
          <span class="sp-kicker">옵션 1 · 한국 전시회 대리참관</span>
          <h3>전시회를 대신 보고, 정리해 드립니다</h3>
          <p>해외에서 방한하지 않고도 한국의 전시회를 직접 보는 것처럼 정리해 드립니다.</p>
          <ul class="sp-list">
            <li><strong>부스 방문</strong> — 보고 싶은 부스와 기업을 동선에 맞춰 방문합니다.</li>
            <li><strong>자료·명함 수거</strong> — 브로슈어·카탈로그와 담당자 명함을 모읍니다.</li>
            <li><strong>사진·영상</strong> — 부스와 제품, 현장 분위기를 사진과 영상으로 담습니다.</li>
            <li><strong>요약 리포트</strong> — 보고 내용을 요약 리포트로 정리해 전달합니다.</li>
          </ul>
          <p class="sp-meta">주요 전시장: COEX · KINTEX · BEXCO</p>
        </article>
        <article class="sp-card">
          <span class="sp-kicker">옵션 2 · 방한 의전</span>
          <h3>한국에 오시면, 처음부터 끝까지 함께합니다</h3>
          <p>한국을 방문할 때 공항부터 공장·파트너 방문까지 동행합니다.</p>
          <ul class="sp-list">
            <li><strong>공항 안내</strong> — 공항 도착부터 첫 일정까지 안내합니다.</li>
            <li><strong>공장·본사 동행</strong> — 공장, 본사, 파트너사를 함께 방문합니다.</li>
            <li><strong>순차통역</strong> — 회의와 상담에서 순차통역을 맡습니다.</li>
            <li><strong>회의록</strong> — 미팅 내용과 후속 할 일을 회의록으로 정리합니다.</li>
          </ul>
          <p class="sp-meta">주요 언어: 영어 · 중국어 · 일본어 · 아랍어</p>
        </article>
      </div>
    </div>
  </section>

  <!-- 대상 고객 -->
  <section class="sp-section is-alt" aria-labelledby="target-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 대상 고객</p>
        <h2 id="target-title">이런 해외 기업에 맞습니다</h2>
        <p>한국 전시회를 보거나, 한국 파트너·공장을 방문하려는 해외 기업을 위한 서비스입니다.</p>
      </div>
      <div class="sp-cards">
        <article class="sp-card">
          <span class="sp-num">01</span>
          <h3>한국 전시회에 직접 오기 어려운 기업</h3>
          <p>코엑스·킨텍스·벡스코에서 열리는 전시회를 대신 참관하고 결과를 받고 싶습니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">02</span>
          <h3>한국의 공장·파트너를 방문하려는 기업</h3>
          <p>방문 일정과 통역, 현장 동행이 필요합니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">03</span>
          <h3>영어·중국어·일본어·아랍어권 기업</h3>
          <p>한국어가 익숙하지 않아도 미팅과 현장 확인을 매끄럽게 진행하고 싶습니다.</p>
        </article>
      </div>
    </div>
  </section>

  <!-- 기준 요금 -->
  <section class="sp-section" id="pricing" aria-labelledby="price-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 기준 요금</p>
        <h2 id="price-title">일 70만~100만 원, 범위에 따라 안내</h2>
        <p>하루 단위 서비스 기준입니다. 일정과 이동 거리, 통역 언어에 따라 범위를 정하고, 해외 결제는 USD로도 안내드립니다.</p>
      </div>
      <div class="sp-price-grid">
        <article class="sp-price-card">
          <span class="price-tag">일 기준</span>
          <h3>한국 대리참관 · 방한 의전</h3>
          <p class="price"><strong>700,000~1,000,000</strong><span>원</span><small>일 · VAT 별도</small></p>
          <p class="price-for">약 USD 490~700 / 일 · 환율에 따라 달라질 수 있음 · 실비 별도</p>
          <ul class="sp-list">
            <li>한국 전시회 대리참관 (부스 방문·자료 수거·사진·영상·요약 리포트)</li>
            <li>방한 의전 (공항 안내·공장·본사 동행·순차통역·회의록)</li>
            <li>일일 일정과 동선을 함께 정리</li>
            <li>영어·중국어·일본어·아랍어 통역</li>
          </ul>
        </article>
        <aside class="sp-price-side">
          <h3>요금에 포함되지 않는 것</h3>
          <p>표시 금액은 서비스 요금입니다. 아래 실비는 별도로 안내드립니다.</p>
          <ul class="sp-list">
            <li>전시회 입장료</li>
            <li>교통·숙박·식비 등 현장 실비</li>
            <li>항공권</li>
            <li>계약·가격 협상 대행</li>
          </ul>
          <div class="sp-actions">
            <a class="btn btn-primary" href="#inquiry">문의하기</a>
            <a class="btn btn-ghost" href="mailto:info@expomate.co.kr">이메일 문의</a>
          </div>
        </aside>
      </div>
    </div>
  </section>

  <!-- FAQ -->
  <section class="sp-section is-alt" id="faq" aria-labelledby="faq-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> FAQ</p>
        <h2 id="faq-title">자주 묻는 질문</h2>
      </div>
      <div class="faq-wrap">
        <div class="faq-list">
{faq_block(faqs)}
        </div>
      </div>
    </div>
  </section>

  <!-- ENGLISH -->
  <section class="sp-section sp-en" id="en" lang="en" aria-labelledby="en-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> For international companies</p>
        <h2 id="en-title">Korea proxy booth visits &amp; visit concierge</h2>
        <p class="sp-lead">Whether you cannot fly to Korea or need a hand while you are here, our Korea-based team covers both: proxy booth visits at COEX, KINTEX and BEXCO, and on-the-ground visits with an interpreter.</p>
      </div>
      <div class="sp-cards sp-cards--2">
        <article class="sp-card">
          <span class="sp-kicker">Option 1 · Proxy booth visits</span>
          <h3>Korean exhibitions, visited for you</h3>
          <p>We visit the booths you choose and bring back materials, business cards, photos, videos and a summary report.</p>
          <ul class="sp-list">
            <li>Booth visits following your list</li>
            <li>Brochures, catalogues and business cards</li>
            <li>Photos and short videos</li>
            <li>Summary report</li>
          </ul>
        </article>
        <article class="sp-card">
          <span class="sp-kicker">Option 2 · Visit concierge</span>
          <h3>Korea visit support, from arrival to meetings</h3>
          <p>When you come to Korea, we stay with you from the airport to factory and partner visits.</p>
          <ul class="sp-list">
            <li>Airport arrival assistance</li>
            <li>Factory, HQ and partner visits</li>
            <li>Consecutive interpretation</li>
            <li>Meeting minutes</li>
          </ul>
        </article>
      </div>
      <div class="sp-en-price">
        <p><strong>KRW 700,000 – 1,000,000 per day</strong> (approx. USD 490 – 700; VAT and expenses excluded).</p>
        <p>Expenses such as exhibition entry, transport, accommodation and meals are charged separately. One-day service minimum; multi-day itineraries are quoted on request. Exchange rates may affect the USD figure.</p>
      </div>
      <div class="sp-actions">
        <a class="btn btn-primary btn-lg" href="mailto:info@expomate.co.kr?subject=Korea%20proxy%20visit%20enquiry">Email us</a>
        <a class="btn btn-ghost btn-lg" href="#inquiry">Send an enquiry</a>
      </div>
    </div>
  </section>
"""
    body += inquiry_section(
        "필요한 서비스와 일정만 알려 주십시오.",
        "<p>아래 양식을 보내주시면 영업일 기준 1일 안에 담당자가 연락드립니다. 이메일로 먼저 보내셔도 됩니다.</p>",
        "concierge-form", "한국 대리참관·방한 의전 문의", "한국 대리참관·방한 의전 문의", fields,
        "영업일 기준 1일 안에 이메일 또는 연락처로 답변드립니다. 문의만으로 결제되지 않습니다.",
    )
    body += related_block(slug)
    body += "</main>\n"

    return head(title, desc, keywords, path, "/assets/consulting.jpg",
                "해외기업 한국 대리참관·방한 의전 — 엑스포메이트", ld_json(ld)) + header(slug) + body + footer() + mobile_bar("일 70만~100만 원") + PRIVACY_MODAL + scripts()


PAGES = {
    "follow-up-sales": page_follow_up,
    "local-branch": page_local_branch,
    "factory-audit": page_factory_audit,
    "korea-concierge": page_korea_concierge,
}


def main():
    for slug, fn in PAGES.items():
        out = ROOT / slug / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(fn(), encoding="utf-8")
        print("written", out.relative_to(ROOT), out.stat().st_size)


if __name__ == "__main__":
    main()
