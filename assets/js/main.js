/* ExpoMate — main.js */
(function () {
  "use strict";

  var $ = function (sel, ctx) { return (ctx || document).querySelector(sel); };
  function t(text) {
    return (window.ExpoMateI18n && window.ExpoMateI18n.t) ? window.ExpoMateI18n.t(text) : text;
  }
  function unit() {
    var u = t("원");
    return u === "KRW" ? " " + u : u;
  }
  var $$ = function (sel, ctx) { return Array.prototype.slice.call((ctx || document).querySelectorAll(sel)); };

  /* ---------------- Header ---------------- */
  var header = $("#header");
  function onScroll() {
    if (!header) return;
    header.classList.toggle("is-scrolled", window.scrollY > 8);
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* ---------------- Mobile nav ---------------- */
  var navToggle = $("#nav-toggle");
  var nav = $("#main-nav");
  function closeNav() {
    if (!nav || !navToggle) return;
    nav.classList.remove("is-open");
    navToggle.setAttribute("aria-expanded", "false");
    navToggle.setAttribute("aria-label", t("메뉴 열기"));
  }
  if (navToggle && nav) {
    navToggle.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      navToggle.setAttribute("aria-expanded", open ? "true" : "false");
      navToggle.setAttribute("aria-label", open ? t("메뉴 닫기") : t("메뉴 열기"));
    });
    $$("a", nav).forEach(function (a) { a.addEventListener("click", closeNav); });
    window.addEventListener("resize", function () {
      if (window.innerWidth > 1180) closeNav();
    });
  }

  /* ---------------- Reveal on scroll ---------------- */
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!reduceMotion && "IntersectionObserver" in window) {
    var targets = $$(".section-head, .pain-card, .step, .price-card, .cost-card, .expo-card, .media-card, .trust-list li, .apply-card, .calc, .overseas-note, .what-visual, .what-copy, .report-visual, .media-list, .ces-picker, .ces-full");
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-in");
          io.unobserve(entry.target);
        }
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    targets.forEach(function (el, i) {
      el.classList.add("reveal");
      el.style.transitionDelay = (i % 4) * 55 + "ms";
      io.observe(el);
    });
  }

  /* ---------------- Quote calculator ---------------- */
  var PKG = {
    "기본": { price: 300000, label: "기본" },
    "골드": { price: 500000, label: "골드" },
    "프리미엄": { price: 1000000, label: "프리미엄" },
    "해외": { price: null, label: "해외" }
  };
  var PKG_OPTION = {
    "기본": "기본 (30만원)",
    "골드": "골드 (50만원)",
    "프리미엄": "프리미엄 (100만원)",
    "해외": "해외 (별도 견적)"
  };

  var calc = {
    pkg: "기본",
    expo: "국내 전시회"
  };
  var segBtns = $$(".seg-btn");
  var expoSelect = $("#calc-expo");
  var resultLabel = $("#result-label");
  var resultAmount = $("#result-amount");
  var resultBreakdown = $("#result-breakdown");
  var resultNote = $("#result-note");
  var calcCta = $("#calc-cta");
  var vatLine = $("#result-vat-line");

  function fmt(n) { return n.toLocaleString("ko-KR"); }

  function expoName() {
    if (!expoSelect) return "";
    var opt = expoSelect.options[expoSelect.selectedIndex];
    if (!opt || opt.value === "직접 입력") return "";
    // 표시용 이름은 번역된 라벨에서 괄호 안내를 뺀다(전각 괄호 포함)
    return (opt.textContent || "").replace(/\s*[\(\uff08][^)\uff09]*[\)\uff09]\s*$/, "").trim();
  }

  function expoIsOverseas() {
    if (calc.pkg === "해외") return true;
    if (!expoSelect) return false;
    var opt = expoSelect.options[expoSelect.selectedIndex];
    return !!(opt && opt.getAttribute("data-overseas"));
  }

  function renderCalc() {
    if (!resultAmount) return;
    if (expoSelect) expoSelect.value = calc.expo;

    segBtns.forEach(function (b) {
      var on = b.getAttribute("data-package") === calc.pkg;
      b.classList.toggle("is-active", on);
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });

    var p = PKG[calc.pkg];
    var name = expoName();

    if (!p.price || expoIsOverseas()) {
      var base = p.price
        ? t(p.label) + " " + fmt(p.price) + unit()
        : t("국내 패키지 기준");
      resultLabel.innerHTML = t("예상 금액") + ' <span>' + t("별도 견적") + '</span>';
      resultAmount.innerHTML = t("별도 견적");
      resultAmount.classList.add("is-quote");
      if (vatLine) vatLine.textContent = t("항공·숙박·입장료 실비 별도");
      resultBreakdown.textContent = (name ? name + " · " : "") + base + " + " + t("항공·숙박·입장료 실비");
      resultNote.textContent = t("해외 전시회는 위 패키지 기준에 항공·숙박·입장료 실비를 더해 별도 견적을 냅니다. 현지 통역 인력을 붙여 외국 부스 상담도 가능합니다.");
      calcCta.textContent = t("해외 견적 문의하기");
      return;
    }

    resultAmount.classList.remove("is-quote");
    var vat = Math.round(p.price * 1.1);

    resultLabel.innerHTML = t("예상 금액") + ' <span>' + t("VAT 별도") + '</span>';
    resultAmount.innerHTML = fmt(p.price) + "<span>" + unit() + "</span>";
    if (vatLine) vatLine.innerHTML = t("VAT 포함") + ' <strong id="result-vat">' + fmt(vat) + unit() + "</strong>";

    resultBreakdown.textContent = t(p.label) + " " + fmt(p.price) + unit() + " · " + (name ? name + " " : "") + t("1일 기준");
    resultNote.textContent = t("VAT 별도 금액입니다. 희망 업체와 일정은 신청 후 상담에서 확정합니다.");
    calcCta.textContent = t("이 조건으로 신청하기");
  }

  segBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      calc.pkg = btn.getAttribute("data-package");
      // 신청서 패키지도 함께 맞춰 둔다
      var fPackage = $("#f-package");
      if (fPackage) fPackage.value = PKG_OPTION[calc.pkg];
      renderCalc();
    });
  });

  if (expoSelect) {
    expoSelect.addEventListener("change", function () {
      calc.expo = expoSelect.value;
      renderCalc();
    });
  }

  if (calcCta) {
    calcCta.addEventListener("click", function () {
      var fPackage = $("#f-package");
      if (fPackage) fPackage.value = PKG_OPTION[calc.pkg];
      var fExpo = $("#f-expo");
      if (calc.expo && calc.expo !== "직접 입력" && calc.expo !== "국내 전시회" && fExpo) {
        fExpo.value = calc.expo;
        flash(fExpo);
      }
    });
  }

  renderCalc();

  /* ---------------- Package quick-select ---------------- */
  $$("[data-select-package]").forEach(function (a) {
    a.addEventListener("click", function () {
      var pkg = a.getAttribute("data-select-package");
      var fPackage = $("#f-package");
      if (fPackage) fPackage.value = PKG_OPTION[pkg] || pkg;
      if (PKG[pkg]) {
        calc.pkg = pkg;
        renderCalc();
      }
    });
  });

  /* ---------------- CES 2027 카테고리별 사전예약 ---------------- */
  var CES_PKG = {
    "리포트": "CES 2027 현장 리포트 (10만원)",
    "라이트": "CES 2027 라이트 (150만원)",
    "스탠다드": "CES 2027 스탠다드 (200만원)",
    "풀패키지": "CES 2027 풀패키지 (맞춤 견적)"
  };
  var CES_CATS = ["AI·로보틱스", "모빌리티·자율주행", "디지털 헬스·웰니스", "스마트홈·가전·IoT", "스타트업·유레카파크", "에너지·기후테크·배터리", "반도체·컴퓨팅·보안"];
  var CES_ETC = "기타 (직접 입력)";
  var cesCatBtns = $$("[data-ces-cat]");
  var fCategory = $("#f-category");
  var fCategoryEtc = $("#f-category-etc");
  var fCategoryEtcWrap = $("#f-category-etc-wrap");

  function markCesCat(value) {
    cesCatBtns.forEach(function (b) {
      var on = b.getAttribute("data-ces-cat") === value;
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function syncCategoryEtc() {
    if (!fCategory || !fCategoryEtcWrap) return;
    fCategoryEtcWrap.hidden = fCategory.value !== CES_ETC;
  }

  function setCesCategory(value) {
    if (!fCategory) return;
    if (!value) fCategory.value = "";
    else if (CES_CATS.indexOf(value) > -1) fCategory.value = value;
    else fCategory.value = CES_ETC;
    markCesCat(value);
    syncCategoryEtc();
  }

  cesCatBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      setCesCategory(btn.getAttribute("data-ces-cat"));
      flash(fCategory);
      if (fCategory && fCategory.value === CES_ETC && fCategoryEtc) {
        fCategoryEtc.focus({ preventScroll: true });
      }
    });
  });

  if (fCategory) {
    fCategory.addEventListener("change", function () {
      var v = fCategory.value;
      markCesCat(v === CES_ETC ? "기타" : v);
      syncCategoryEtc();
      if (v === CES_ETC && fCategoryEtc) fCategoryEtc.focus({ preventScroll: true });
    });
    syncCategoryEtc();
  }

  $$("[data-ces-plan]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var plan = btn.getAttribute("data-ces-plan");
      var fExpo = $("#f-expo");
      var fPackage = $("#f-package");
      if (fExpo) { fExpo.value = "CES 2027"; flash(fExpo); }
      if (fPackage && CES_PKG[plan]) { fPackage.value = CES_PKG[plan]; flash(fPackage); }
      var apply = $("#apply");
      if (apply) apply.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
      setTimeout(function () {
        if (fCategory && !fCategory.value) fCategory.focus({ preventScroll: true });
      }, reduceMotion ? 0 : 520);
    });
  });

  /* ---------------- Exhibition filters ---------------- */
  var chips = $$(".chip");
  var expoCards = $$(".expo-card");
  chips.forEach(function (chip) {
    chip.addEventListener("click", function () {
      var filter = chip.getAttribute("data-filter");
      chips.forEach(function (c) {
        var on = c === chip;
        c.classList.toggle("is-active", on);
        c.setAttribute("aria-pressed", on ? "true" : "false");
      });
      expoCards.forEach(function (card) {
        var cats = (card.getAttribute("data-cat") || "").split(/\s+/);
        var show = filter === "all" || cats.indexOf(filter) !== -1;
        card.classList.toggle("is-hidden", !show);
      });
    });
  });

  /* ---------------- Exhibition -> form ---------------- */
  function flash(el) {
    if (!el) return;
    el.classList.add("is-flash");
    setTimeout(function () { el.classList.remove("is-flash"); }, 1600);
  }

  function setFormPackage(pkg) {
    var f = $("#f-package");
    if (f && PKG_OPTION[pkg]) f.value = PKG_OPTION[pkg];
    if (PKG[pkg]) { calc.pkg = pkg; renderCalc(); }
  }

  $$(".expo-cta").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var name = btn.getAttribute("data-expo") || "";
      var fExpo = $("#f-expo");
      if (fExpo) {
        fExpo.value = name;
        flash(fExpo);
      }
      if (name.indexOf("CES") === 0) {
        var fPkg = $("#f-package");
        if (fPkg) { fPkg.value = CES_PKG["라이트"]; flash(fPkg); }
      }

      var apply = $("#apply");
      if (apply) apply.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
      setTimeout(function () {
        if (fExpo) fExpo.focus({ preventScroll: true });
      }, reduceMotion ? 0 : 520);
    });
  });

  /* ---------------- Modals ---------------- */
  var openModalEl = null;
  var lastFocus = null;

  function getFocusable(container) {
    return $$('a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), summary, [tabindex]:not([tabindex="-1"])', container)
      .filter(function (el) { return el.offsetParent !== null || el === document.activeElement; });
  }

  function activateTab(modal, tab) {
    if (!tab) return;
    var tabBtn = $('.sample-tab[data-tab="' + tab + '"]', modal);
    if (!tabBtn) return;
    $$(".sample-tab", modal).forEach(function (b) {
      var on = b === tabBtn;
      b.classList.toggle("is-active", on);
      b.setAttribute("aria-selected", on ? "true" : "false");
    });
    $$(".sample-panel", modal).forEach(function (panel) {
      var on = panel.getAttribute("data-panel") === tab;
      panel.classList.toggle("is-active", on);
      panel.hidden = !on;
    });
  }

  function openModal(selector, tab) {
    var modal = document.querySelector(selector);
    if (!modal) return;
    lastFocus = document.activeElement;
    modal.hidden = false;
    document.body.classList.add("modal-open");
    openModalEl = modal;
    activateTab(modal, tab);
    var closeBtn = $(".modal-close", modal);
    setTimeout(function () {
      if (closeBtn) closeBtn.focus({ preventScroll: true });
    }, 30);
  }

  function closeModal(modal) {
    if (!modal) return;
    modal.hidden = true;
    openModalEl = null;
    if (!$$(".modal:not([hidden])").length) document.body.classList.remove("modal-open");
    if (lastFocus && document.contains(lastFocus)) {
      lastFocus.focus({ preventScroll: true });
    }
    lastFocus = null;
  }

  document.addEventListener("click", function (e) {
    var opener = e.target.closest("[data-modal-open]");
    if (opener) {
      e.preventDefault();
      openModal(opener.getAttribute("data-modal-open"), opener.getAttribute("data-tab"));
      return;
    }
    var closer = e.target.closest("[data-close]");
    if (closer) {
      var m = closer.closest(".modal");
      if (m) {
        if (closer.tagName === "A" && closer.getAttribute("href") === "#apply") {
          e.preventDefault();
          closeModal(m);
          var apply = $("#apply");
          if (apply) apply.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
          setTimeout(function () { var f = $("#f-company"); if (f) f.focus({ preventScroll: true }); }, reduceMotion ? 0 : 500);
        } else {
          closeModal(m);
        }
      }
    }
  });

  document.addEventListener("keydown", function (e) {
    if (!openModalEl) return;
    if (e.key === "Escape") {
      e.preventDefault();
      closeModal(openModalEl);
      return;
    }
    if (e.key === "Tab") {
      var focusable = getFocusable(openModalEl);
      if (!focusable.length) return;
      var first = focusable[0];
      var last = focusable[focusable.length - 1];
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    }
  });

  // sample tabs
  $$(".sample-tab").forEach(function (tabBtn) {
    tabBtn.addEventListener("click", function () {
      var modal = tabBtn.closest(".modal");
      activateTab(modal, tabBtn.getAttribute("data-tab"));
    });
  });

  /* ---------------- FAQ accordion ---------------- */
  $$(".faq-item").forEach(function (item) {
    item.addEventListener("toggle", function () {
      if (!item.open) return;
      $$(".faq-item").forEach(function (other) {
        if (other !== item) other.open = false;
      });
    });
  });

  /* ---------------- UTM source ---------------- */
  var params = new URLSearchParams(window.location.search);
  var source = params.get("utm_source");
  var sourceField = $("#f-source");
  if (source && sourceField) {
    sourceField.value = source;
  }

  /* ---------------- 전시회 정보 카드 → 신청서 자동 입력 (?expo=) ---------------- */
  var expoParam = params.get("expo");
  if (expoParam) {
    var fExpoParam = $("#f-expo");
    if (fExpoParam) {
      fExpoParam.value = expoParam;
      flash(fExpoParam);
    }
    if (params.get("type") === "overseas") setFormPackage("해외");
    if (sourceField && !source) sourceField.value = "전시회 정보";
    var applyFromExpo = $("#apply");
    if (applyFromExpo && !window.location.hash) {
      setTimeout(function () {
        applyFromExpo.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
      }, 150);
    }
  }

  /* ---------------- Form ---------------- */
  var form = $("#apply-form");
  var submitBtn = $("#submit-btn");
  var formNote = $("#form-note");
  var phoneInput = $("#f-phone");
  function checkPhone() {
    if (!phoneInput) return true;
    var digits = phoneInput.value.replace(/[^0-9]/g, "");
    if (phoneInput.value.trim() && digits.length < 8) {
      phoneInput.setCustomValidity(t("연락처를 확인해 주세요. 숫자 8자리 이상이어야 합니다."));
      return false;
    }
    phoneInput.setCustomValidity("");
    return true;
  }
  if (phoneInput) {
    phoneInput.addEventListener("input", function () {
      phoneInput.setCustomValidity("");
    });
  }

  if (form && submitBtn) {
    var defaults = {
      note: "접수 후 1영업일 이내에 연락드립니다. 신청만으로 결제되지 않습니다.",
      sending: "신청서를 보내는 중입니다. 창을 닫지 말아 주세요.",
      slow: "전송이 평소보다 오래 걸리고 있습니다. 잠시만 더 기다려 주세요.",
      verySlow: "전송이 지연되고 있습니다. 이 화면이 그대로이면 아래 이메일로도 보내 주세요.",
      native: "다른 경로로 보내는 중입니다. 페이지가 바뀔 때까지 기다려 주세요.",
      error: "전송이 확인되지 않았습니다. 다시 한 번 눌러 주세요. 계속 안 되면 아래 이메일로 보내 주세요."
    };
    var FS_AJAX = "https://formspree.io/f/xoewvlbw";
    var SEND_TIMEOUT = 150000;
    var NOTE_DEFAULT = t(defaults.note);
    var NOTE_SENDING = t(defaults.sending);
    var NOTE_SLOW = t(defaults.slow);
    var NOTE_VERY_SLOW = t(defaults.verySlow);
    var NOTE_NATIVE = t(defaults.native);
    var NOTE_ERROR = t(defaults.error);
    var SUBMIT_LABEL = submitBtn.textContent;
    var formFallback = $("#form-fallback");
    var fallbackMail = $("#fallback-mail");
    var emailCopy = $("#f-email-copy");
    var emailInput = $("#f-email");
    var submitting = false;
    var nativeFallback = false;
    var slowTimer = null;
    var verySlowTimer = null;

    function showNote(text, isError) {
      if (!formNote) return;
      formNote.textContent = text;
      formNote.classList.toggle("is-error", !!isError);
    }

    function setSending(on) {
      submitBtn.disabled = !!on;
      submitBtn.textContent = on ? t("전송 중…") : SUBMIT_LABEL;
      if (on) submitBtn.setAttribute("aria-busy", "true");
      else submitBtn.removeAttribute("aria-busy");
    }

    // 폼에 실제로 담길 값을 그대로 모은다(체크 안 된 항목·제어용 필드는 제외)
    function fieldPairs() {
      var pairs = [];
      $$("input[name], select[name], textarea[name]", form).forEach(function (el) {
        if (el.type === "checkbox" && !el.checked) return;
        if (el.name === "_gotcha" || el.name === "_honey" || el.name === "_next") return;
        pairs.push([el.name, el.value]);
      });
      return pairs;
    }

    function mailtoHref(pairs) {
      var company = $("#f-company");
      var subject = "[엑스포메이트] 대리참관 신청" + (company && company.value ? " - " + company.value : "");
      var body = pairs.map(function (p) { return p[0] + ": " + p[1]; }).join("\n");
      return "mailto:info@expomate.co.kr?subject=" + encodeURIComponent(subject) + "&body=" + encodeURIComponent(body);
    }

    function clearTimers() {
      if (slowTimer) { clearTimeout(slowTimer); slowTimer = null; }
      if (verySlowTimer) { clearTimeout(verySlowTimer); verySlowTimer = null; }
    }

    function goThanks() {
      clearTimers();
      window.location.replace("thanks.html");
    }

    function showFallbackLinks() {
      if (!formFallback) return;
      if (fallbackMail) fallbackMail.href = mailtoHref(fieldPairs());
      formFallback.hidden = false;
    }

    // 확인이 끝내 안 오면 버튼을 되돌리고 안내 링크를 띄운다(자동 재전송은 중복 접수 위험이 있어 하지 않는다)
    function submitFailed() {
      submitting = false;
      nativeFallback = true;
      clearTimers();
      setSending(false);
      showNote(NOTE_ERROR, true);
      showFallbackLinks();
    }

    function submitByAjax() {
      submitting = true;
      setSending(true);
      showNote(NOTE_SENDING, false);
      if (formFallback) formFallback.hidden = true;
      slowTimer = setTimeout(function () { showNote(NOTE_SLOW, false); }, 8000);
      verySlowTimer = setTimeout(function () {
        showNote(NOTE_VERY_SLOW, false);
        showFallbackLinks();
      }, 45000);

      var opts = {
        method: "POST",
        mode: "cors",
        credentials: "omit",
        headers: {
          // 두 헤더 모두 CORS 단순 요청 목록에 있어 preflight가 발생하지 않는다
          "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
          "Accept": "application/json"
        },
        body: new URLSearchParams(fieldPairs()).toString()
      };
      var controller = (typeof AbortController === "function") ? new AbortController() : null;
      var timer = setTimeout(function () { if (controller) controller.abort(); }, SEND_TIMEOUT);
      if (controller) opts.signal = controller.signal;

      fetch(FS_AJAX, opts).then(function (res) {
        return res.text().then(function (text) {
          var data = null;
          try { data = JSON.parse(text); } catch (err) { data = null; }
          if (res.ok && data && (data.ok === true || String(data.success) === "true")) return true;
          throw new Error("submit_failed");
        });
      }).then(function () {
        clearTimeout(timer);
        goThanks();
      }).catch(function () {
        clearTimeout(timer);
        submitFailed();
      });
    }

    // 폼을 실제로 보내기 직전 상태로 되돌린다(뒤로가기·bfcache 복귀 포함)
    function resetFormState() {
      submitting = false;
      nativeFallback = false;
      clearTimers();
      setSending(false);
      showNote(NOTE_DEFAULT, false);
      if (formFallback) formFallback.hidden = true;
    }

    form.addEventListener("submit", function (e) {
      checkPhone();
      if (!form.checkValidity()) {
        e.preventDefault();
        form.reportValidity();
        showNote(t("필수 항목을 확인해 주세요."), true);
        return;
      }
      // Formspree는 name="email" 필드의 주소를 알림 메일 Reply-To로 쓴다
      if (emailCopy && emailInput) emailCopy.value = emailInput.value.trim();

      // 두 번째 시도는 브라우저 기본 전송(POST → thanks.html)으로 경로를 바꾼다
      if (nativeFallback) {
        if (submitting) { e.preventDefault(); return; }
        submitting = true;
        setSending(true);
        showNote(NOTE_NATIVE, false);
        return;
      }

      e.preventDefault();
      if (submitting) return;
      submitByAjax();
    });

    // 입력을 고치면 안내 문구를 되돌린다
    form.addEventListener("input", function () {
      if (submitting) return;
      if (formNote && formNote.classList.contains("is-error")) {
        showNote(NOTE_DEFAULT, false);
        if (formFallback) formFallback.hidden = true;
      }
    });

    window.addEventListener("pageshow", function (e) {
      if (e.persisted) resetFormState();
    });
  }

  /* ---------------- Language change ---------------- */
  if (window.ExpoMateI18n && window.ExpoMateI18n.onChange) {
    window.ExpoMateI18n.onChange(function () {
      renderCalc();
      var sb = $("#submit-btn");
      if (sb && !sb.disabled) sb.textContent = t("대리참관 신청하기");
    });
  }

  /* ---------------- CES 2027 마감 카운트다운 ---------------- */
  var CES_START = Date.UTC(2027, 0, 5, 15, 0, 0);  // 2027-01-06 00:00 KST
  var CES_END = Date.UTC(2027, 0, 9, 15, 0, 0);    // 2027-01-10 00:00 KST
  var CES_TEXT = {
    ko: { before: "개막까지", live: "현장 진행 중", days: "D-{n}", dday: "D-DAY", closed: "종료" },
    en: { before: "opens in", live: "live on the show floor", days: "{n} days", dday: "D-DAY", closed: "closed" },
    zh: { before: "距开幕", live: "现场进行中", days: "{n} 天", dday: "D-DAY", closed: "已结束" },
    ja: { before: "開幕まで", live: "会場開催中", days: "あと {n} 日", dday: "D-DAY", closed: "終了" },
    vi: { before: "khai mạc sau", live: "đang diễn ra", days: "{n} ngày", dday: "D-DAY", closed: "đã kết thúc" }
  };

  function cesRender() {
    var nums = $$("[data-ces-dday]");
    if (!nums.length) return;
    var labels = $$("[data-ces-label]");
    var lang = (window.ExpoMateI18n && window.ExpoMateI18n.get) ? window.ExpoMateI18n.get() : "ko";
    var dict = CES_TEXT[lang] || CES_TEXT.ko;
    var now = Date.now();
    var label, value;
    if (now < CES_START) {
      var days = Math.ceil((CES_START - now) / 86400000);
      label = dict.before;
      value = dict.days.replace("{n}", String(days));
    } else if (now < CES_END) {
      label = dict.live;
      value = dict.dday;
    } else {
      label = "";
      value = dict.closed;
    }
    labels.forEach(function (el) { el.textContent = label; });
    nums.forEach(function (el) { el.textContent = value; });
  }

  cesRender();
  window.setInterval(cesRender, 60000);
  if (window.ExpoMateI18n && window.ExpoMateI18n.onChange) {
    window.ExpoMateI18n.onChange(cesRender);
  }

  /* ---------------- Year ---------------- */
  var yearEl = $("#year");
  if (yearEl) yearEl.textContent = String(new Date().getFullYear());
})();
