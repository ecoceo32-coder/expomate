/* ExpoMate — exhibitions.js
   /exhibitions/ 전시회 정보 페이지
   - data/exhibitions.json (AKEI 국내 · KOTRA GEP 해외) 을 읽어 카드로 그린다.
   - 탭(국내/해외), 검색어, 월, 전시장·국가 필터, 더 보기.
   - 5개 언어: UI 문구는 ExpoMateI18n.t(), 언어가 바뀌면 목록을 다시 그린다. */
(function () {
  "use strict";

  var $ = function (sel, ctx) { return (ctx || document).querySelector(sel); };
  var listEl = $("#ex-list");
  if (!listEl) return;

  function t(ko) {
    return (window.ExpoMateI18n && window.ExpoMateI18n.t) ? window.ExpoMateI18n.t(ko) : ko;
  }
  function lang() {
    return (window.ExpoMateI18n && window.ExpoMateI18n.get) ? window.ExpoMateI18n.get() : "ko";
  }
  function nfmt(n) {
    try { return Number(n).toLocaleString(lang() === "ko" ? "ko-KR" : lang()); } catch (e) { return String(n); }
  }

  var PAGE = 24;
  var state = { tab: "domestic", q: "", month: "", place: "", limit: PAGE };
  var DATA = null;
  var LOAD_ERROR = false;

  var MONTH_NAMES = {
    en: ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    zh: ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"],
    ja: ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "11月", "12月"],
    vi: ["Tháng 1", "Tháng 2", "Tháng 3", "Tháng 4", "Tháng 5", "Tháng 6", "Tháng 7", "Tháng 8", "Tháng 9", "Tháng 10", "Tháng 11", "Tháng 12"]
  };

  function pad(n) { return n < 10 ? "0" + n : String(n); }
  function parse(iso) {
    if (!iso) return null;
    var p = iso.split("-");
    return new Date(Number(p[0]), Number(p[1]) - 1, Number(p[2]));
  }
  function today() {
    var d = new Date();
    return new Date(d.getFullYear(), d.getMonth(), d.getDate());
  }
  function dayDiff(a, b) {
    return Math.round((b - a) / 86400000);
  }
  function fmtDate(d, opts) {
    if (!d) return "";
    var l = lang();
    var y = d.getFullYear(), m = d.getMonth() + 1, day = d.getDate();
    if (l === "ko") return y + "." + pad(m) + "." + pad(day);
    if (l === "zh" || l === "ja") return y + "年" + m + "月" + day + "日";
    var names = MONTH_NAMES[l] || MONTH_NAMES.en;
    return (l === "vi" ? "ngày " : "") + day + " " + names[m - 1] + (l === "vi" ? ", " : " ") + y;
  }
  function fmtShort(d) {
    var l = lang();
    var m = d.getMonth() + 1, day = d.getDate();
    if (l === "ko") return pad(m) + "." + pad(day);
    if (l === "zh" || l === "ja") return m + "月" + day + "日";
    var names = MONTH_NAMES[l] || MONTH_NAMES.en;
    return (l === "vi" ? "ngày " : "") + day + " " + names[m - 1];
  }
  function periodText(item) {
    var s = parse(item.start), e = parse(item.end);
    if (!s) return "";
    if (!e || item.start === item.end) return fmtDate(s);
    if (s.getFullYear() === e.getFullYear()) return fmtDate(s) + " – " + fmtShort(e);
    return fmtDate(s) + " – " + fmtDate(e);
  }
  function monthKey(iso) { return iso ? iso.slice(0, 7) : ""; }
  function monthLabel(key) {
    var p = key.split("-");
    var l = lang();
    var y = p[0], m = Number(p[1]);
    if (l === "ko") return y + "년 " + m + "월";
    if (l === "zh" || l === "ja") return y + "年" + m + "月";
    var names = MONTH_NAMES[l] || MONTH_NAMES.en;
    return names[m - 1] + " " + y;
  }
  function status(item) {
    var s = parse(item.start), e = parse(item.end), now = today();
    if (!s) return { cls: "is-far", text: "" };
    if (s <= now && (!e || e >= now)) return { cls: "is-live", text: t("진행중"), live: true };
    var d = dayDiff(now, s);
    return { cls: d <= 30 ? "is-soon" : "is-far", text: "D-" + d };
  }

  function rows() {
    if (!DATA) return [];
    return (state.tab === "overseas" ? DATA.overseas : DATA.domestic) || [];
  }
  function placeOf(item) {
    return state.tab === "overseas" ? (item.country || "") : (item.venue || "");
  }
  function matches(item) {
    if (state.month && monthKey(item.start) !== state.month) return false;
    if (state.place && placeOf(item) !== state.place) return false;
    if (state.q) {
      var hay = [item.name, item.name_en, item.name_short, item.venue, item.host, item.field, item.country, item.city]
        .join(" ").toLowerCase();
      var q = state.q.toLowerCase();
      if (/^[a-z0-9 &+./-]+$/.test(q)) {
        // 영문·숫자 검색어는 단어 경계에서 시작하는 곳만 찾는다 (예: CES ≠ proCESsing)
        var idx = hay.indexOf(q), hit = false;
        while (idx !== -1) {
          if (idx === 0 || !/[a-z0-9]/.test(hay.charAt(idx - 1))) { hit = true; break; }
          idx = hay.indexOf(q, idx + 1);
        }
        if (!hit) return false;
      } else if (hay.indexOf(q) === -1) {
        return false;
      }
    }
    return true;
  }
  function filtered() { return rows().filter(matches); }

  /* ---------- 필터 UI ---------- */
  function buildMonthOptions() {
    var sel = $("#ex-month");
    if (!sel) return;
    var keys = {};
    rows().forEach(function (it) { var k = monthKey(it.start); if (k) keys[k] = (keys[k] || 0) + 1; });
    var sorted = Object.keys(keys).sort();
    if (state.month && sorted.indexOf(state.month) === -1) state.month = "";
    var html = '<option value="">' + esc(t("전체 월")) + "</option>";
    sorted.forEach(function (k) {
      html += '<option value="' + k + '"' + (k === state.month ? " selected" : "") + ">" +
        esc(monthLabel(k)) + " (" + keys[k] + ")</option>";
    });
    sel.innerHTML = html;
  }
  function buildPlaceOptions() {
    var sel = $("#ex-place");
    var label = $("#ex-place-label");
    if (!sel) return;
    if (label) label.textContent = state.tab === "overseas" ? t("국가") : t("전시장");
    var counts = {};
    rows().forEach(function (it) {
      var p = placeOf(it);
      if (p) counts[p] = (counts[p] || 0) + 1;
    });
    var sorted = Object.keys(counts).sort(function (a, b) { return counts[b] - counts[a] || a.localeCompare(b, "ko"); });
    if (state.place && sorted.indexOf(state.place) === -1) state.place = "";
    var head = state.tab === "overseas" ? t("전체 국가") : t("전체 전시장");
    var html = '<option value="">' + esc(head) + "</option>";
    sorted.forEach(function (p) {
      html += '<option value="' + esc(p) + '"' + (p === state.place ? " selected" : "") + ">" +
        esc(p) + " (" + counts[p] + ")</option>";
    });
    sel.innerHTML = html;
  }

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  function applyHref(item) {
    var name = item.name + (item.name_en ? " (" + item.name_en + ")" : "");
    var q = "expo=" + encodeURIComponent(name);
    if (state.tab === "overseas") q += "&type=overseas";
    return "/?" + q + "#apply";
  }

  function titleOf(item) {
    if (lang() !== "ko" && item.name_en) return item.name_en;
    return item.name;
  }
  function subOf(item) {
    if (lang() !== "ko" && item.name_en) return item.name !== item.name_en ? item.name : "";
    return item.name_en;
  }

  function card(item) {
    var st = status(item);
    var tags = [];
    var place = state.tab === "overseas"
      ? [item.country, item.city].filter(Boolean).join(" · ")
      : item.venue;
    if (state.tab === "overseas") tags.push('<span class="tag overseas">' + esc(t("해외")) + "</span>");
    if (item.field) tags.push('<span class="tag blue">' + esc(item.field) + "</span>");
    var meta = [];
    meta.push('<div><dt>' + esc(t("기간")) + '</dt><dd class="ex-period">' + esc(periodText(item)) + "</dd></div>");
    if (place) meta.push("<div><dt>" + esc(state.tab === "overseas" ? t("국가·도시") : t("전시장")) + "</dt><dd>" + esc(place) + "</dd></div>");
    if (item.field) meta.push("<div><dt>" + esc(t("분야")) + "</dt><dd>" + esc(item.field) + "</dd></div>");
    if (item.host) meta.push("<div><dt>" + esc(t("주최")) + "</dt><dd>" + esc(item.host) + "</dd></div>");

    var srcLabel = item.source === "AKEI" ? t("AKEI 원문") : (item.source === "ExpoMate" ? t("공식 홈페이지") : t("GEP 원문"));
    var rank = (item.featured && item.featured.rank)
      ? '<span class="gt10-rank" aria-label="' + esc(t("2027 글로벌 10대 전시회")) + ' ' + esc(item.featured.rank) + '">' + esc(item.featured.rank) + "</span>"
      : "";
    return '<article class="ex-card">' +
      '<div class="ex-card-top' + (rank ? " has-rank" : "") + '">' +
        '<span class="ex-status ' + st.cls + '">' + (st.live ? '<span class="pulse" aria-hidden="true"></span>' : "") + esc(st.text) + "</span>" +
        rank +
        '<div class="ex-tags">' + tags.join("") + "</div>" +
      "</div>" +
      "<h3>" + esc(titleOf(item)) + "</h3>" +
      (subOf(item) ? '<p class="ex-name-en">' + esc(subOf(item)) + "</p>" : "") +
      '<dl class="ex-meta">' + meta.join("") + "</dl>" +
      (item.desc ? '<p class="ex-desc">' + esc(item.desc) + "</p>" : "") +
      '<div class="ex-actions">' +
        '<a class="btn btn-primary btn-sm" href="' + applyHref(item) + '">' + esc(t("대리참관 신청")) + "</a>" +
        '<a class="btn btn-ghost btn-sm" href="../recruit/">' + esc(t("통역·코디 지원")) + "</a>" +
        '<a class="ex-src" href="' + esc(item.source_url) + '" target="_blank" rel="noopener">' + esc(srcLabel) + " ↗</a>" +
        (item.homepage && item.homepage !== item.source_url
          ? '<a class="ex-src" href="' + esc(item.homepage) + '" target="_blank" rel="noopener">' + esc(t("공식 홈페이지")) + " ↗</a>"
          : "") +
      "</div>" +
      "</article>";
  }

  function render() {
    var list = filtered();
    var shown = list.slice(0, state.limit);

    $("#count-domestic").textContent = nfmt((DATA && DATA.domestic ? DATA.domestic.length : 0));
    $("#count-overseas").textContent = nfmt((DATA && DATA.overseas ? DATA.overseas.length : 0));

    if (LOAD_ERROR) {
      listEl.innerHTML = '<div class="ex-empty"><strong>' + esc(t("전시회 정보를 불러오지 못했습니다.")) + "</strong>" +
        esc(t("잠시 후 새로 고쳐 주세요. 원문은 AKEI·GEP에서 바로 확인하실 수 있습니다.")) + "</div>";
      $("#ex-summary").textContent = t("전시회 정보를 불러오지 못했습니다.");
      $("#ex-more").hidden = true;
      return;
    }

    if (shown.length) {
      listEl.innerHTML = shown.map(card).join("");
    } else {
      listEl.innerHTML = '<div class="ex-empty"><strong>' + esc(t("조건에 맞는 전시회가 없습니다.")) + "</strong>" +
        esc(t("검색어나 필터를 바꿔 보세요.")) + "</div>";
    }

    var total = list.length;
    $("#ex-summary").innerHTML = t("조건에 맞는 전시회 {n}건")
      .replace("{n}", "<strong>" + nfmt(total) + "</strong>");
    $("#ex-reset").hidden = !(state.q || state.month || state.place);

    var more = $("#ex-more");
    more.hidden = total <= shown.length;
    if (!more.hidden) more.textContent = t("더 보기") + " (" + nfmt(total - shown.length) + ")";
  }

  function syncUpdated() {
    var el = $("#ex-updated");
    if (!el || !DATA) return;
    var d = new Date(DATA.updated_at);
    if (isNaN(d.getTime())) { el.textContent = DATA.updated_at || "-"; return; }
    el.textContent = fmtDate(d) + " " + pad(d.getHours()) + ":" + pad(d.getMinutes());
  }

  function switchTab(tab) {
    if (state.tab === tab) return;
    state.tab = tab;
    state.month = "";
    state.place = "";
    state.limit = PAGE;
    Array.prototype.forEach.call(document.querySelectorAll(".ex-tab"), function (b) {
      var on = b.getAttribute("data-tab") === tab;
      b.classList.toggle("is-active", on);
      b.setAttribute("aria-selected", on ? "true" : "false");
    });
    var panel = $("#ex-list");
    if (panel) panel.setAttribute("aria-labelledby", tab === "overseas" ? "tab-overseas" : "tab-domestic");
    buildMonthOptions();
    buildPlaceOptions();
    render();
  }

  function bind() {
    Array.prototype.forEach.call(document.querySelectorAll(".ex-tab"), function (b) {
      b.addEventListener("click", function () { switchTab(b.getAttribute("data-tab")); });
    });
    var q = $("#ex-q");
    if (q) {
      var timer = null;
      q.addEventListener("input", function () {
        clearTimeout(timer);
        timer = setTimeout(function () {
          state.q = q.value.trim();
          state.limit = PAGE;
          render();
        }, 180);
      });
    }
    var m = $("#ex-month");
    if (m) m.addEventListener("change", function () { state.month = m.value; state.limit = PAGE; render(); });
    var p = $("#ex-place");
    if (p) p.addEventListener("change", function () { state.place = p.value; state.limit = PAGE; render(); });
    var reset = $("#ex-reset");
    if (reset) reset.addEventListener("click", function () {
      state.q = ""; state.month = ""; state.place = ""; state.limit = PAGE;
      if (q) q.value = "";
      if (m) m.value = "";
      if (p) p.value = "";
      render();
    });
    var more = $("#ex-more");
    if (more) more.addEventListener("click", function () { state.limit += PAGE; render(); });
  }

  function load() {
    fetch("../data/exhibitions.json", { cache: "no-store" })
      .then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      })
      .then(function (data) {
        DATA = data;
        LOAD_ERROR = false;
        buildMonthOptions();
        buildPlaceOptions();
        syncUpdated();
        render();
      })
      .catch(function (e) {
        LOAD_ERROR = true;
        if (window.console) console.warn("[exhibitions] load failed", e);
        render();
      });
  }

  bind();
  load();

  if (window.ExpoMateI18n && window.ExpoMateI18n.onChange) {
    window.ExpoMateI18n.onChange(function () {
      buildMonthOptions();
      buildPlaceOptions();
      syncUpdated();
      render();
    });
  }
})();
