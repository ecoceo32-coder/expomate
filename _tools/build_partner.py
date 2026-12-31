#!/usr/bin/env python3
"""엑스포메이트 현장 대행 파트너 모집 페이지 빌드 스크립트.

- partner/index.html : 현장 대행 파트너 모집 (해외 70% · 국내 50%, 지원 체크 폼)

공통 헤더/푸터/CI 는 build_services.py 의 템플릿을 그대로 쓴다.
사용:  python3 _tools/build_partner.py
"""
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_services as bs  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BASE = bs.BASE
VER = "20261231a"

PAGE_URL = BASE + "/partner/"
TITLE = "현장 대행 파트너 모집 | 해외 70% · 국내 50% — 엑스포메이트"
DESC = ("해외 거주·국내 거주 현장 대행 파트너를 상시 모집합니다. 해외 바이어 발굴·영업, 현지 지사 대행, "
        "공장 실사·소싱, 한국 대리참관·의전 4개 서비스의 파트너 지급률은 해외 70%, 국내 50%. "
        "체크 폼 한 번으로 지원하세요.")
KEYWORDS = ("파트너 모집, 현장 대행 파트너, 해외 파트너 모집, 통역사 파트너, 전시회 코디 파트너, "
            "현지 지사 대행, 공장 실사, 한국 대리참관, 엑스포메이트")
OG_TITLE = "현장 대행 파트너 모집 — 해외 70% · 국내 50% · 상시 모집"

FORM_ENDPOINT = "https://script.google.com/macros/s/AKfycbzUdCHz-QzJ_j--yq1klr6GLsvODcN6lSFvLZ2AtEyr4Tjj36pgZISmFRJFI0fgggoC/exec"


def esc(s):
    return html.escape(s, quote=True)


FAQS = [
    ("어떤 서비스에 지원해야 할지 모르겠습니다.",
     "체크 폼에서 가능한 서비스를 여러 개 함께 체크하시면 됩니다. 국가·도시와 언어, 경력을 보고 담당자가 가능한 서비스를 함께 안내드립니다."),
    ("지급 금액은 어떻게 정해지나요?",
     "이 페이지에 적힌 고객 판매가(VAT 별도)를 기준으로 해외 서비스는 70%, 국내 서비스는 50%가 파트너 지급 금액입니다. 세부 정산 일정과 방법은 등록 후 담당자가 안내드립니다."),
    ("표시된 지급 금액과 가능 여부를 왜 체크하나요?",
     "가능으로 답하신 분을 우선해서 매칭합니다. 불가로 답하셔도 지원은 접수되며, 다른 조건이 맞으면 가능한 범위를 확인해 안내드립니다."),
    ("해외에 살아야만 지원할 수 있나요?",
     "해외 서비스 세 가지는 해당 국가·도시에 거주하거나 그 지역에서 현장 활동이 가능한 분을 찾습니다. 한국 대리참관·방한 의전은 한국에 거주하는 분이 대상입니다."),
    ("번역만 가능한데 지원해도 되나요?",
     "네. 통역·코디·현지 지사·공장 실사는 가능한 것만 체크하시면 됩니다. 번역만 가능한 분도 지원하실 수 있고, 가능한 범위를 함께 안내드립니다."),
    ("경력이 짧아도 되나요?",
     "경력은 간단히 적어 주시면 됩니다. 전시회 코디·통역, 해외영업, 무역·소싱, 공장·품질 실무 경험이 있으면 더 좋고, 경력이 짧아도 지원하실 수 있습니다."),
    ("한 달에 시간을 얼마나 내야 하나요?",
     "현지 지사 대행은 월 20시간 기준이고, 나머지 서비스는 건별 일정에 맞춰 협의합니다. 월 가용 시간에 맞는 일만 안내드립니다."),
    ("매칭 건수나 수익은 정해져 있나요?",
     "고객 요청과 일정에 따라 매칭되며, 건수나 수익을 보장하지 않습니다. 가능한 일정과 범위를 확인해 안내드립니다."),
    ("공장 실사는 품질 인증을 해 주는 건가요?",
     "아니요. 공장 실사는 품질 인증이나 보증이 아니라 현장 실재·시설 확인과 보고서 제공입니다. 인증이나 합격 판정은 하지 않습니다."),
    ("지원과 등록에 비용이 있나요?",
     "아니요. 지원과 등록에는 비용이 들지 않습니다. 한번 등록해 두면 일이 들어올 때마다 계속 연결됩니다."),
]


