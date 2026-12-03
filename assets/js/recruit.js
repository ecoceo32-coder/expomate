/* ExpoMate — recruit.js (코디·현지 통역 지원 폼) */
(function () {
  "use strict";

  var $ = function (sel, ctx) { return (ctx || document).querySelector(sel); };
  function t(text) {
    return (window.ExpoMateI18n && window.ExpoMateI18n.t) ? window.ExpoMateI18n.t(text) : text;
  }
  var $$ = function (sel, ctx) { return Array.prototype.slice.call((ctx || document).querySelectorAll(sel)); };

  /* ---------------- 지원 구분 빠른 선택 ---------------- */
  $$("[data-select-track]").forEach(function (link) {
    link.addEventListener("click", function () {
      var track = $("#r-track");
      if (!track) return;
      var want = link.getAttribute("data-select-track");
      Array.prototype.forEach.call(track.options, function (opt) {
        if (opt.value === want) track.value = opt.value;
      });
      var apply = $("#apply");
      if (apply) {
        setTimeout(function () {
          if (track) {
            track.classList.add("is-flash");
            setTimeout(function () { track.classList.remove("is-flash"); }, 1600);
          }
        }, 450);
      }
    });
  });

  /* ---------------- UTM/유입경로 ---------------- */
  var params = new URLSearchParams(window.location.search);
  var source = params.get("utm_source");
  var sourceField = $("#r-source");
  if (source && sourceField) {
    var label = { ceotoday: "CEO투데이", aitoday: "AI투데이", blockchaintoday: "블록체인투데이" }[source.toLowerCase()] || source;
    sourceField.value = label;
  }

  /* ---------------- 지원 폼 전송 ---------------- */
  var form = $("#recruit-form");
  var submitBtn = $("#submit-btn");
  var formNote = $("#form-note");
  var phoneInput = $("#r-phone");
  if (!form || !submitBtn) return;

  var FS_AJAX = "https://formsubmit.co/ajax/ecoceo32@gmail.com";
  var SEND_TIMEOUT = 150000;
  var NOTE_DEFAULT = t("지원서를 확인한 뒤 개별로 연락드립니다. 지원만으로 근무가 확정되지는 않습니다.");
  var NOTE_SENDING = t("신청서를 보내는 중입니다. 창을 닫지 말아 주세요.");
  var NOTE_SLOW = t("전송이 평소보다 오래 걸리고 있습니다. 잠시만 더 기다려 주세요.");
  var NOTE_VERY_SLOW = t("전송이 지연되고 있습니다. 이 화면이 그대로이면 아래 카카오톡 상담이나 이메일로도 보내 주세요.");
  var NOTE_NATIVE = t("다른 경로로 보내는 중입니다. 페이지가 바뀔 때까지 기다려 주세요.");
  var NOTE_ERROR = t("전송이 확인되지 않았습니다. 다시 한 번 눌러 주세요. 계속 안 되면 아래 카카오톡 상담이나 이메일로 보내 주세요.");
  var SUBMIT_LABEL = submitBtn.textContent;
  var formFallback = $("#form-fallback");
  var fallbackMail = $("#fallback-mail");
  var replyTo = $("#r-replyto");
  var emailCopy = $("#r-email-copy");
  var emailInput = $("#r-email");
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

  function fieldPairs() {
    var pairs = [];
    $$("input[name], select[name], textarea[name]", form).forEach(function (el) {
      if (el.type === "checkbox" && !el.checked) return;
      if (el.name === "_honey" || el.name === "_next") return;
      pairs.push([el.name, el.value]);
    });
    return pairs;
  }

  function mailtoHref(pairs) {
    var name = $("#r-name");
    var subject = "[엑스포메이트] 코디·현지 통역 지원" + (name && name.value ? " - " + name.value : "");
    var body = pairs.map(function (p) { return p[0] + ": " + p[1]; }).join("\n");
    return "mailto:ecoceo32@gmail.com?subject=" + encodeURIComponent(subject) + "&body=" + encodeURIComponent(body);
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

    var controller = (typeof AbortController === "function") ? new AbortController() : null;
    var timer = setTimeout(function () { if (controller) controller.abort(); }, SEND_TIMEOUT);
    var opts = {
      method: "POST",
      mode: "cors",
      credentials: "omit",
      headers: {
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "Accept": "application/json"
      },
      body: new URLSearchParams(fieldPairs()).toString()
    };
    if (controller) opts.signal = controller.signal;

    fetch(FS_AJAX, opts).then(function (res) {
      return res.text().then(function (text) {
        var data = null;
        try { data = JSON.parse(text); } catch (err) { data = null; }
        if (res.ok && data && String(data.success) === "true") return true;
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

  form.addEventListener("submit", function (e) {
    // 연락처 최소 자릿수 확인
    if (phoneInput) {
      var digits = phoneInput.value.replace(/[^0-9]/g, "");
      phoneInput.setCustomValidity(digits.length && digits.length < 8 ? t("연락처를 확인해 주세요. 숫자 8자리 이상이어야 합니다.") : "");
    }
    if (!form.checkValidity()) {
      e.preventDefault();
      form.reportValidity();
      showNote(t("필수 항목을 확인해 주세요."), true);
      return;
    }
    if (replyTo && emailInput) replyTo.value = emailInput.value.trim();
    if (emailCopy && emailInput) emailCopy.value = emailInput.value.trim();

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

  form.addEventListener("input", function () {
    if (phoneInput) phoneInput.setCustomValidity("");
    if (submitting) return;
    if (formNote && formNote.classList.contains("is-error")) {
      showNote(NOTE_DEFAULT, false);
      if (formFallback) formFallback.hidden = true;
    }
  });

  if (window.ExpoMateI18n && window.ExpoMateI18n.onChange) {
    window.ExpoMateI18n.onChange(function () {
      if (!submitting) {
        SUBMIT_LABEL = t("지원서 보내기");
        submitBtn.textContent = SUBMIT_LABEL;
        if (formNote && !formNote.classList.contains("is-error")) {
          formNote.textContent = t("지원서를 확인한 뒤 개별로 연락드립니다. 지원만으로 근무가 확정되지는 않습니다.");
        }
      }
    });
  }

  window.addEventListener("pageshow", function (e) {
    if (!e.persisted) return;
    submitting = false;
    nativeFallback = false;
    clearTimers();
    setSending(false);
    showNote(NOTE_DEFAULT, false);
    if (formFallback) formFallback.hidden = true;
  });
})();
