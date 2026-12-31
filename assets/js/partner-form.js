/* ExpoMate — 파트너 지원 체크 폼 (/partner/)
   - 공용 Google Apps Script 웹앱(assets/js/intake.js)의 Intake.send 로 접수한다.
   - 체크박스 4종(가능 서비스)과 가능/불가 라디오는 각각 hidden 필드
     (name="가능 서비스", name="지급 금액 가능 여부")에 모아 보낸다.
   - 제출 데이터에는 지원자 구분값(가능 서비스·언어·국가·도시·유입경로)을 함께 담는다. */
(function () {
  "use strict";

  var forms = Array.prototype.slice.call(document.querySelectorAll("[data-partner-form]"));
  if (!forms.length) return;

  var SITE = "expomate";
  var FORM_NAME = "파트너 지원";
  var SUBJECT = "[엑스포메이트] 파트너 지원";

  function clean(s) {
    return String(s == null ? "" : s).replace(/\s+/g, " ").trim();
  }

  function fieldValue(form, id) {
    var el = form.querySelector(id);
    return el ? clean(el.value) : "";
  }

  function selectLabel(sel) {
    if (!sel || sel.selectedIndex < 0 || !sel.options[sel.selectedIndex]) return "";
    return clean(sel.options[sel.selectedIndex].text);
  }

  forms.forEach(function (form) {
    var card = form.closest(".apply-card") || form.parentNode;
    var submitBtn = form.querySelector('button[type="submit"]');
    var note = form.querySelector(".form-note");
    var fallback = form.querySelector(".form-fallback");
    var fallbackMail = form.querySelector("[data-partner-mail]");
    var success = card ? card.querySelector("[data-partner-success]") : null;
    var successEmail = card ? card.querySelector("[data-partner-email]") : null;
    var resetBtn = card ? card.querySelector("[data-partner-reset]") : null;
    var servicesHidden = form.querySelector('input[name="가능 서비스"]');
    var payHidden = form.querySelector('input[name="지급 금액 가능 여부"]');
    var serviceBoxes = Array.prototype.slice.call(form.querySelectorAll('input[name="_services"]'));
    var payRadios = Array.prototype.slice.call(form.querySelectorAll('input[name="_partner_pay"]'));
    var idleLabel = submitBtn ? submitBtn.textContent : "";
    var noteDefault = note ? note.textContent : "";
    var submitting = false;

    function checkedServices() {
      return serviceBoxes.filter(function (b) { return b.checked; }).map(function (b) { return b.value; });
    }

    function pickedPay() {
      var picked = "";
      payRadios.forEach(function (r) { if (r.checked && !picked) picked = r.value; });
      return picked;
    }

    function syncChoices() {
      if (servicesHidden) servicesHidden.value = checkedServices().join(", ");
      if (payHidden) payHidden.value = pickedPay();
    }

    function setNote(text, isError) {
      if (!note) return;
      note.textContent = text;
      note.classList.toggle("is-error", !!isError);
    }

    function setSending(on) {
      if (!submitBtn) return;
      submitBtn.disabled = !!on;
      submitBtn.textContent = on ? "지원서를 보내는 중입니다…" : idleLabel;
      if (on) submitBtn.setAttribute("aria-busy", "true");
      else submitBtn.removeAttribute("aria-busy");
    }

    function buildData() {
      var pay = pickedPay();
      var data = {
        "이름": fieldValue(form, "#p-name"),
        "이메일": fieldValue(form, "#p-email"),
        "국가·도시": fieldValue(form, "#p-location"),
        "가능 서비스": checkedServices().join(", "),
        "언어": fieldValue(form, "#p-langs"),
        "경력": fieldValue(form, "#p-career") || "미입력",
        "월 가용 시간": selectLabel(form.querySelector("#p-hours")),
        "지급 금액 가능 여부": pay,
        "유입경로": (window.location && window.location.pathname) ? window.location.pathname : "/partner/"
      };
      data["문의 내용"] = "파트너 지원 · 가능 서비스: " + data["가능 서비스"] + " · 지급 금액: " + pay;
      return data;
    }

    function mailtoHref() {
      var data = buildData();
      var lines = [
        "이름: " + data["이름"],
        "이메일: " + data["이메일"],
        "국가·도시: " + data["국가·도시"],
        "가능 서비스: " + data["가능 서비스"],
        "언어: " + data["언어"],
        "경력: " + data["경력"],
        "월 가용 시간: " + data["월 가용 시간"],
        "지급 금액 가능 여부: " + data["지급 금액 가능 여부"]
      ];
      var subj = SUBJECT + (data["이름"] ? " - " + data["이름"] : "");
      return "mailto:info@expomate.co.kr?subject=" + encodeURIComponent(subj) +
        "&body=" + encodeURIComponent(lines.join("\n"));
    }

    form.addEventListener("change", function (e) {
      if (!e.target) return;
      if (e.target.name === "_services" || e.target.name === "_partner_pay") syncChoices();
      if (note && note.classList.contains("is-error")) {
        setNote(noteDefault, false);
        if (fallback) fallback.hidden = true;
      }
    });

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (submitting) return;
      syncChoices();

      if (!form.checkValidity()) {
        form.reportValidity();
        setNote("필수 항목을 확인해 주세요.", true);
        return;
      }
      if (!checkedServices().length) {
        setNote("가능한 서비스를 1개 이상 체크해 주세요.", true);
        if (serviceBoxes[0]) serviceBoxes[0].focus();
        return;
      }
      if (!pickedPay()) {
        setNote("표시된 지급 금액으로 가능한지 선택해 주세요.", true);
        if (payRadios[0]) payRadios[0].focus();
        return;
      }
      if (!window.Intake || typeof window.Intake.send !== "function") {
        setNote("전송 모듈을 불러오지 못했습니다. 이메일(info@expomate.co.kr)로 지원해 주세요.", true);
        if (fallback) {
          if (fallbackMail) fallbackMail.href = mailtoHref();
          fallback.hidden = false;
        }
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
      setNote("지원서를 보내는 중입니다. 창을 닫지 말아 주세요.", false);
      if (fallback) fallback.hidden = true;

      var email = fieldValue(form, "#p-email");
      var timer = window.setTimeout(function () { fail(); }, 120000);

      window.Intake.send(SITE, FORM_NAME, buildData()).then(function (ok) {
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
        syncChoices();
        form.hidden = false;
        if (card) card.classList.remove("sp-form-ok");
        if (success) success.hidden = true;
        if (note) { note.hidden = false; setNote(noteDefault, false); }
        if (fallback) fallback.hidden = true;
        submitting = false;
        setSending(false);
        if (form.scrollIntoView) form.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    }
  });
})();