def faq_html():
    rows = []
    for q, a in FAQS:
        rows.append(
            f"""        <details class="faq-item">
          <summary><span>{esc(q)}</span><span class="faq-icon" aria-hidden="true"></span></summary>
          <div class="faq-answer"><p>{esc(a)}</p></div>
        </details>"""
        )
    return "\n".join(rows)


PAYOUT_ROWS = [
    # (서비스명, 상세, 상세링크, 고객 판매가, 고객 판매가 부가, 파트너 지급, 지급률, 국내 여부)
    ("해외 바이어 발굴·영업 대행", "바이어 50곳 조사 (1회)", "/follow-up-sales/", "100만 원", "", "70만 원", "해외 70%", False),
    ("해외 바이어 발굴·영업 대행", "바이어 100곳 조사 + 1차 접촉 (1회)", "/follow-up-sales/", "200만 원", "", "140만 원", "해외 70%", False),
    ("해외 바이어 발굴·영업 대행", "월간 해외영업·전시회 후속 대행 (월)", "/follow-up-sales/", "300만 원", "", "210만 원", "해외 70%", False),
    ("월 구독형 현지 지사 대행", "월 20시간 기준", "/local-branch/", "월 120만 원", "", "월 84만 원", "해외 70%", False),
    ("해외 공장 실사·제품 소싱 대행", "건당 1회성 현장 확인", "/factory-audit/", "건당 150만~500만 원", "", "105만~350만 원", "해외 70%", False),
    ("해외기업 한국 대리참관·방한 의전", "일 기준", "/korea-concierge/", "일 70만~100만 원", "약 USD 490~700", "일 35만~50만 원", "국내 50%", True),
]


def payout_table():
    rows = []
    for name, detail, href, price, price_note, pay, rate, is_kr in PAYOUT_ROWS:
        note_html = f"<small>{esc(price_note)}</small>" if price_note else ""
        rate_cls = "pt-rate is-kr" if is_kr else "pt-rate"
        rows.append(
            f"""            <tr>
              <th scope="row"><a href="{href}">{esc(name)}</a><small>{esc(detail)}</small></th>
              <td>{esc(price)}{note_html}</td>
              <td><strong>{esc(pay)}</strong></td>
              <td><span class="{rate_cls}">{esc(rate)}</span></td>
            </tr>"""
        )
    return "\n".join(rows)


SERVICE_CARDS = [
    ("/follow-up-sales/", "해외 70% · 70·140·210만 원", "해외 바이어 발굴·영업 대행",
     "해외 바이어 후보 조사, 현지어 영업 메일, 화상미팅 일정 잡기, 전시회 명함 후속 관리까지 온라인으로 진행합니다. 자세히 보기"),
    ("/local-branch/", "해외 70% · 월 84만 원", "월 구독형 현지 지사 대행",
     "미국·일본·싱가포르·아랍에미리트 거점에서 월 20시간, 샘플 전달·매장 방문·거래처 현장 확인·월간 보고서를 맡습니다. 자세히 보기"),
    ("/factory-audit/", "해외 70% · 105만~350만 원", "해외 공장 실사·제품 소싱 대행",
     "계약·송금 전에 공장·사무실의 실재와 시설을 직접 확인하고 사진·영상·실사 보고서를 정리합니다. 자세히 보기"),
    ("/korea-concierge/", "국내 50% · 일 35만~50만 원", "해외기업 한국 대리참관·방한 의전",
     "COEX·KINTEX·BEXCO 대리참관과 공항 안내·공장 동행·순차통역·회의록을 맡습니다. 자세히 보기"),
]


