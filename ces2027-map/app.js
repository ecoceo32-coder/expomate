/* CES 2027 10개국 부스 가이드 허브 — 인터랙션 */
(function () {
  'use strict';
  var D = window.CES_DATA;
  if (!D) { return; }

  var COUNTRIES = D.countries;
  var VENUES = D.venues;
  var COMPANIES = D.companies;
  var META = D.meta;

  var ACCENT = {
    north: '#2563eb', central: '#e86723', south12: '#7c3aed', south3: '#0891b2',
    west: '#0f766e', venetian: '#b45309', eureka: '#db2777', suite: '#64748b'
  };
  var cMap = {}, vMap = {}, cOrder = {}, vOrder = {};
  COUNTRIES.forEach(function (c, i) { cMap[c.code] = c; cOrder[c.code] = i; });
  VENUES.forEach(function (v, i) { vMap[v.key] = v; vOrder[v.key] = i; });

  var hlByCountry = {};
  var hlAll = new Set();
  Object.keys(D.highlights).forEach(function (code) {
    var s = new Set();
    D.highlights[code].forEach(function (x) { s.add(x.n); hlAll.add(x.n); });
    hlByCountry[code] = s;
  });

  var PAGE = 60;
  var state = { country: 'all', hall: 'all', q: '', limit: PAGE };

  // 검색 문자열 미리 계산 (기업명 · 부스 · 카테고리 · 홀 · 국가)
  COMPANIES.forEach(function (x) {
    var v = vMap[x.v] || { ko: '', en: '' };
    var c = cMap[x.c] || { ko: '', en: '' };
    var raw = (x.n + ' ' + x.bs.join(' ') + ' ' + x.k.join(' ') + ' ' + v.ko + ' ' + v.en + ' ' + c.ko + ' ' + c.en).toLowerCase();
    x._s = raw;
    // 단어 경계 검색용 (2글자 이하 검색어의 오매칭 방지: 'LG'가 'AlgoCare'에 걸리지 않도록)
    x._ws = ' ' + raw.replace(/[^a-z0-9가-힣]+/g, ' ').replace(/\s+/g, ' ').trim() + ' ';
  });

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (m) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m];
    });
  }
  function fmt(n) { return Number(n).toLocaleString('ko-KR'); }
  function domain(url) {
    if (!url) { return ''; }
    try { return new URL(url).hostname.replace(/^www\./, ''); }
    catch (e) { return url.replace(/^https?:\/\//, '').split('/')[0]; }
  }
  function safeUrl(url) {
    return /^https?:\/\//i.test(url || '') ? url : '';
  }
  function shortName(s, n) {
    s = String(s);
    return s.length > n ? s.slice(0, n - 1).trim() + '…' : s;
  }
  function venueKo(key) { return (vMap[key] || {}).ko || key; }
  function countryKo(code) { return code === 'all' ? '전체' : (cMap[code] || {}).ko || code; }
  // 나라별 PDF 판본 언어 (링크 라벨에 그대로 표기)
  var LANG_ATTR = {
    Korea: 'ko', USA: 'en', China: 'zh-CN', Taiwan: 'zh-TW', HongKong: 'zh-TW',
    France: 'fr', Japan: 'ja', Canada: 'en', Turkiye: 'tr', Germany: 'de'
  };
  function langOf(c) { return c.lang || c.en; }

  function tokens() {
    return state.q.trim().toLowerCase().split(/\s+/).filter(Boolean);
  }
  function baseFiltered() {
    var toks = tokens();
    return COMPANIES.filter(function (x) {
      if (state.country !== 'all' && x.c !== state.country) { return false; }
      if (toks.length && !toks.every(function (t) {
        if (x._ws.indexOf(' ' + t) !== -1) { return true; }
        return t.length >= 3 && x._s.indexOf(t) !== -1;
      })) { return false; }
      return true;
    });
  }
  function resultList() {
    var b = baseFiltered();
    if (state.hall === 'all') { return b; }
    return b.filter(function (x) { return x.v === state.hall; });
  }
  function countryPool() {
    if (state.country === 'all') { return COMPANIES; }
    return COMPANIES.filter(function (x) { return x.c === state.country; });
  }

  /* ---------- hero stats ---------- */
  function renderHeroStats() {
    var korea = cMap.Korea ? cMap.Korea.count : 0;
    $('hero-stats').innerHTML =
      '<div class="hstat"><b>' + fmt(META.total) + '<small>개사</small></b><span>10개국 참가 기업</span></div>' +
      '<div class="hstat"><b>' + fmt(korea) + '<small>개사</small></b><span>한국 참가 기업</span></div>' +
      '<div class="hstat"><b>7<small>개 홀</small></b><span>+ 스위트 · 미팅룸</span></div>' +
      '<div class="hstat"><b>10<small>종 PDF</small></b><span>나라별 무료 배포</span></div>';
  }

  /* ---------- country tabs ---------- */
  function renderCountryBar() {
    var html = '<button type="button" class="cchip' + (state.country === 'all' ? ' active' : '') + '" data-code="all" role="tab" aria-selected="' + (state.country === 'all') + '">전체 <em>' + fmt(META.total) + '</em></button>';
    COUNTRIES.forEach(function (c) {
      html += '<button type="button" class="cchip' + (state.country === c.code ? ' active' : '') + '" data-code="' + c.code + '" role="tab" aria-selected="' + (state.country === c.code) + '" title="' + esc(c.ko) + ' · ' + esc(langOf(c)) + '">' + esc(c.ko) + ' <em>' + fmt(c.count) + '</em></button>';
    });
    $('country-bar').innerHTML = html;
  }

  /* ---------- downloads ---------- */
  function renderDl() {
    var cur = state.country === 'all' ? null : cMap[state.country];
    $('dl-cur-name').textContent = cur ? cur.ko + ' · ' + langOf(cur) + ' (' + cur.en + ')' : '전체 · 10개국';
    $('dl-cur-meta').textContent = cur
      ? fmt(cur.count) + '개사 · ' + langOf(cur) + '판본 · ' + cur.file
      : '10개국 ' + fmt(META.total) + '개사 · 나라별 PDF 10종 (' + (META.languages || '') + ')';
    var btn = $('dl-cur-btn');
    btn.href = 'pdf/' + (cur ? cur.file : cMap.Korea.file);
    btn.setAttribute('download', '');
    btn.textContent = (cur ? langOf(cur) : '한국어') + ' PDF 무료 다운로드';

    var html = '';
    COUNTRIES.forEach(function (c) {
      html += '<div class="dl-card' + (state.country === c.code ? ' active' : '') + '" data-code="' + c.code + '" role="button" tabindex="0" aria-label="' + esc(c.ko) + ' ' + esc(langOf(c)) + ' 선택">' +
        '<div class="d-ko">' + esc(c.ko) + '</div>' +
        '<div class="d-en">' + esc(c.en.toUpperCase()) + '</div>' +
        '<div class="d-lang" lang="' + (LANG_ATTR[c.code] || 'en') + '">' + esc(langOf(c)) + '</div>' +
        '<div class="d-n">' + fmt(c.count) + '<small>개사</small></div>' +
        '<a class="d-btn" href="pdf/' + encodeURIComponent(c.file) + '" download aria-label="' + esc(c.ko) + ' ' + esc(langOf(c)) + ' PDF 무료 다운로드">' + esc(langOf(c)) + ' PDF 무료 다운로드 →</a>' +
        '</div>';
    });
    $('dl-grid').innerHTML = html;
  }

  /* ---------- hall tabs ---------- */
  function renderHallTabs() {
    var base = baseFiltered();
    var counts = {};
    base.forEach(function (x) { counts[x.v] = (counts[x.v] || 0) + 1; });
    var html = '<button type="button" class="htab' + (state.hall === 'all' ? ' active' : '') + '" data-hall="all">전체 홀 <em>' + fmt(base.length) + '</em></button>';
    VENUES.forEach(function (v) {
      var n = counts[v.key] || 0;
      if (!n) { return; }
      html += '<button type="button" class="htab' + (state.hall === v.key ? ' active' : '') + '" data-hall="' + v.key + '">' + esc(v.ko) + ' <em>' + fmt(n) + '</em></button>';
    });
    $('hall-tabs').innerHTML = html;
  }

  /* ---------- hall cards ---------- */
  function renderHallCards() {
    var pool = countryPool();
    var byVenue = {};
    var counts = {};
    pool.forEach(function (x) {
      (byVenue[x.v] = byVenue[x.v] || []).push(x);
      counts[x.v] = (counts[x.v] || 0) + 1;
    });
    var hlSet = state.country === 'all' ? hlAll : (hlByCountry[state.country] || new Set());
    var html = '';
    VENUES.forEach(function (v) {
      var list = byVenue[v.key] || [];
      if (!list.length) { return; }
      // 대표 기업: 하이라이트 우선, 없으면 알파벳순
      var picked = list.filter(function (x) { return hlSet.has(x.n); });
      if (picked.length < 4) {
        var chosen = new Set(picked.map(function (x) { return x.n; }));
        var alpha = list.slice().sort(function (a, b) { return a.n.toLowerCase() < b.n.toLowerCase() ? -1 : 1; });
        for (var i = 0; i < alpha.length && picked.length < 4; i++) {
          if (!chosen.has(alpha[i].n)) { picked.push(alpha[i]); chosen.add(alpha[i].n); }
        }
      }
      picked = picked.slice(0, 4);
      var chips = picked.map(function (x) {
        return '<span class="h-chip">' + esc(shortName(x.n, 20)) + '<b>' + esc(x.b.split(',')[0]) + '</b></span>';
      }).join('');
      html += '<div class="hcard' + (state.hall === v.key ? ' active' : '') + '" data-hall="' + v.key + '" role="button" tabindex="0" aria-label="' + esc(v.ko) + ' 참가사 보기">' +
        '<div class="h-bar" style="background:' + ACCENT[v.key] + '"></div>' +
        '<div class="h-top"><div><div class="h-ko">' + esc(v.ko) + '</div><div class="h-en">' + esc(v.full) + '</div></div>' +
        '<div class="h-num">' + fmt(list.length) + '<small>개사</small></div></div>' +
        '<div class="h-range">' + (v.bands.length ? '부스 ' + esc(v.range) : esc(v.range)) + '</div>' +
        '<div class="h-desc">' + esc(v.desc) + '</div>' +
        '<div class="h-chips">' + chips + '</div>' +
        '</div>';
    });
    $('hall-cards').innerHTML = html;
  }

  /* ---------- selects ---------- */
  function renderSelects() {
    var sc = $('sel-country');
    var html = '<option value="all">전체 국가 (' + fmt(META.total) + '개사)</option>';
    COUNTRIES.forEach(function (c) {
      html += '<option value="' + c.code + '">' + esc(c.ko) + ' · ' + esc(langOf(c)) + ' (' + fmt(c.count) + '개사)</option>';
    });
    sc.innerHTML = html;
    sc.value = state.country;

    var base = baseFiltered();
    var counts = {};
    base.forEach(function (x) { counts[x.v] = (counts[x.v] || 0) + 1; });
    var sh = $('sel-hall');
    var h = '<option value="all">전체 홀 (' + fmt(base.length) + '개사)</option>';
    VENUES.forEach(function (v) {
      var n = counts[v.key] || 0;
      if (!n && state.hall !== v.key) { return; }
      h += '<option value="' + v.key + '">' + esc(v.ko) + ' (' + fmt(n) + '개사)</option>';
    });
    sh.innerHTML = h;
    sh.value = state.hall;
  }

  /* ---------- table ---------- */
  function renderTable() {
    var res = resultList();
    var total = res.length;
    var rows = res.slice(0, state.limit);
    var cLabel = state.country === 'all' ? '전체 국가' : countryKo(state.country);
    var hLabel = state.hall === 'all' ? '전체 홀' : venueKo(state.hall);
    var sum = '<b>' + esc(cLabel) + '</b> · <b>' + esc(hLabel) + '</b>';
    if (state.q.trim()) { sum += ' · 검색어 “' + esc(state.q.trim()) + '”'; }
    $('result-summary').innerHTML = sum;
    $('result-count').textContent = fmt(total);

    var tbody = '', mlist = '';
    rows.forEach(function (x) {
      var hl = hlAll.has(x.n);
      var dot = hl ? '<span class="dot" title="주요 기업"></span>' : '';
      var url = safeUrl(x.w);
      var dom = domain(x.w);
      var webCell = url ? '<a class="web" href="' + esc(url) + '" target="_blank" rel="noopener nofollow">' + esc(dom) + '</a>' : '<span class="web" style="color:#94a3b8">—</span>';
      var cats = x.k.length ? x.k.join(' · ') : '카테고리 미표기';
      tbody += '<tr>' +
        '<td class="nm">' + dot + '<span>' + esc(x.n) + '</span></td>' +
        '<td class="country">' + esc(countryKo(x.c)) + '</td>' +
        '<td><span class="hall">' + esc(venueKo(x.v)) + '</span></td>' +
        '<td><span class="bt">' + esc(x.b) + '</span></td>' +
        '<td><span class="cat">' + esc(cats) + '</span></td>' +
        '<td>' + webCell + '</td>' +
        '</tr>';

      mlist += '<div class="m-card">' +
        '<div class="m-top"><div class="m-name">' + dot + '<span>' + esc(x.n) + '</span></div><span class="m-booth">' + esc(x.b) + '</span></div>' +
        '<div class="m-meta"><b>' + esc(countryKo(x.c)) + '</b><span>' + esc(venueKo(x.v)) + '</span></div>' +
        '<div class="m-cats">' + esc(cats) + '</div>' +
        (url ? '<a class="m-web" href="' + esc(url) + '" target="_blank" rel="noopener nofollow">' + esc(dom) + '</a>' : '') +
        '</div>';
    });
    $('ex-tbody').innerHTML = tbody;
    $('m-list').innerHTML = mlist;
    $('empty').hidden = total !== 0;

    var moreWrap = $('more-wrap');
    if (total > state.limit) {
      moreWrap.hidden = false;
      $('more-count').textContent = '전체 ' + fmt(total) + '개사 중 ' + fmt(rows.length) + '개사 표시';
    } else {
      moreWrap.hidden = true;
    }
  }

  /* ---------- actions ---------- */
  function setCountry(code) {
    state.country = code;
    state.hall = 'all';
    state.limit = PAGE;
    renderCountryBar();
    renderDl();
    renderHallTabs();
    renderHallCards();
    renderSelects();
    renderTable();
  }
  function setHall(key) {
    state.hall = key;
    state.limit = PAGE;
    renderHallTabs();
    renderHallCards();
    renderSelects();
    renderTable();
  }

  /* ---------- events ---------- */
  $('country-bar').addEventListener('click', function (e) {
    var b = e.target.closest('.cchip');
    if (b) { setCountry(b.getAttribute('data-code')); }
  });
  $('dl-grid').addEventListener('click', function (e) {
    if (e.target.closest('a.d-btn')) { return; }
    var card = e.target.closest('.dl-card');
    if (!card) { return; }
    setCountry(card.getAttribute('data-code'));
    var halls = $('halls');
    if (halls) { halls.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
  });
  $('dl-grid').addEventListener('keydown', function (e) {
    if (e.key !== 'Enter' && e.key !== ' ') { return; }
    var card = e.target.closest('.dl-card');
    if (card) { e.preventDefault(); setCountry(card.getAttribute('data-code')); }
  });
  $('hall-tabs').addEventListener('click', function (e) {
    var b = e.target.closest('.htab');
    if (b) { setHall(b.getAttribute('data-hall')); }
  });
  $('hall-cards').addEventListener('click', function (e) {
    var c = e.target.closest('.hcard');
    if (!c) { return; }
    var key = c.getAttribute('data-hall');
    setHall(state.hall === key ? 'all' : key);
    var search = $('search');
    if (search) { search.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
  });
  $('hall-cards').addEventListener('keydown', function (e) {
    if (e.key !== 'Enter' && e.key !== ' ') { return; }
    var c = e.target.closest('.hcard');
    if (c) { e.preventDefault(); c.click(); }
  });
  $('sel-country').addEventListener('change', function (e) { setCountry(e.target.value); });
  $('sel-hall').addEventListener('change', function (e) { setHall(e.target.value); });
  $('reset-filters').addEventListener('click', function () {
    state.q = '';
    $('q').value = '';
    $('q-clear').hidden = true;
    setCountry('all');
  });
  $('q').addEventListener('input', function (e) {
    state.q = e.target.value;
    state.limit = PAGE;
    $('q-clear').hidden = !state.q;
    renderHallTabs();
    renderSelects();
    renderTable();
  });
  $('q-clear').addEventListener('click', function () {
    state.q = '';
    $('q').value = '';
    $('q-clear').hidden = true;
    state.limit = PAGE;
    renderHallTabs();
    renderSelects();
    renderTable();
    $('q').focus();
  });
  $('more-btn').addEventListener('click', function () {
    state.limit += PAGE;
    renderTable();
  });

  /* ---------- init ---------- */
  renderHeroStats();
  renderCountryBar();
  renderDl();
  renderHallTabs();
  renderHallCards();
  renderSelects();
  renderTable();
})();
