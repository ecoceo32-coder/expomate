/* 엑스포메이트 인력 게시판 — data/coordinators.json 으로 표를 다시 그립니다.
   JS 가 없거나 fetch 가 실패하면 빌드 시 생성된 정적 표가 그대로 남습니다. */
(function () {
  "use strict";

  var LABELS = { domestic: "국내 인력", us: "미주 현지 인력" };
  var ROLES = ["코디", "통역", "코디·통역"];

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

  function render(data) {
    var people = (data && data.people) || [];
    if (!people.length) return;

    ["domestic", "us"].forEach(function (group) {
      var table = document.querySelector('.coord-table[data-group="' + group + '"]');
      if (!table) return;
      var tbody = table.tBodies[0];
      if (!tbody) return;
      var rows = people.filter(function (p) { return p.group === group; });
      var frag = document.createDocumentFragment();
      rows.forEach(function (p) { frag.appendChild(buildRow(p)); });
      tbody.textContent = "";
      tbody.appendChild(frag);

      var countEl = document.querySelector('[data-count-label="' + group + '"]');
      if (countEl) countEl.textContent = rows.length + "명";
      var statEl = document.querySelector('[data-count="' + group + '"]');
      if (statEl) statEl.textContent = rows.length;
    });

    var totalEl = document.querySelector('[data-count="total"]');
    if (totalEl) totalEl.textContent = people.length;

    var updatedEl = document.querySelector(".coord-updated");
    if (updatedEl && data.updated) {
      updatedEl.textContent = "기준일 " + data.updated + " · 이름은 개인정보 보호를 위해 성만 표기했습니다. 지원 희망 분야가 확인된 인력은 이름 아래에 표기했습니다.";
    }

    document.documentElement.setAttribute("data-coordinators-source", "json");
  }

  function load() {
    fetch("data/coordinators.json", { cache: "no-store" })
      .then(function (res) {
        if (!res.ok) throw new Error("HTTP " + res.status);
        return res.json();
      })
      .then(render)
      .catch(function () {
        document.documentElement.setAttribute("data-coordinators-source", "static");
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", load);
  } else {
    load();
  }
})();