def related_cards():
    out = []
    for href, tag, name, desc in SERVICE_CARDS:
        out.append(
            f"""        <a class="sp-related-card" href="{href}">
          <span>{esc(tag)}</span>
          <strong>{esc(name)}</strong>
          <small>{esc(desc)}</small>
        </a>"""
        )
    return "\n".join(out)


def privacy_modal():
    return """<!-- 개인정보 모달 -->
<div class="modal" id="privacy-modal" hidden>
  <div class="modal-backdrop" data-close></div>
  <div class="modal-dialog" role="dialog" aria-modal="true" aria-labelledby="privacy-title">
    <div class="modal-head">
      <h3 id="privacy-title">개인정보 수집·이용 동의</h3>
      <button type="button" class="modal-close" data-close aria-label="닫기">×</button>
    </div>
    <div class="modal-content">
      <h4>수집 항목</h4>
      <p>이름, 이메일, 국가·도시, 가능 서비스, 가능 언어, 경력, 월 가용 시간, 표시된 지급 금액 가능 여부, 유입 경로.</p>
      <h4>이용 목적</h4>
      <p>파트너 지원 접수, 상담과 회신, 파트너 등록과 고객 요청 매칭 안내.</p>
      <h4>보유 기간</h4>
      <p>수집일로부터 <strong>6개월</strong> 후 지체 없이 파기합니다. 관련 법령에 보존 의무가 있는 경우 해당 기간 동안 보관합니다.</p>
      <h4>동의 거부</h4>
      <p>동의를 거부할 수 있으며, 이 경우 지원 접수와 상담이 제한됩니다.</p>
      <p class="modal-small">개인정보 관련 문의는 이메일(info@expomate.co.kr)로 주십시오.</p>
    </div>
    <div class="modal-foot"><button type="button" class="btn btn-outline" data-close>확인</button></div>
  </div>
</div>"""


