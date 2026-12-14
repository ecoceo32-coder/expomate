/* 홈페이지 통합 접수 헬퍼 (모든 사이트 공용)
   - 구글 Apps Script 웹앱으로 폼 값을 JSON POST 한다.
   - 값은 화면에 보이는 라벨(질문 이름)을 키로 모아, 관리자 메일·시트에서 읽기 쉽게 남긴다.
   - CORS 로 응답을 읽을 수 있으면 ok 여부로 성공을 판정하고,
     막혀 있으면 같은 내용을 no-cors 로 한 번 더 보낸 뒤 접수된 것으로 처리한다.
     (같은 내용은 서버에서 10분간 중복으로 걸러 내므로 두 번 행이 생기지 않는다.) */
(function (w) {
  "use strict";

  var ENDPOINT = "https://script.google.com/macros/s/AKfycbzUdCHz-QzJ_j--yq1klr6GLsvODcN6lSFvLZ2AtEyr4Tjj36pgZISmFRJFI0fgggoC/exec";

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
    var out = {};
    if (!form) return extra || {};
    var els = form.querySelectorAll("input[name], select[name], textarea[name]");
    Array.prototype.forEach.call(els, function (el) {
      var name = el.name || "";
      if (!name || name.charAt(0) === "_") return;
      if (name === "site" || name === "form" || name === "page") return;
      if (el.type === "hidden" && (name === "email" || name === "subject" || name === "_subject")) return;
      if (el.type === "checkbox") return;
      if (el.type === "password" || el.type === "file" || el.type === "submit" || el.type === "button") return;
      if (el.type === "checkbox" && !el.checked) return;
      var val;
      if (el.tagName === "SELECT" && el.selectedIndex > -1 && el.options[el.selectedIndex]) {
        val = clean(el.options[el.selectedIndex].text);
      } else {
        val = clean(el.value);
      }
      if (!val) return;
      var key = labelOf(el) || name;
      if (Object.prototype.hasOwnProperty.call(out, key)) key = key + " (" + name + ")";
      out[key] = val;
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

  w.Intake = { endpoint: ENDPOINT, collect: collect, send: send, sendForm: sendForm };
})(window);
