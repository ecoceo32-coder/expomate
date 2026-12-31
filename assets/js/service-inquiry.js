/* ExpoMate — 서비스 랜딩(전시회 후속영업 · 현지 지사 대행 · 한국 대리참관·의전) 문의 폼
   - 공용 Google Apps Script 웹앱(assets/js/intake.js)으로 접수한다.
   - <form data-inquiry-form data-form-name="전시회 후속영업 문의"> 형태로 붙인다. */
(function () {
  "use strict";

  var forms = Array.prototype.slice.call(document.querySelectorAll("[data-inquiry-form]"));
  if (!forms.length) return;

  forms.forEach(function (form) {
    var card = form.closest(".apply-card") || form.parentNode;
    var submitBtn = form.querySelector('button[type="submit"]');
    var note = form.querySelector(".form-note");
    var fallback = form.querySelector(".form-fallback");
    var fallbackMail = form.querySelector("[data-inquiry-mail]");
    var success = card ? card.querySelector("[data-inquiry-success]") : null;
    var successEmail = card ? card.querySelector("[data-inquiry-email]") : null;
    var resetBtn = card ? card.querySelector("[data-inquiry-reset]") : null;
    var site = form.getAttribute("data-site") || "expomate";
    var formName = form.getAttribute("data-form-name") || "서비스 문의";
    var subject = form.getAttribute("data-mail-subject") || "[엑스포메이트] " + formName;
    var idleLabel = submitBtn ? submitBtn.textContent : "";
    var noteDefault = note ? note.textContent : "";
    var submitting = false;

    function setNote(text, isError) {
      if (!note) return;
      note.textContent = text;
      note.classList.toggle("is-error", !!isError);
    }

    function setSending(on) {
      if (!submitBtn) return;
      submitBtn.disabled = !!on;
      submitBtn.textContent = on ? "문의를 보내는 중입니다…" : idleLabel;
      if (on) submitBtn.setAttribute("aria-busy", "true");
      else submitBtn.removeAttribute("aria-busy");
    }

    function mailtoHref() {
      var lines = [];
      Array.prototype.forEach.call(form.querySelectorAll("input[name], select[name], textarea[name]"), function (el) {
        if (el.type === "checkbox" || !el.name || el.name.charAt(0) === "_") return;
        var label = "";
        if (el.id) {
          var l = form.querySelector('label[for="' + el.id + '"]');
          if (l) label = l.textContent.replace(/\*/g, "").replace(/\s*(선택|필수)\s*$/, "").trim();
        }
        var value = el.tagName === "SELECT" && el.selectedIndex > -1 ? el.options[el.selectedIndex].text : el.value;
        if (value && value.trim()) lines.push((label || el.name) + ": " + value.trim());
      });
      var company = form.querySelector('input[name="회사명"]');
      var subj = subject + (company && company.value ? " - " + company.value.trim() : "");
      return "mailto:info@expomate.co.kr?subject=" + encodeURIComponent(subj) +
        "&body=" + encodeURIComponent(lines.join("\n"));
    }

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (submitting) return;
      if (!form.checkValidity()) {
        form.reportValidity();
        setNote("필수 항목을 확인해 주세요.", true);
        return;
      }
      if (!window.Intake || typeof window.Intake.sendForm !== "function") {
        setNote("전송 모듈을 불러오지 못했습니다. 이메일(info@expomate.co.kr)로 문의해 주세요.", true);
        if (fallback) { if (fallbackMail) fallbackMail.href = mailtoHref(); fallback.hidden = false; }
        return;
      }
      if (window.Intake.isBot && window.Intake.isBot(form)) {
        // 스팸 봇에게는 정상 완료 화면만 보여 주고 실제 접수는 보내지 않는다
        submitting = true;
        setSending(true);
        window.setTimeout(function () { showSuccess(); }, 600);
        return;
      }
      submitting = true;
      setSending(true);
      setNote("문의를 보내는 중입니다. 창을 닫지 말아 주세요.", false);
      if (fallback) fallback.hidden = true;

      var emailInput = form.querySelector('input[type="email"]');
      var email = emailInput ? emailInput.value.trim() : "";
      var timer = window.setTimeout(function () { fail(); }, 120000);

      window.Intake.sendForm(site, formName, form).then(function (ok) {
        window.clearTimeout(timer);
        if (ok) {
          if (successEmail) successEmail.textContent = email;
          showSuccess();
        } else {
          fail();
        }
      }, function () {
        window.clearTimeout(timer);
        fail();
      });
    });

    form.addEventListener("input", function () {
      if (submitting) return;
      if (note && note.classList.contains("is-error")) {
        setNote(noteDefault, false);
        if (fallback) fallback.hidden = true;
      }
    });

    function showSuccess() {
      submitting = false;
      setSending(false);
      form.hidden = true;
      if (card) card.classList.add("sp-form-ok");
      if (note) note.hidden = true;
      if (fallback) fallback.hidden = true;
      if (success) {
        success.hidden = false;
        if (success.scrollIntoView) success.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }

    function fail() {
      submitting = false;
      setSending(false);
      setNote("전송이 확인되지 않았습니다. 다시 한 번 눌러 주세요. 계속 안 되면 info@expomate.co.kr로 보내 주세요.", true);
      if (fallback) {
        if (fallbackMail) fallbackMail.href = mailtoHref();
        fallback.hidden = false;
      }
    }

    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        form.reset();
        form.hidden = false;
        if (card) card.classList.remove("sp-form-ok");
        if (success) success.hidden = true;
        if (note) { note.hidden = false; setNote(noteDefault, false); }
        submitting = false;
        setSending(false);
        form.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    }
  });
})();