def partner_form():
    ep = FORM_ENDPOINT
    return f"""        <form id="partner-form" data-partner-form data-site="expomate" data-form-name="파트너 지원" data-mail-subject="[엑스포메이트] 파트너 지원" action="{ep}" method="POST" novalidate>
          <input type="text" name="_gotcha" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true" data-spam-trap>
          <input type="text" name="_honey" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true" data-spam-trap>

          <div class="form-grid">
            <div class="form-field">
              <label for="p-name">이름 <span class="req">*</span></label>
              <input type="text" id="p-name" name="이름" required autocomplete="name" placeholder="홍길동">
            </div>
            <div class="form-field">
              <label for="p-email">이메일 <span class="req">*</span></label>
              <input type="email" id="p-email" name="이메일" required autocomplete="email" placeholder="name@example.com">
            </div>
            <div class="form-field form-field-wide">
              <label for="p-location">국가·도시 <span class="req">*</span></label>
              <input type="text" id="p-location" name="국가·도시" required autocomplete="off" placeholder="예: 미국 라스베이거스 / 한국 서울">
            </div>
            <div class="form-field">
              <label for="p-langs">가능 언어 <span class="req">*</span></label>
              <input type="text" id="p-langs" name="언어" required autocomplete="off" placeholder="예: 한국어·영어·일본어">
            </div>
            <div class="form-field">
              <label for="p-hours">월 가용 시간 <span class="req">*</span></label>
              <select id="p-hours" name="월 가용 시간" required>
                <option value="">선택해 주세요</option>
                <option value="월 10시간 미만">월 10시간 미만</option>
                <option value="월 10~20시간">월 10~20시간</option>
                <option value="월 20~40시간">월 20~40시간</option>
                <option value="월 40시간 이상">월 40시간 이상</option>
                <option value="협의 가능">협의 가능</option>
              </select>
            </div>
            <div class="form-field form-field-wide">
              <label for="p-career">경력 (간단히) <span class="opt">선택</span></label>
              <textarea id="p-career" name="경력" rows="2" placeholder="예: 전시회 코디 3년, 한영 통역 5년. 없으면 비워 두셔도 됩니다."></textarea>
            </div>

            <fieldset class="pt-fieldset form-field-wide">
              <legend>가능한 서비스 <span class="req">*</span> <span class="opt">여러 개 체크 가능</span></legend>
              <div class="pt-choices">
                <label class="pt-choice">
                  <input type="checkbox" name="_services" value="해외 바이어 후속영업 대행">
                  <span><strong>해외 바이어 후속영업 대행</strong><small>해외 바이어 발굴·영업 · 해외 70% · 1건 70·140·210만 원</small></span>
                </label>
                <label class="pt-choice">
                  <input type="checkbox" name="_services" value="현지 지사 대행">
                  <span><strong>현지 지사 대행 (월 구독)</strong><small>월 20시간 · 해외 70% · 월 84만 원</small></span>
                </label>
                <label class="pt-choice">
                  <input type="checkbox" name="_services" value="공장 실사·소싱 대행">
                  <span><strong>공장 실사·소싱 대행</strong><small>건당 1회성 · 해외 70% · 105만~350만 원</small></span>
                </label>
                <label class="pt-choice">
                  <input type="checkbox" name="_services" value="한국 대리참관·의전">
                  <span><strong>한국 대리참관·의전</strong><small>방한 의전 포함 · 국내 50% · 일 35만~50만 원</small></span>
                </label>
              </div>
              <input type="hidden" name="가능 서비스" value="">
              <p class="pt-hint">통역·코디·현지 지사·공장 실사는 가능한 것만 체크해 주세요. 통역·코디 경험이 없어도 번역만 가능하시면 지원하실 수 있습니다.</p>
            </fieldset>

            <fieldset class="pt-fieldset form-field-wide">
              <legend>표시된 지급 금액(해외 70%·국내 50%)으로 가능한가요? <span class="req">*</span></legend>
              <div class="pt-radio-row">
                <label class="pt-choice">
                  <input type="radio" name="_partner_pay" value="가능" required>
                  <span><strong>가능</strong><small>표시된 지급 금액으로 진행할 수 있습니다</small></span>
                </label>
                <label class="pt-choice">
                  <input type="radio" name="_partner_pay" value="불가">
                  <span><strong>불가</strong><small>표시된 금액으로는 어렵습니다</small></span>
                </label>
              </div>
              <input type="hidden" name="지급 금액 가능 여부" value="">
              <p class="pt-hint">가능으로 답하신 분을 우선 매칭합니다. 불가로 답하셔도 지원은 접수됩니다.</p>
            </fieldset>
          </div>

          <label class="check">
            <input type="checkbox" name="개인정보 수집·이용 동의" value="동의" required>
            <span><strong>[필수]</strong> 파트너 지원을 위한 개인정보 수집·이용에 동의합니다. (지원 접수·상담 목적, 6개월 보관 후 파기) <button type="button" class="link-btn" data-modal-open="#privacy-modal">내용 보기</button></span>
          </label>

          <button type="submit" class="btn btn-primary btn-lg btn-block">파트너 지원하기</button>
          <p class="form-note" role="status">영업일 기준 1일 안에 이메일로 답변드립니다. 지원만으로 결제되지 않습니다.</p>
          <div class="form-fallback" hidden>
            <p>자동 전송이 확인되지 않으면 아래 이메일로도 보내실 수 있습니다.</p>
            <p class="form-fallback-links">
              <a class="btn btn-ghost btn-sm" data-partner-mail href="mailto:info@expomate.co.kr">이메일로 지원서 보내기</a>
            </p>
          </div>
        </form>
        <div class="sp-success" data-partner-success role="status" hidden>
          지원서가 접수되었습니다. 영업일 기준 1일 안에 <strong data-partner-email></strong>로 담당자가 직접 연락드리겠습니다.<br>
          <button type="button" class="link-btn" data-partner-reset style="margin-top:8px">다른 지원서 보내기</button>
        </div>"""


