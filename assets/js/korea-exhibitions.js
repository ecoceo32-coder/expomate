/* =========================================================
   ExpoMate — 2027 한국 전시회 캘린더 (/korea-exhibitions/)
   data/korea-exhibitions-2027.json 을 읽어
   요약 스트립 · 월간 캘린더 · 목록 뷰 · 상세 팝업을 그린다.
   ========================================================= */
(function () {
  "use strict";

  var DATA_URL = "../data/korea-exhibitions-2027.json";
  var VENUE_ORDER = { COEX: 0, KINTEX: 1, BEXCO: 2 };
  var VENUE = {
    COEX: { short: "COEX", name: "코엑스(COEX)" },
    KINTEX: { short: "KINTEX", name: "킨텍스(KINTEX)" },
    BEXCO: { short: "BEXCO", name: "벡스코(BEXCO)" }
  };
  var WEEKDAY = ["일", "월", "화", "수", "목", "금", "토"];
  var MOBILE_MQ = "(max-width: 720px)";

  var $ = function (sel, ctx) { return (ctx || document).querySelector(sel); };
  var $$ = function (sel, ctx) { return Array.prototype.slice.call((ctx || document).querySelectorAll(sel)); };

  var state = { venue: "ALL", view: "calendar", month: 0, query: "" };
  var payload = null;
  var items = [];
  var byId = {};
  var year = 2027;

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function toISO(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
  function parseISO(s) { var p = s.split("-"); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function isMobile() { return window.matchMedia && window.matchMedia(MOBILE_MQ).matches; }

  function fmtDateLong(iso) {
    var d = parseISO(iso);
    return d.getFullYear() + "." + pad(d.getMonth() + 1) + "." + pad(d.getDate()) + ".(" + WEEKDAY[d.getDay()] + ")";
  }
  function fmtMD(iso) {
    var d = parseISO(iso);
    return pad(d.getMonth() + 1) + "." + pad(d.getDate());
  }
  function periodShort(it) {
    var s = it.start_date, e = it.end_date;
    if (s === e) return fmtMD(s);
    if (s.slice(0, 4) === e.slice(0, 4)) return fmtMD(s) + " – " + fmtMD(e);
    return s.slice(0, 4) + "." + fmtMD(s) + " – " + e.slice(0, 4) + "." + fmtMD(e);
  }
  function periodLong(it) {
    var s = it.start_date, e = it.end_date;
    if (s === e) return fmtDateLong(s);
    var days = Math.round((parseISO(e) - parseISO(s)) / 86400000) + 1;
    return fmtDateLong(s) + " – " + fmtDateLong(e) + " · " + days + "일간";
  }

  function sortItems(a, b) {
    return (a.start_date < b.start_date ? -1 : a.start_date > b.start_date ? 1 : 0) ||
      ((VENUE_ORDER[a.venue] || 0) - (VENUE_ORDER[b.venue] || 0)) ||
      a.title.localeCompare(b.title, "ko");
  }

  function normQuery() { return (state.query || "").trim().toLowerCase(); }

  function matches(it, q) {
    if (state.venue !== "ALL" && it.venue !== state.venue) return false;
    if (!q) return true;
    var hay = [it.title, it.hall, it.host, it.category, it.venue].join(" ").toLowerCase();
    return q.split(/\s+/).every(function (w) { return hay.indexOf(w) !== -1; });
  }

  function filtered() {
    var q = normQuery();
    return items.filter(function (it) { return matches(it, q); });
  }

  function overlapsMonth(it, m) {
    var s = new Date(year, m, 1), e = new Date(year, m + 1, 0);
    return it.start_date <= toISO(e) && it.end_date >= toISO(s);
  }

  function eventsOn(iso) {
    return filtered().filter(function (it) { return it.start_date <= iso && iso <= it.end_date; }).sort(sortItems);
  }

  /* ---------------- 요약 스트립 · 칩 숫자 ---------------- */
  function renderCounts() {
    var c = payload.counts || {};
    var set = function (id, v) { var el = $(id); if (el) el.innerHTML = String(v == null ? 0 : v) + "<small>건</small>"; };
    set("#kx-count-total", c.total);
    set("#kx-count-COEX", c.COEX);
    set("#kx-count-KINTEX", c.KINTEX);
    set("#kx-count-BEXCO", c.BEXCO);
    $$(".kx-chip").forEach(function (chip) {
      var v = chip.getAttribute("data-venue");
      var n = $(".kx-chip-n", chip);
      if (n) n.textContent = v === "ALL" ? (c.total || 0) : (c[v] || 0);
    });
    var asof = $("#kx-asof"); if (asof && payload.as_of) asof.textContent = payload.as_of;
    var asofFoot = $("#kx-asof-foot"); if (asofFoot && payload.as_of) asofFoot.textContent = payload.as_of;
    var upd = $("#kx-updated");
    if (upd && payload.updated_at) {
      var t = String(payload.updated_at).replace("T", " ").slice(0, 16);
      upd.textContent = t;
    }
  }

  function buildMonthSelect() {
    var sel = $("#kx-month");
    if (!sel) return;
    var months = payload.months || {};
    var html = "";
    for (var m = 0; m < 12; m++) {
      var key = pad(m + 1);
      html += '<option value="' + m + '">' + year + "년 " + (m + 1) + "월 (" + (months[key] || 0) + "건)</option>";
    }
    sel.innerHTML = html;
    sel.value = String(state.month);
  }

  function syncControls() {
    $$(".kx-chip").forEach(function (chip) {
      var on = chip.getAttribute("data-venue") === state.venue;
      chip.classList.toggle("is-active", on);
      chip.setAttribute("aria-pressed", on ? "true" : "false");
    });
    $$(".kx-vt").forEach(function (btn) {
      var on = btn.getAttribute("data-view") === state.view;
      btn.classList.toggle("is-active", on);
      btn.setAttribute("aria-pressed", on ? "true" : "false");
    });
    var sel = $("#kx-month"); if (sel) sel.value = String(state.month);
    var prev = $("#kx-prev"); if (prev) prev.disabled = state.month <= 0;
    var next = $("#kx-next"); if (next) next.disabled = state.month >= 11;
  }

  /* ---------------- 결과 문장 ---------------- */
  function renderResult(count) {
    var el = $("#kx-result");
    if (!el) return;
    var q = normQuery();
    var vname = state.venue === "ALL" ? "전시장 전체" : VENUE[state.venue].short;
    var txt;
    if (state.view === "list" && q) {
      txt = "<strong>‘" + esc(state.query.trim()) + "’</strong> 검색 결과 · " + year + "년 전체 <strong>" + count + "건</strong>";
    } else {
      txt = year + "년 <strong>" + (state.month + 1) + "월</strong> · " + esc(vname) + (q ? " · ‘" + esc(state.query.trim()) + "’" : "") + " <strong>" + count + "건</strong>";
    }
    el.innerHTML = txt;
  }

  /* ---------------- 캘린더 뷰 ---------------- */
  function renderCalendar() {
    var wrap = $("#kx-calendar"), grid = $("#kx-grid");
    if (!wrap || !grid) return;
    var q = normQuery();
    var list = filtered();
    var m = state.month;
    var first = new Date(year, m, 1);
    var last = new Date(year, m + 1, 0);
    var start = new Date(year, m, 1 - first.getDay());
    var end = new Date(year, m, last.getDate() + (6 - last.getDay()));
    var total = Math.round((end - start) / 86400000) + 1;
    var today = toISO(new Date());
    var html = "";

    for (var i = 0; i < total; i++) {
      var d = new Date(start.getFullYear(), start.getMonth(), start.getDate() + i);
      var iso = toISO(d);
      var evs = list.filter(function (it) { return it.start_date <= iso && iso <= it.end_date; }).sort(sortItems);
      var cls = "kx-day";
      if (d.getMonth() !== m) cls += " is-out";
      if (d.getDay() === 0) cls += " is-sun";
      if (d.getDay() === 6) cls += " is-sat";
      if (iso === today) cls += " is-today";

      html += '<div class="' + cls + '" data-date="' + iso + '">';
      html += '<div class="kx-day-top">';
      if (evs.length) {
        html += '<button type="button" class="kx-day-num" data-kx-day="' + iso + '" aria-label="' +
          (d.getMonth() + 1) + "월 " + d.getDate() + "일 행사 " + evs.length + '건 보기">' + d.getDate() + "</button>";
      } else {
        html += '<span class="kx-day-num">' + d.getDate() + "</span>";
      }
      if (evs.length > 2) {
        html += '<button type="button" class="kx-day-more" data-kx-day="' + iso + '" aria-label="' +
          (d.getMonth() + 1) + "월 " + d.getDate() + "일 행사 " + evs.length + '건 모두 보기">외 ' + (evs.length - 2) + "건</button>";
      }
      html += "</div>";

      if (evs.length) {
        html += '<ul class="kx-events">';
        evs.slice(0, 2).forEach(function (it) {
          html += '<li><button type="button" class="kx-ev v-' + it.venue + '" data-kx-id="' + esc(it.id) +
            '" title="' + esc(it.title) + '"><span class="kx-ev-v">' + it.venue + '</span><span class="kx-ev-t">' +
            esc(it.title) + "</span></button></li>";
        });
        html += "</ul>";

        var dots = "";
        evs.slice(0, 4).forEach(function (it) { dots += '<i class="kx-dot v-' + it.venue + '"></i>'; });
        html += '<span class="kx-day-dots" aria-hidden="true">' + dots + "</span>";
        html += '<span class="kx-day-count" aria-hidden="true">' + evs.length + "건</span>";
      }
      html += "</div>";
    }
    grid.innerHTML = html;

    var monthCount = list.filter(function (it) { return overlapsMonth(it, m); }).length;
    renderResult(monthCount);
    var nr = $("#kx-noresult");
    if (nr) nr.hidden = monthCount !== 0;
  }

  /* ---------------- 목록 뷰 ---------------- */
  function renderList() {
    var box = $("#kx-list");
    if (!box) return;
    var q = normQuery();
    var list = filtered();
    if (!q) list = list.filter(function (it) { return overlapsMonth(it, state.month); });
    list = list.slice().sort(sortItems);

    if (!list.length) {
      box.innerHTML = '<div class="kx-empty">조건에 맞는 전시회가 없습니다. 전시장이나 검색어를 바꿔 보세요.</div>';
      renderResult(0);
      return;
    }
    var html = "";
    list.forEach(function (it) {
      var host = it.host ? " · 주최 " + esc(it.host) : "";
      html += '<article class="kx-row"><button type="button" class="kx-row-btn" data-kx-id="' + esc(it.id) + '">' +
        '<span class="kx-row-date"><strong>' + esc(periodShort(it)) + "</strong><span>" +
        (it.start_date === it.end_date ? "1일" : Math.round((parseISO(it.end_date) - parseISO(it.start_date)) / 86400000) + 1 + "일") +
        "</span></span>" +
        '<span class="kx-row-body">' +
        '<span class="kx-row-tags"><span class="kx-badge v-' + it.venue + '">' + it.venue + '</span><span class="kx-tag">' + esc(it.category) + "</span></span>" +
        '<span class="kx-row-title">' + esc(it.title) + "</span>" +
        '<span class="kx-row-meta">' + esc(VENUE[it.venue].name) + (it.hall ? " · " + esc(it.hall) : "") + host + "</span>" +
        "</span></button></article>";
    });
    box.innerHTML = html;
    renderResult(list.length);
  }

  function render() {
    syncControls();
    var isCal = state.view === "calendar";
    var cal = $("#kx-calendar"), lst = $("#kx-list");
    if (cal) cal.hidden = !isCal;
    if (lst) lst.hidden = isCal;
    if (isCal) { renderCalendar(); } else { renderList(); }
  }

  /* ---------------- 모달 ---------------- */
  var lastFocus = null;

  function openModal(el, sheet) {
    if (!el) return;
    lastFocus = document.activeElement;
    el.classList.toggle("is-sheet", !!sheet);
    el.hidden = false;
    document.body.classList.add("kx-lock");
    var x = $(".kx-modal-x", el);
    if (x) x.focus();
  }
  function closeModal(el) {
    if (!el || el.hidden) return;
    el.hidden = true;
    if (!$$(".kx-modal").some(function (m) { return !m.hidden; })) {
      document.body.classList.remove("kx-lock");
    }
    if (lastFocus && lastFocus.focus) { try { lastFocus.focus(); } catch (e) {} }
  }
  function closeAll() { $$(".kx-modal").forEach(function (m) { closeModal(m); }); }

  function openDay(iso) {
    var evs = eventsOn(iso);
    if (!evs.length) return;
    var d = parseISO(iso);
    var title = $("#kx-day-title");
    if (title) title.textContent = (d.getMonth() + 1) + "월 " + d.getDate() + "일 (" + WEEKDAY[d.getDay()] + ") · " + evs.length + "건";
    var body = $("#kx-day-body");
    if (body) {
      var html = '<div class="kx-daylist">';
      evs.forEach(function (it) {
        html += '<button type="button" class="kx-dayitem" data-kx-id="' + esc(it.id) + '">' +
          '<span class="kx-dayitem-tags"><span class="kx-badge v-' + it.venue + '">' + it.venue + '</span>' +
          '<span class="kx-tag">' + esc(it.category) + "</span></span>" +
          '<span class="kx-dayitem-title">' + esc(it.title) + "</span>" +
          '<span class="kx-dayitem-meta">' + esc(periodLong(it)) + (it.hall ? " · " + esc(it.hall) : "") + "</span></button>";
      });
      html += "</div>";
      body.innerHTML = html;
    }
    openModal($("#kx-day-modal"), isMobile());
  }

  function openDetail(id) {
    var it = byId[id];
    if (!it) return;
    var title = $("#kx-detail-title");
    if (title) title.textContent = it.title;
    var body = $("#kx-detail-body");
    if (body) {
      var meta = "";
      meta += "<dt>기간</dt><dd>" + esc(periodLong(it)) + "</dd>";
      meta += "<dt>전시장</dt><dd>" + esc(VENUE[it.venue].name) + (it.hall ? " · " + esc(it.hall) : "") + "</dd>";
      meta += "<dt>분류</dt><dd>" + esc(it.category) + "</dd>";
      if (it.host) meta += "<dt>주최</dt><dd>" + esc(it.host) + "</dd>";

      var links = "";
      if (it.url) links += '<a class="kx-link-out" href="' + esc(it.url) + '" target="_blank" rel="noopener">공식 페이지 보기 <span aria-hidden="true">↗</span></a>';
      if (it.homepage) links += '<a class="kx-link-out" href="' + esc(it.homepage) + '" target="_blank" rel="noopener">주최 측 홈페이지 <span aria-hidden="true">↗</span></a>';

      var href = "/?expo=" + encodeURIComponent(it.title) + "&amp;utm_source=" + encodeURIComponent("한국전시회일정") + "#apply";
      body.innerHTML =
        '<div class="kx-detail-tags"><span class="kx-badge v-' + it.venue + '">' + it.venue + "</span>" +
        '<span class="kx-tag">' + esc(it.category) + "</span></div>" +
        '<dl class="kx-detail-meta">' + meta + "</dl>" +
        (links ? '<div class="kx-detail-links">' + links + "</div>" : "") +
        '<div class="kx-detail-actions"><a class="btn btn-primary btn-lg" href="' + href + '">이 전시회 대리참관·통역 신청</a></div>' +
        '<p class="kx-detail-note">신청서에 전시회명이 자동으로 들어갑니다. 일정과 장소는 주최 측 사정으로 바뀔 수 있으니 방문 전에 공식 페이지를 다시 확인해 주세요.</p>';
    }
    openModal($("#kx-detail-modal"), isMobile());
  }

  /* ---------------- 이벤트 ---------------- */
  function bind() {
    $$(".kx-chip").forEach(function (chip) {
      chip.addEventListener("click", function () {
        state.venue = chip.getAttribute("data-venue");
        render();
      });
    });
    $$(".kx-vt").forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.view = btn.getAttribute("data-view");
        render();
      });
    });
    var sel = $("#kx-month");
    if (sel) sel.addEventListener("change", function () {
      state.month = parseInt(sel.value, 10) || 0;
      render();
    });
    var prev = $("#kx-prev"), next = $("#kx-next");
    if (prev) prev.addEventListener("click", function () { if (state.month > 0) { state.month--; render(); } });
    if (next) next.addEventListener("click", function () { if (state.month < 11) { state.month++; render(); } });

    var q = $("#kx-q"), timer = null;
    if (q) q.addEventListener("input", function () {
      clearTimeout(timer);
      timer = setTimeout(function () { state.query = q.value || ""; render(); }, 160);
    });

    document.addEventListener("click", function (e) {
      var t = e.target;
      if (!t || !t.closest) return;

      if (t.closest("[data-kx-close]")) {
        var m = t.closest(".kx-modal");
        if (m) closeModal(m);
        return;
      }
      var more = t.closest("[data-kx-day]");
      if (more) { openDay(more.getAttribute("data-kx-day")); return; }
      var ev = t.closest("[data-kx-id]");
      if (ev) {
        var dayModal = ev.closest("#kx-day-modal");
        if (dayModal) closeModal(dayModal);
        openDetail(ev.getAttribute("data-kx-id"));
        return;
      }
      if (isMobile()) {
        var cell = t.closest(".kx-day");
        if (cell) { openDay(cell.getAttribute("data-date")); }
      }
    });

    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape") return;
      $$(".kx-modal").forEach(function (m) {
        if (!m.hidden) { e.preventDefault(); closeModal(m); }
      });
    });

    var mq = window.matchMedia ? window.matchMedia(MOBILE_MQ) : null;
    if (mq && mq.addEventListener) {
      mq.addEventListener("change", function () {
        $$(".kx-modal").forEach(function (m) { if (!m.hidden) closeModal(m); });
      });
    }
  }

  function setDefaultMonth() {
    var now = new Date();
    if (now.getFullYear() === year) state.month = now.getMonth();
    else state.month = 0;
  }

  function init() {
    bind();
    fetch(DATA_URL, { cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(function (data) {
        payload = data;
        year = data.year || 2027;
        items = (data.items || []).slice().sort(sortItems);
        byId = {};
        items.forEach(function (it) { byId[it.id] = it; });
        setDefaultMonth();
        renderCounts();
        buildMonthSelect();
        render();
      })
      .catch(function (err) {
        var el = $("#kx-result");
        if (el) el.innerHTML = "전시회 일정을 불러오지 못했습니다. 잠시 뒤 다시 새로고침해 주세요. (" + esc(err.message || err) + ")";
        if (window.console) console.error("[korea-exhibitions] data load failed", err);
      });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
