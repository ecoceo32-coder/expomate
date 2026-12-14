/* 홈페이지 통합 접수 헬퍼 (모든 사이트 공용)
   - 구글 Apps Script 웹앱으로 폼 값을 JSON POST 한다.
   - 이름·이메일·연락처·문의내용은 화면 라벨에서 찾아 표준 키로 먼저 보내고,
     나머지 항목은 화면에 보이는 라벨을 그대로 키로 붙인다(관리자 메일·시트에서 읽기 쉽게).
   - CORS 로 응답을 읽을 수 있으면 ok 여부로 성공을 판정하고,
     막혀 있으면 같은 내용을 no-cors 로 한 번 더 보낸 뒤 접수된 것으로 처리한다.
     (같은 내용은 서버에서 10분간 중복으로 걸러 내므로 두 번 행이 생기지 않는다.) */
(function (w) {
  "use strict";

  var ENDPOINT = "https://script.google.com/macros/s/AKfycbzUdCHz-QzJ_j--yq1klr6GLsvODcN6lSFvLZ2AtEyr4Tjj36pgZISmFRJFI0fgggoC/exec";

  var NAME_RE = /이름|성함|담당자|신청자|name/;
  var EMAIL_RE = /이메일|메일|email|e-mail/;
  var PHONE_RE = /연락처|휴대폰|전화|phone|tel/;
  var MSG_RE = /문의|내용|요청|메모|상세|궁금|고민|message|memo|note|question/;

  function clean(s) {
    return String(s == null ? "" : s).replace(/\s+/g, " ").trim();
  }

  function labelOf(el) {
    if (el.id) {
      var l = document.querySelector('label[for="' + el.id + '"]');
      if (l && clean(l.textContent)) {
        return clean(l.textContent).replace(/\*/g, "").replace(/\s*(선택|필수)\s*$/g, "").trim();
      }
    }
    var wrap = el.closest ? el.closest("label") : null;
    if (wrap && clean(wrap.textContent)) {
      return clean(wrap.textContent).replace(/\*/g, "").replace(/\s*(선택|필수)\s*$/g, "").trim();
    }
    var aria = el.getAttribute && el.getAttribute("aria-label");
    if (aria) return clean(aria);
    var ph = el.getAttribute && el.getAttribute("placeholder");
    if (ph) return clean(ph);
    return "";
  }

  function collect(form, extra) {
    var items = [];
    if (form) {
      var els = form.querySelectorAll("input[name], select[name], textarea[name]");
      Array.prototype.forEach.call(els, function (el) {
        var name = el.name || "";
        if (!name || name.charAt(0) === "_") return;
        if (name === "site" || name === "form" || name === "page") return;
        if (el.type === "hidden" && (name === "email" || name === "subject")) return;
        if (el.type === "checkbox" || el.type === "password" || el.type === "file" || el.type === "submit" || el.type === "button") return;
        var val;
        if (el.tagName === "SELECT" && el.selectedIndex > -1 && el.options[el.selectedIndex]) {
          val = clean(el.options[el.selectedIndex].text);
        } else {
          val = clean(el.value);
        }
        if (!val) return;
        items.push([labelOf(el) || name, val]);
      });
    }

    var used = {};
    function take(re) {
      for (var i = 0; i < items.length; i++) {
        if (used[i]) continue;
        var k = String(items[i][0]).toLowerCase();
        if (re.test(k)) { used[i] = 1; return items[i][1]; }
      }
      return "";
    }

    var out = {};
    var name = take(NAME_RE);
    var email = take(EMAIL_RE);
    var phone = take(PHONE_RE);
    var message = take(MSG_RE);
    if (name) out["이름"] = name;
    if (email) out["이메일"] = email;
    if (phone) out["연락처"] = phone;
    if (!message) {
      // 문의 항목이 따로 없는 폼은 나머지 입력값을 한 줄로 요약해 문의내용 자리에 남긴다
      var summary = [];
      items.forEach(function (it, i) {
        if (used[i] || summary.length >= 4) return;
        used[i] = 1;
        summary.push(it[0] + ": " + it[1]);
      });
      message = summary.join(" · ");
    }
    if (message) out["문의 내용"] = message;

    items.forEach(function (it, i) {
      if (used[i]) return;
      var key = it[0];
      if (Object.prototype.hasOwnProperty.call(out, key)) key = key + " (" + i + ")";
      out[key] = it[1];
    });

    if (extra) {
      Object.keys(extra).forEach(function (k) {
        var v = clean(extra[k]);
        if (v) out[k] = v;
      });
    }
    return out;
  }

  function send(site, formName, data) {
    var keys = data ? Object.keys(data) : [];
    if (!keys.length) return Promise.resolve(false);
    var payload = JSON.stringify({ site: site, form: formName || "", page: w.location.href, fields: data });
    var headers = { "Content-Type": "text/plain;charset=utf-8" };
    var plain = { method: "POST", headers: headers, body: payload };

    return fetch(ENDPOINT, plain).then(function (res) {
      return res.text().then(function (text) {
        var json = null;
        try { json = JSON.parse(text); } catch (err) { json = null; }
        if (json && json.ok === true) return true;
        if (json && json.ok === false) return false;
        return !!res.ok;
      });
    }).catch(function () {
      return fetch(ENDPOINT, {
        method: "POST",
        mode: "no-cors",
        headers: headers,
        body: payload
      }).then(function () { return true; }).catch(function () { return false; });
    });
  }

  function sendForm(site, formName, form, extra) {
    return send(site, formName, collect(form, extra));
  }

  /* ---------------- 스팸 봇 차단 (허니팟 + 초고속 제출) ----------------
     화면에 보이지 않는 허니팟 필드에 값이 차 있거나, 페이지가 뜬 뒤 1.5초 안에
     자동 제출되면 사람이 쓴 신청서가 아니라고 보고, 실제 접수(Apps Script)를 부르지 않는다.
     허니팟 필드 이름은 밑줄로 시작해 collect()가 보내지 않으므로 접수 내용에는 섞이지 않는다. */
  var T0 = (w.performance && typeof w.performance.now === "function") ? w.performance.now() : new Date().getTime();
  var MIN_FILL_MS = 1500;
  var HONEY_SELECTOR = 'input[name="_gotcha"], input[name="_honey"], input[name="_hp"], [data-spam-trap]';

  function nowMs() {
    return (w.performance && typeof w.performance.now === "function") ? w.performance.now() : new Date().getTime();
  }

  function honeypotFilled(form) {
    if (!form || !form.querySelectorAll) return false;
    var els = form.querySelectorAll(HONEY_SELECTOR);
    for (var i = 0; i < els.length; i++) {
      if (clean(els[i].value)) return true;
    }
    return false;
  }

  // 빈 문자열이면 사람이 쓴 신청서, 값이 있으면 봇으로 본 이유(honeypot·too_fast)
  function botReason(form) {
    if (honeypotFilled(form)) return "honeypot";
    if (nowMs() - T0 < MIN_FILL_MS) return "too_fast";
    return "";
  }

  function isBot(form) {
    var reason = botReason(form);
    if (reason && w.console && w.console.info) {
      w.console.info("[intake] 스팸으로 판단해 접수를 보내지 않습니다: " + reason);
    }
    return !!reason;
  }

  w.Intake = {
    endpoint: ENDPOINT,
    collect: collect,
    send: send,
    sendForm: sendForm,
    isBot: isBot,
    botReason: botReason,
    minFillMs: MIN_FILL_MS
  };
})(window);