def mobile_bar():
    return """<!-- 모바일 하단 고정 CTA -->
<div class="mobile-bar">
  <a class="mobile-bar-mail" href="mailto:info@expomate.co.kr" aria-label="이메일 문의">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5.5A1.5 1.5 0 0 1 4.5 4h15A1.5 1.5 0 0 1 21 5.5v13a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18.5v-13zm2.3.5 6.7 4.8L18.7 6H5.3zM19 7.9l-6.4 4.6a1 1 0 0 1-1.2 0L5 7.9V18h14V7.9z"/></svg>
  </a>
  <a class="btn btn-primary btn-block" href="#apply">파트너 지원하기 <span>해외 70% · 국내 50%</span></a>
</div>"""


def scripts():
    return f"""<script src="../assets/js/i18n.js?v=20261231b" defer></script>
<script src="../assets/js/intake.js?v=20261215a" defer></script>
<script src="../assets/js/main.js?v=20261231b" defer></script>
<script src="../assets/js/partner-form.js?v={VER}" defer></script>
</body>
</html>
"""


def ld_json():
    faq_ld = bs.faq_ld(PAGE_URL, FAQS)
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "@id": PAGE_URL + "#webpage",
                "url": PAGE_URL,
                "name": "현장 대행 파트너 모집",
                "description": DESC,
                "inLanguage": "ko-KR",
                "isPartOf": {"@id": BASE + "/#website"},
                "breadcrumb": {"@id": PAGE_URL + "#breadcrumb"},
                "primaryImageOfPage": {
                    "@type": "ImageObject",
                    "url": BASE + "/assets/hero.jpg",
                },
            },
            bs.org_node(),
            bs.breadcrumb_ld(PAGE_URL, "파트너 모집"),
            faq_ld,
        ],
    }
    return bs.ld_json(ld)


