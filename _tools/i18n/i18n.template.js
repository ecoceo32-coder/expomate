/* ExpoMate — i18n.js
   자체 5개 언어 전환 (한국어 · English · 中文 · 日本語 · Tiếng Việt)
   - 문구 사전은 _tools/i18n/*.json 에서 만들며 이 파일은 build.py가 생성합니다.
   - 선택 언어는 localStorage(expomate_lang)에 저장되어 페이지를 옮겨도 유지됩니다.
   - ?lang=en 처럼 URL로도 지정할 수 있습니다. */
(function () {
  "use strict";

  var TEXT = __TEXT__;
  var BLOCK = __BLOCK__;

  var SUPPORTED = ["ko", "en", "zh", "ja", "vi"];
  var STORAGE_KEY = "expomate_lang";
  var current = "ko";
  var koTitle = "";

  var textNodes = [];
  var attrNodes = [];
  var blockNodes = [];
  var listeners = [];

  var SKIP_TAGS = { SCRIPT: 1, STYLE: 1, NOSCRIPT: 1, TEXTAREA: 1 };

  function norm(s) {
    return String(s == null ? "" : s).replace(/\s+/g, " ").trim();
  }

  function readStored() {
    try { return window.localStorage.getItem(STORAGE_KEY); } catch (e) { return null; }
  }

  function writeStored(lang) {
    try { window.localStorage.setItem(STORAGE_KEY, lang); } catch (e) { /* private mode */ }
  }

  function queryLang() {
    try {
      var q = new URLSearchParams(window.location.search).get("lang");
      return q && SUPPORTED.indexOf(q) > -1 ? q : null;
    } catch (e) { return null; }
  }

  /* 현재 언어의 문구 (한국어 원문을 키로 사용) */
  function t(ko) {
    if (current === "ko") return ko;
    var map = TEXT[current];
    return (map && map[ko]) || ko;
  }

  function collect() {
    if (!document.body) return;

    var walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null, false);
    var node;
    while ((node = walker.nextNode())) {
      if (node.__expoMateText) continue;
      var parent = node.parentNode;
      if (!parent || SKIP_TAGS[parent.nodeName]) continue;
      if (parent.closest && parent.closest("[data-i18n-block]")) continue;
      var raw = node.nodeValue;
      var key = norm(raw);
      if (!key || !TEXT.en || !Object.prototype.hasOwnProperty.call(TEXT.en, key)) continue;
      node.__expoMateText = true;
      textNodes.push({
        node: node,
        ko: key,
        lead: (raw.match(/^\s*/) || [""])[0],
        tail: (raw.match(/\s*$/) || [""])[0]
      });
    }

    var els = document.body.querySelectorAll("[placeholder],[aria-label],[alt],[title]");
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      ["placeholder", "aria-label", "alt", "title"].forEach(function (attr) {
        if (!el.hasAttribute(attr)) return;
        var flag = "expoMate_" + attr;
        if (el[flag]) return;
        var key = norm(el.getAttribute(attr));
        if (!key || !TEXT.en || !Object.prototype.hasOwnProperty.call(TEXT.en, key)) return;
        el[flag] = true;
        attrNodes.push({ el: el, attr: attr, ko: key });
      });
    }

    var blocks = document.body.querySelectorAll("[data-i18n-block]");
    for (var j = 0; j < blocks.length; j++) {
      var b = blocks[j];
      if (b.__expoMateBlock) continue;
      b.__expoMateBlock = true;
      blockNodes.push({ el: b, key: b.getAttribute("data-i18n-block"), ko: b.innerHTML });
    }
  }

  function applyText(lang) {
    textNodes.forEach(function (item) {
      if (!item.node.isConnected) return;
      var value = lang === "ko" ? item.ko : (TEXT[lang] && TEXT[lang][item.ko]) || item.ko;
      item.node.nodeValue = item.lead + value + item.tail;
    });
    attrNodes.forEach(function (item) {
      if (!item.el.isConnected) return;
      var value = lang === "ko" ? item.ko : (TEXT[lang] && TEXT[lang][item.ko]) || item.ko;
      item.el.setAttribute(item.attr, value);
    });
    blockNodes.forEach(function (item) {
      if (!item.el.isConnected) return;
      var value = item.ko;
      if (lang !== "ko" && BLOCK[item.key] && BLOCK[item.key][lang]) value = BLOCK[item.key][lang];
      item.el.innerHTML = value;
    });
  }

  function applyTitle(lang) {
    if (!koTitle) return;
    document.title = lang === "ko" ? koTitle : (TEXT[lang] && TEXT[lang][koTitle]) || koTitle;
  }

  function setLanguage(lang, opts) {
    if (SUPPORTED.indexOf(lang) === -1) lang = "ko";
    collect();
    current = lang;
    applyText(lang);
    applyTitle(lang);
    try { document.documentElement.setAttribute("lang", lang === "zh" ? "zh-CN" : lang); } catch (e) {}
    var sel = document.getElementById("lang-select");
    if (sel && sel.value !== lang) sel.value = lang;
    if (!opts || !opts.silent) writeStored(lang);
    for (var i = 0; i < listeners.length; i++) {
      try { listeners[i](lang); } catch (e) {}
    }
  }

  function bindSelect() {
    var sel = document.getElementById("lang-select");
    if (!sel || sel.__expoMateBound) return;
    sel.__expoMateBound = true;
    sel.addEventListener("change", function () { setLanguage(sel.value); });
  }

  function init() {
    koTitle = document.title;
    collect();
    bindSelect();
    var initial = queryLang() || readStored() || "ko";
    if (initial !== "ko") {
      setLanguage(initial);
    } else {
      current = "ko";
    }
  }

  window.ExpoMateI18n = {
    supported: SUPPORTED,
    get: function () { return current; },
    set: setLanguage,
    t: t,
    onChange: function (fn) { if (typeof fn === "function") listeners.push(fn); },
    refresh: function () { collect(); applyText(current); }
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
