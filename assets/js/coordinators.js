/* 엑스포메이트 인력 게시판 — data/coordinators.json 으로 표를 다시 그립니다.
   JS 가 없거나 fetch 가 실패하면 빌드 시 생성된 정적 표가 그대로 남습니다.
   세계 지도(assets/js/network.js)와 연동: 국가 선택 시 해당 국가 인력만 남기고,
   window.ExpoMateCoordinators.setCountry(code) / 'expo:country-change' 이벤트를 주고받습니다. */
(function () {
  "use strict";

  var LABELS = { domestic: "국내 인력", us: "미주 현지 인력" };
  var ROLES = ["코디", "통역", "코디·통역"];
  var KR_PREFIX = /^(서울|경기|인천|부산|대구|대전|광주|울산|세종|강원|충북|충남|전북|전남|경북|경남|제주|한국)/;
  var COUNTRY_PREFIX = [
    ["미국", "us"], ["싱가포르", "sg"], ["독일", "de"], ["태국", "th"], ["중국", "cn"],
    ["아랍에미리트", "ae"], ["베트남", "vn"], ["스페인", "es"], ["대만", "tw"],
    ["체코", "cz"], ["아르헨티나", "ar"], ["일본", "jp"]
  ];

  var state = {
    active: "",
    meta: {},
    totals: { domestic: 0, us: 0, total: 0 }
  };

  /* 거주 지역 문자열 → 국가 코드 (Python _tools/build_network.py 의 country_code 와 같은 규칙) */
  function countryOf(region) {
    var r = String(region == null ? "" : region).trim();
    if (KR_PREFIX.test(r)) return "kr";
    for (var i = 0; i < COUNTRY_PREFIX.length; i++) {
      if (r.indexOf(COUNTRY_PREFIX[i][0]) === 0) return COUNTRY_PREFIX[i][1];
    }
    return "";
  }

  function esc(value) {
    return String(value == null ? "" : value);
  }

  function buildNameCell(person) {
    var td = document.createElement("td");
    td.setAttribute("data-label", "이름");
    td.className = "c-name";
    var name = document.createElement("span");
    name.className = "c-name-text";
    name.textContent = esc(person.name);
    td.appendChild(name);
    var role = person.role;
    if (role && ROLES.indexOf(role) !== -1) {
      var badge = document.createElement("span");
      badge.className = "role-badge";
      badge.textContent = role;
      td.appendChild(badge);
    }
    return td;
  }

  function buildRow(person) {
    var tr = document.createElement("tr");
    var code = countryOf(person.region);
    if (code) tr.setAttribute("data-country", code);
    tr.appendChild(buildNameCell(person));
    var cells = [
      ["region", "지역", ""],
      ["years", "경력연수", "c-years"],
      ["career", "경력내용", "c-career"]
    ];
    cells.forEach(function (c) {
      var td = document.createElement("td");
      td.textContent = esc(person[c[0]]);
      td.setAttribute("data-label", c[1]);
      if (c[2]) td.className = c[2];
      tr.appendChild(td);
    });
    return tr;
  }

  /* 선택한 국가에 맞춰 표 행·개수·필터 바를 갱신한다. */
  function applyFilter() {
    var code = state.active;
    ["domestic", "us"].forEach(function (group) {
      var table = document.querySelector('.coord-table[data-group="' + group + '"]');
      if (!table) return;
      var rows = table.tBodies[0] ? table.tBodies[0].rows : [];
      var shown = 0;
      for (var i = 0; i < rows.length; i++) {
        var match = !code || rows[i].getAttribute("data-country") === code;
        rows[i].hidden = !match;
        if (match) shown++;
      }
      var section = document.getElementById(group);
      if (section) section.hidden = !!code && shown === 0;
      var countEl = document.querySelector('[data-count-label="' + group + '"]');
      if (countEl) countEl.textContent = shown + "명";
      var subEl = document.querySelector('[data-count-sub="' + group + '"]');
      if (subEl) subEl.textContent = code ? "전체 " + state.totals[group] + "명 중" : "";
    });

    var bar = document.getElementById("coord-filter");
    if (!bar) return;
    var meta = code ? state.meta[code] : null;
    if (code) {
      bar.hidden = false;
      var flag = bar.querySelector("[data-filter-flag]");
      if (flag) {
        flag.src = (meta && meta.flag) || ("assets/flags/" + code + ".svg");
        flag.alt = (meta ? meta.name : code) + " 국기";
      }
      var nameEl = bar.querySelector("[data-filter-name]");
      if (nameEl) nameEl.textContent = meta ? meta.name : code;
      var countEl2 = bar.querySelector("[data-filter-count]");
      if (countEl2) countEl2.textContent = (meta ? meta.total + "명" : "");
    } else {
      bar.hidden = true;
    }
  }

  function setCountry(code, opts) {
    code = code ? String(code) : "";
    state.active = code;
    applyFilter();
    if (!opts || !opts.silent) {
      try {
        var url = window.location.pathname + (code ? "?country=" + encodeURIComponent(code) + "#coord-filter" : "");
        window.history.replaceState(null, "", url);
      } catch (e) { /* ignore */ }
    }
    try {
      if (!opts || !opts.noevent) {
        window.dispatchEvent(new CustomEvent("expo:country-change", { detail: { code: code } }));
      }
    } catch (e) { /* ignore */ }
  }

  function render(data) {
    var people = (data && data.people) || [];
    if (!people.length) return;

    ["domestic", "us"].forEach(function (group) {
      var table = document.querySelector('.coord-table[data-group="' + group + '"]');
      if (!table) return;
      var tbody = table.tBodies[0];
      if (!tbody) return;
      var rows = people.filter(function (p) { return p.group === group; });
      state.totals[group] = rows.length;
      var frag = document.createDocumentFragment();
      rows.forEach(function (p) { frag.appendChild(buildRow(p)); });
      tbody.textContent = "";
      tbody.appendChild(frag);

      var countEl = document.querySelector('[data-count-label="' + group + '"]');
      if (countEl) countEl.textContent = rows.length + "명";
      var statEl = document.querySelector('[data-count="' + group + '"]');
      if (statEl) statEl.textContent = rows.length;
    });

    state.totals.total = people.length;
    var totalEl = document.querySelector('[data-count="total"]');
    if (totalEl) totalEl.textContent = people.length;

    var updatedEl = document.querySelector(".coord-updated");
    if (updatedEl && data.updated) {
      updatedEl.textContent = "기준일 " + data.updated + " · 이름은 개인정보 보호를 위해 성만 표기했습니다. 지원 희망 분야가 확인된 인력은 이름 아래에 표기했습니다.";
    }

    document.documentElement.setAttribute("data-coordinators-source", "json");
    applyFilter();
  }

  function loadMeta() {
    return fetch("data/network.json", { cache: "no-store" })
      .then(function (res) {
        if (!res.ok) throw new Error("HTTP " + res.status);
        return res.json();
      })
      .then(function (net) {
        state.meta = {};
        ((net && net.countries) || []).forEach(function (c) {
          state.meta[c.code] = {
            name: c.name,
            total: c.boardTotal != null ? c.boardTotal : c.total,
            hasBoard: !!c.hasBoard,
            flag: c.flag
          };
        });
        applyFilter();
      })
      .catch(function () { /* 지도 통계가 없어도 게시판은 그대로 동작한다 */ });
  }

  function load() {
    try {
      var initial = new URLSearchParams(window.location.search).get("country") || "";
      // 엑스포메이트 인력 게시판에 글이 있는 국가만 필터를 건다. LOCAL INTERP 전용 국가는 여기서 걸러 줄 글이 없다.
      if (initial && document.querySelector('.coord-table tbody tr[data-country="' + initial.replace(/"/g, "") + '"]')) {
        state.active = initial;
      }
    } catch (e) { /* ignore */ }

    // 정적 행에도 data-country 가 있으므로, JSON 을 기다리지 않고 바로 필터를 건다.
    state.totals.domestic = document.querySelectorAll('.coord-table[data-group="domestic"] tbody tr').length;
    state.totals.us = document.querySelectorAll('.coord-table[data-group="us"] tbody tr').length;
    state.totals.total = state.totals.domestic + state.totals.us;
    applyFilter();
    loadMeta();

    fetch("data/coordinators.json", { cache: "no-store" })
      .then(function (res) {
        if (!res.ok) throw new Error("HTTP " + res.status);
        return res.json();
      })
      .then(render)
      .catch(function () {
        document.documentElement.setAttribute("data-coordinators-source", "static");
      });

    var bar = document.getElementById("coord-filter");
    if (bar) {
      var clear = bar.querySelector("[data-filter-clear]");
      if (clear) clear.addEventListener("click", function () { setCountry(""); });
    }
  }

  window.ExpoMateCoordinators = {
    setCountry: setCountry,
    getCountry: function () { return state.active; },
    countryOf: countryOf
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", load);
  } else {
    load();
  }
})();