def page():
    body = f"""
<main>
  <!-- HERO -->
  <section class="sp-hero">
    <div class="container sp-hero-grid">
      <div class="sp-hero-copy">
        <p class="eyebrow"><span class="dot"></span> 파트너 모집 · 해외 70% · 국내 50%</p>
        <h1>전시회 시즌이 끝나면,<br><span class="hl">다음 일은 어디서</span><br>찾으셨나요?</h1>
        <p class="sp-lead">통역·코디 일은 시즌에 몰리고, 한 건이 끝나면 또 처음부터 구해야 했습니다. 해외 거주·국내 거주 현장 대행 파트너를 상시 모집합니다. 지금 계신 곳에서 이어서 맡을 수 있는 네 가지 서비스와 파트너 지급 금액을 확인해 보세요.</p>
        <div class="sp-actions">
          <a class="btn btn-primary btn-lg" href="#apply">지원 체크 폼 열기</a>
          <a class="btn btn-ghost btn-lg" href="#services">4개 서비스·지급 금액 보기</a>
        </div>
        <ul class="sp-facts" aria-label="핵심 요약">
          <li><strong>해외 70% · 국내 50%</strong><span>파트너 지급률</span></li>
          <li><strong>4개 서비스</strong><span>후속영업·현지 지사·공장 실사·한국 의전</span></li>
          <li><strong>상시 모집</strong><span>체크 폼 한 번으로 지원</span></li>
        </ul>
      </div>
      <figure class="sp-visual">
        <img src="../assets/hero.jpg" width="1536" height="1024" alt="밝은 전시장에서 비즈니스 관계자들이 부스 사이를 오가는 모습" fetchpriority="high">
        <figcaption class="sp-chip">
          <span>파트너 모집 · 상시</span>
          <strong>해외 70% · 국내 50%</strong>
          <small>해외 거주·국내 거주 현장 대행 파트너</small>
        </figcaption>
      </figure>
    </div>
  </section>

  <!-- 왜 지금인가 -->
  <section class="sp-section is-alt" id="why" aria-labelledby="why-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 왜 지금인가</p>
        <h2 id="why-title">현장 경험은 쌓이는데,<br class="pc-only">그 경험을 이어 줄 자리가 없었습니다</h2>
        <p>전시회 통역·코디는 행사가 몰릴 때만 일이 들어옵니다. 한 건이 끝나면 다음 일을 또 찾아야 하고, 해외에 사는 분일수록 믿을 만한 거래처를 새로 만들기가 쉽지 않습니다. 엑스포메이트의 네 가지 서비스는 그 경험을 이어서 쓸 수 있는 자리입니다.</p>
      </div>
      <div class="sp-cards">
        <article class="sp-card">
          <span class="sp-num">01</span>
          <h3>시즌이 끝나면 일이 끊기는 분</h3>
          <p>전시회가 몰리는 철이 지나면 다음 일정이 없습니다. 시즌 밖에도 이어지는 해외 영업·지사 대행·공장 실사 일을 연결해 드립니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">02</span>
          <h3>해외에 살면서 한국 기업과 일하고 싶은 분</h3>
          <p>그 도시에 이미 살고 있다는 점이 가장 큰 강점입니다. 한국 기업의 해외 현장 일을 그 지역에서 맡아 주십니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">03</span>
          <h3>국내에서 방한 기업 응대를 찾는 분</h3>
          <p>한국을 찾는 해외 기업의 전시회 대리참관과 방한 의전을 함께합니다. 외국어가 되면 더 좋습니다.</p>
        </article>
      </div>
    </div>
  </section>

  <!-- 모집 대상 · 지급 금액 -->
  <section class="sp-section" id="services" aria-labelledby="services-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 모집 대상 · 파트너 지급</p>
        <h2 id="services-title">네 가지 서비스,<br class="pc-only">지급 금액은 이렇게 됩니다</h2>
        <p>고객 판매가(VAT 별도)를 기준으로 해외 서비스는 70%, 국내 서비스는 50%를 파트너 지급 금액으로 드립니다. 아래 표의 금액이 파트너에게 드리는 금액입니다.</p>
      </div>
      <div class="pt-table-scroll">
        <table class="pt-table">
          <thead>
            <tr>
              <th scope="col">서비스</th>
              <th scope="col">고객 판매가 (VAT 별도)</th>
              <th scope="col">파트너 지급 금액</th>
              <th scope="col">지급률</th>
            </tr>
          </thead>
          <tbody>
{payout_table()}
          </tbody>
        </table>
      </div>
      <div class="sp-note">
        <strong>꼭 확인해 주세요</strong>
        <ul>
          <li>표의 지급 금액은 고객 판매가(VAT 별도) 기준입니다. 세부 정산 일정과 방법은 등록 후 담당자가 안내드립니다.</li>
          <li>해외 서비스 세 가지는 해당 국가·도시에 거주하거나 그 지역에서 현장 활동이 가능한 파트너, 한국 대리참관·방한 의전은 한국에 거주하는 파트너가 맡습니다.</li>
          <li>공장 실사는 품질 인증이나 보증이 아니라 현장 실재·시설 확인과 보고서 제공입니다.</li>
          <li>매칭 건수나 수익을 보장하지 않습니다. 고객 요청과 일정에 맞는 파트너에게 연결해 드립니다.</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- 지원 자격 -->
  <section class="sp-section is-alt" id="eligibility" aria-labelledby="eligibility-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 지원 자격</p>
        <h2 id="eligibility-title">이런 분이면 바로 지원하실 수 있습니다</h2>
        <p>네 가지 조건을 확인해 주세요. 아래에 다 해당하지 않아도 체크 폼에 적어 주시면 가능한 서비스를 함께 찾아드립니다.</p>
      </div>
      <div class="sp-cards sp-cards--4">
        <article class="sp-card">
          <span class="sp-num">01</span>
          <h3>거주·활동 지역</h3>
          <p>해외 서비스는 해당 국가·도시에 살고 있거나 그 지역에서 현장 활동이 가능해야 합니다. 한국 대리참관·방한 의전은 한국 거주 파트너가 맡습니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">02</span>
          <h3>가능 언어</h3>
          <p>현지 언어로 연락·통역·미팅이 가능해야 합니다. 영어·중국어·일본어·아랍어 등 가능한 언어를 적어 주세요. 번역만 가능한 분도 지원하실 수 있습니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">03</span>
          <h3>경력</h3>
          <p>전시회 코디·통역, 해외영업·마케팅, 무역·소싱, 공장·품질 실무 경험이 있으면 좋습니다. 경력이 짧아도 지원하실 수 있습니다.</p>
        </article>
        <article class="sp-card">
          <span class="sp-num">04</span>
          <h3>월 가용 시간</h3>
          <p>현지 지사 대행은 월 20시간 기준입니다. 나머지 서비스는 건별 일정에 맞춰 협의합니다. 한 달에 쓸 수 있는 시간을 적어 주세요.</p>
        </article>
      </div>
    </div>
  </section>

  <!-- 진행 절차 -->
  <section class="sp-section" id="process" aria-labelledby="process-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 진행 절차</p>
        <h2 id="process-title">지원은 체크 폼 한 번,<br class="pc-only">진행은 네 단계입니다</h2>
        <p>어떤 서비스가 가능한지 미리 다 정하지 않으셔도 됩니다. 체크 폼에서 가능한 것만 체크해 보내 주시면 담당자가 함께 확인합니다.</p>
      </div>
      <div class="sp-steps">
        <article class="step">
          <span class="step-num">1</span>
          <h3>지원</h3>
          <p>아래 체크 폼에서 가능한 서비스를 체크하고, 국가·도시·언어·경력·월 가용 시간을 적어 보냅니다.</p>
          <span class="step-out">체크 폼 1회</span>
        </article>
        <article class="step">
          <span class="step-num">2</span>
          <h3>확인</h3>
          <p>영업일 기준 1일 안에 담당자가 이메일로 연락해 가능한 서비스와 일정을 확인합니다.</p>
          <span class="step-out">1영업일 내 회신</span>
        </article>
        <article class="step">
          <span class="step-num">3</span>
          <h3>등록</h3>
          <p>가능한 범위를 확인한 뒤 파트너로 등록하고, 지급 금액과 정산 방법을 안내드립니다.</p>
          <span class="step-out">파트너 등록</span>
        </article>
        <article class="step">
          <span class="step-num">4</span>
          <h3>매칭</h3>
          <p>고객 요청이 들어오면 거주 지역·언어·가능 시간이 맞는 파트너에게 연결해 드립니다.</p>
          <span class="step-out">고객 요청 연결</span>
        </article>
      </div>
      <div class="sp-note">
        <strong>한번 등록하면 계속 이어집니다</strong>
        <ul>
          <li>지원과 등록에는 비용이 들지 않습니다.</li>
          <li>한번 등록해 두면, 일이 들어올 때마다 다시 지원하지 않고 계속 연결됩니다.</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- 통합 네트워크 -->
  <section class="sp-section is-alt" id="network" aria-labelledby="network-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 통합 네트워크</p>
        <h2 id="network-title">이미 28개국 76개 지역,<br class="pc-only">411명이 함께하고 있습니다</h2>
        <p>엑스포메이트와 LOCAL INTERP가 함께 쓰는 통합 네트워크입니다. 파트너로 등록되면 같은 네트워크 안에서 고객 요청을 연결받습니다.</p>
      </div>
      <div class="pt-kpis">
        <div class="pt-kpi"><strong>411명</strong><span>통합 네트워크 등록 인력 (중복 제외)</span></div>
        <div class="pt-kpi"><strong>28개국 · 76개 지역</strong><span>현장 활동 가능 지역</span></div>
        <div class="pt-kpi"><strong>26개 언어</strong><span>대응 가능 언어</span></div>
        <div class="pt-kpi"><strong>191명</strong><span>코디·통역 인력 게시판 공개 <small>(국내 150 · 미주 41)</small></span></div>
      </div>
      <div class="pt-network-actions">
        <a class="btn btn-primary" href="#apply">파트너 지원 체크 폼으로</a>
        <a class="btn btn-ghost" href="/coordinators.html">코디·통역 인력 현황 보기</a>
        <a class="btn btn-ghost" href="/#network">통합 네트워크 지도 보기</a>
      </div>
      <p class="pt-footnote">2026-12-31 기준 수치입니다.</p>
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
{faq_html()}
        </div>
      </div>
    </div>
  </section>

  <!-- 지원 체크 폼 -->
  <section class="section section-apply sp-inquiry" id="apply" aria-labelledby="apply-title">
    <div class="container apply-grid">
      <div class="apply-copy sp-inquiry-copy">
        <p class="eyebrow"><span class="dot"></span> 지원 체크 폼</p>
        <h2 id="apply-title">가능한 서비스에 체크해서 보내 주세요</h2>
        <p>체크 폼은 한 번이면 됩니다. 가능한 서비스와 언어, 월 가용 시간을 적어 보내주시면 영업일 기준 1일 안에 담당자가 이메일로 연락드립니다.</p>
        <a class="contact-btn" href="mailto:info@expomate.co.kr">
          <span class="contact-icon" aria-hidden="true">MAIL</span>
          <div><strong>이메일로 문의</strong><span>info@expomate.co.kr</span></div>
        </a>
        <ul class="apply-points">
          <li>체크박스 네 개 중 가능한 것만 고르시면 됩니다.</li>
          <li>지원과 등록에는 비용이 들지 않습니다.</li>
          <li>번역만 가능한 분, 경력이 짧은 분도 지원하실 수 있습니다.</li>
        </ul>
      </div>

      <div class="apply-card">
        <div class="apply-card-head">
          <h3>파트너 지원 체크 폼</h3>
          <p><span class="req">*</span> 표시는 필수 항목입니다.</p>
        </div>
{partner_form()}
      </div>
    </div>
  </section>

  <!-- 관련 서비스 -->
  <section class="sp-section is-alt" id="related" aria-labelledby="related-title">
    <div class="container">
      <div class="sp-head">
        <p class="eyebrow"><span class="dot"></span> 함께 보면 좋은 페이지</p>
        <h2 id="related-title">파트너가 맡게 되는 네 가지 서비스</h2>
        <p>각 서비스의 기간, 결과물, 포함 범위는 상세 페이지에서 확인하실 수 있습니다.</p>
      </div>
      <div class="sp-cards sp-cards--4">
{related_cards()}
      </div>
    </div>
  </section>
</main>
"""
    extra_head = f'<link rel="stylesheet" href="../assets/css/partner.css?v={VER}">\n'
    return (
        bs.head(TITLE, DESC, KEYWORDS, "/partner/", "/assets/hero.jpg", OG_TITLE, extra_head)
        + bs.header(None, cta_href="#apply", cta_label="파트너 지원", partner_current=True)
        + body
        + bs.footer()
        + mobile_bar()
        + privacy_modal()
        + "\n"
        + scripts()
    ).replace("</head>", ld_json() + "\n</head>")


def main():
    out = ROOT / "partner" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(), encoding="utf-8")
    print("written", out.relative_to(ROOT), out.stat().st_size)


if __name__ == "__main__":
    main()
