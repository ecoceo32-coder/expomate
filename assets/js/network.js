/* 엑스포메이트 — 글로벌씨엔스 통합 글로벌 네트워크 세계 지도 (엑스포메이트 · LOCAL INTERP)
   - data/network.json (국가·도시·언어·역할 통계만, 개인정보 없음) 을 읽어
     assets/data/countries-110m.json (world-atlas, d3-geo) 로 SVG 세계 지도를 그린다.
   - 핀은 국기만 표시한다. 호버·클릭 시 국가명·주요 도시·가능 언어를 보여 준다.
   - 국기 이미지는 assets/flags/{code}.svg (flagcdn SVG 를 직접 보관). 이모지 없음.
   - [data-network="filter"] (coordinators.html): 엑스포메이트 인력 게시판이 있는 국가(hasBoard)는
     누르면 인력 게시판(표)을 걸러 준다. LOCAL INTERP 전용 국가는 필터 없이 통역 매칭 안내를 보여 준다.
     window.ExpoMateCoordinators.setCountry(code) · 'expo:country-change' 이벤트와 연동.
   - [data-network="link"] (index.html): 게시판 국가는 누르면 coordinators.html?country=.. 로,
     LOCAL INTERP 전용 국가는 상세 안내와 localinterp.com 통역 매칭 문의로 연결한다.
   JS 가 없으면 빌드 시 만든 KPI·국기 카드가 그대로 보인다. */
(function () {
  "use strict";

  var DATA_URL = "data/network.json";
  var WORLD_URL = "assets/data/countries-110m.json";
  var ROSTER_PAGE = "coordinators.html";
  var ROSTER_ANCHOR = "#coord-filter";
  var LOCAL_URL = "https://localinterp.com/";
  var SVG_NS = "http://www.w3.org/2000/svg";

  function esc(value) {
    return String(value == null ? "" : value).replace(/[&<>"]/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch];
    });
  }

  function fetchJSON(url) {
    return fetch(url, { cache: "no-store" }).then(function (res) {
      if (!res.ok) throw new Error("HTTP " + res.status + " " + url);
      return res.json();
    });
  }

  function rosterHref(code) {
    return ROSTER_PAGE + "?country=" + encodeURIComponent(code) + ROSTER_ANCHOR;
  }

  function hasBoard(c) { return !!(c && c.hasBoard); }

  function hexToRgb(hex) {
    var h = hex.replace("#", "");
    return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
  }

  var FILL_LO = hexToRgb("#c9d9fb");
  var FILL_HI = hexToRgb("#1d4ed8");

  function fillFor(count, max) {
    var t = Math.pow(Math.max(0, count) / max, 0.55);
    t = Math.min(1, Math.max(0.0, t));
    var c = [0, 1, 2].map(function (i) {
      return Math.round(FILL_LO[i] + (FILL_HI[i] - FILL_LO[i]) * t);
    });
    return "rgb(" + c[0] + "," + c[1] + "," + c[2] + ")";
  }

  /* ---------- 지도 인스턴스 ---------- */
  function Network(root, net, topo) {
    this.root = root;
    this.net = net;
    this.topo = topo;
    this.mode = root.getAttribute("data-network") === "link" ? "link" : "filter";
    this.stage = root.querySelector("[data-wm-stage]");
    this.detail = root.querySelector("[data-wm-detail]");
    this.cards = Array.prototype.slice.call(root.querySelectorAll(".wm-card"));
    this.byCode = {};
    var self = this;
    net.countries.forEach(function (c) { self.byCode[c.code] = c; });
    this.max = net.countries.length ? net.countries[0].total : 1;

    this.selected = this.initialCode();
    this.pins = {};
    this.paths = {};
    this.bubbles = {};
    this.points = {};
    this.radii = {};
    this.width = 0;
    this.height = 0;
    this.narrow = false;
    this.tipEl = null;
    this.leaders = null;

    this.buildTip();
    this.renderMap();
    this.bindCards();
    this.bindGlobal();
    this.renderState();
  }

  Network.prototype.initialCode = function () {
    try {
      var code = new URLSearchParams(window.location.search).get("country");
      if (code && this.byCode[code]) return code;
    } catch (e) { /* ignore */ }
    return "";
  };

  Network.prototype.countryFor = function (code) { return this.byCode[code] || null; };

  Network.prototype.buildTip = function () {
    var tip = document.createElement("div");
    tip.className = "wm-tip";
    tip.setAttribute("role", "status");
    tip.setAttribute("aria-live", "polite");
    this.stage.appendChild(tip);
    this.tipEl = tip;
  };

  /* ---------- 지도 그리기 ---------- */
  Network.prototype.renderMap = function () {
    var stage = this.stage;
    var width = Math.max(280, Math.round(stage.clientWidth || 960));
    var narrow = width < 620;
    var height = narrow
      ? Math.round(Math.min(320, Math.max(230, width * 0.8)))
      : Math.round(Math.min(500, Math.max(300, width * 0.46)));

    this.width = width;
    this.height = height;
    this.narrow = narrow;
    this.points = {};
    this.radii = {};
    this.pins = {};
    this.paths = {};
    this.bubbles = {};

    // 이전 지도 제거 (핀·svg·안내선만. 툴팁은 유지)
    Array.prototype.slice.call(stage.querySelectorAll("svg.wm-svg, .wm-pin")).forEach(function (el) {
      el.parentNode.removeChild(el);
    });

    var feature = topojson.feature(this.topo, this.topo.objects.countries);
    var feats = feature.features.filter(function (f) { return String(f.id) !== "010"; }); // 남극 제외
    var fc = { type: "FeatureCollection", features: feats };
    var projection = d3.geoNaturalEarth1().fitExtent([[6, 6], [width - 6, height - 6]], fc);
    var path = d3.geoPath(projection);

    var svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("class", "wm-svg");
    svg.setAttribute("viewBox", "0 0 " + width + " " + height);
    svg.setAttribute("width", width);
    svg.setAttribute("height", height);
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "코디·통역 인력 보유 " + this.net.countryCount + "개국 세계 지도");

    var grat = document.createElementNS(SVG_NS, "path");
    grat.setAttribute("class", "wm-grat");
    var gratD = path(d3.geoGraticule10());
    if (gratD) grat.setAttribute("d", gratD);
    svg.appendChild(grat);

    var self = this;
    var isoToCode = {};
    this.net.countries.forEach(function (c) { isoToCode[String(c.iso)] = c.code; });

    // world-atlas 110m 에 없는 작은 나라(싱가포르 등)는 점으로 강조한다
    feats.forEach(function (f) {
      var p = document.createElementNS(SVG_NS, "path");
      var d = path(f);
      p.setAttribute("d", d || "");
      p.setAttribute("class", "wm-country");
      var code = isoToCode[String(f.id)];
      if (code) {
        var country = self.byCode[code];
        p.classList.add("is-data");
        p.setAttribute("data-country", code);
        p.style.fill = fillFor(country.total, self.max);
        if (!narrow) p.setAttribute("fill-opacity", ".92");
        p.addEventListener("mouseenter", function () { self.hover(code); });
        p.addEventListener("mouseleave", function () { self.unhover(); });
        p.addEventListener("click", function () { self.select(code); });
        self.paths[code] = p;
      }
      svg.appendChild(p);
    });

    // 거점(앵커) 좌표 + 원 + 국기 핀
    var rMin = narrow ? 3.2 : 4;
    var rMax = narrow ? 7.5 : 14;
    var pinLayer = [];
    this.net.countries.forEach(function (c) {
      var xy = projection(c.anchor);
      if (!xy) return;
      var r = rMin + rMax * Math.sqrt(c.total / self.max);
      self.points[c.code] = { x: xy[0], y: xy[1] };
      self.radii[c.code] = r;

      var circle = document.createElementNS(SVG_NS, "circle");
      circle.setAttribute("cx", xy[0]);
      circle.setAttribute("cy", xy[1]);
      circle.setAttribute("data-country", c.code);
      if (self.paths[c.code]) {
        circle.setAttribute("class", "wm-bubble");
        circle.setAttribute("r", r.toFixed(1));
      } else {
        // 지도 폴리곤이 없는 작은 국가: 국가 점으로 표시하고 누를 수 있게 한다
        var dotR = Math.max(r, narrow ? 4 : 5.5);
        circle.setAttribute("class", "wm-bubble is-point");
        circle.setAttribute("r", dotR.toFixed(1));
        circle.style.setProperty("--wm-c", fillFor(c.total, self.max));
        circle.addEventListener("mouseenter", function () { self.hover(c.code); });
        circle.addEventListener("mouseleave", function () { self.unhover(); });
        circle.addEventListener("click", function () { self.select(c.code); });
        self.radii[c.code] = dotR;
        self.paths[c.code] = circle;
      }
      svg.appendChild(circle);
      self.bubbles[c.code] = circle;

      var pin;
      var pinLink = self.mode === "link" && hasBoard(c);
      if (pinLink) {
        pin = document.createElement("a");
        pin.setAttribute("href", rosterHref(c.code));
      } else {
        pin = document.createElement("button");
        pin.type = "button";
      }
      pin.className = "wm-pin" + (narrow ? " is-narrow" : "") + (hasBoard(c) ? "" : " is-local");
      pin.setAttribute("data-country", c.code);
      pin.setAttribute("aria-label", c.name + " — 주요 도시 " + topCities(c, 2) + ", 가능 언어 " + c.languages.join(" · "));
      pin.innerHTML = '<img src="' + esc(c.flag) + '" alt="' + esc(c.name) + ' 국기" width="' + (narrow ? 20 : 24) + '" height="' + (narrow ? 14 : 16) + '">';
      pin.style.visibility = "hidden";
      pin.addEventListener("mouseenter", function () { self.hover(c.code); });
      pin.addEventListener("mouseleave", function () { self.unhover(); });
      pin.addEventListener("focus", function () { self.hover(c.code); });
      pin.addEventListener("blur", function () { self.unhover(); });
      if (!pinLink) {
        pin.addEventListener("click", function () { self.select(c.code); });
      }
      stage.appendChild(pin);
      self.pins[c.code] = pin;
      pinLayer.push(c.code);
    });

    var leaders = document.createElementNS(SVG_NS, "g");
    leaders.setAttribute("class", "wm-leaders");
    svg.appendChild(leaders);
    this.leaders = leaders;

    stage.insertBefore(svg, stage.firstChild);
    stage.classList.add("is-ready");

    this.layoutPins(pinLayer);
    this.renderState();
  };

  /* 핀 겹침 해소 + 안내선 */
  Network.prototype.layoutPins = function (order) {
    var self = this;
    var width = this.width;
    var height = this.height;
    var placed = [];
    var codes = order || Object.keys(this.pins);
    codes = codes.slice().sort(function (a, b) {
      return self.byCode[b].total - self.byCode[a].total;
    });

    while (this.leaders.firstChild) this.leaders.removeChild(this.leaders.firstChild);

    codes.forEach(function (code) {
      var pin = self.pins[code];
      var pt = self.points[code];
      var r = self.radii[code];
      if (!pin || !pt) return;
      pin.style.visibility = "hidden";
      var w = pin.offsetWidth;
      var h = pin.offsetHeight;
      if (!w || !h) { pin.style.visibility = "visible"; return; }

      var gap = self.narrow ? 4 : 5;
      var cands = self.candidateRects(pt.x, pt.y, r, w, h, gap);
      var picked = null;
      for (var i = 0; i < cands.length; i++) {
        var rc = cands[i];
        if (rc.left < 2 || rc.top < 2 || rc.left + w > width - 2 || rc.top + h > height - 2) continue;
        var hit = false;
        for (var j = 0; j < placed.length; j++) {
          var q = placed[j];
          if (!(rc.left + w + 4 <= q.left || rc.left >= q.left + q.w + 4 ||
                rc.top + h + 4 <= q.top || rc.top >= q.top + q.h + 4)) { hit = true; break; }
        }
        if (!hit) { picked = rc; break; }
      }
      if (!picked) picked = cands[cands.length - 1];
      // 화면 밖으로 완전히 나가지 않게 보정
      picked.left = Math.min(Math.max(picked.left, 2), Math.max(2, width - w - 2));
      picked.top = Math.min(Math.max(picked.top, 2), Math.max(2, height - h - 2));
      placed.push({ left: picked.left, top: picked.top, w: w, h: h });

      pin.style.left = Math.round(picked.left) + "px";
      pin.style.top = Math.round(picked.top) + "px";
      pin.style.visibility = "visible";
      pin.__cx = picked.left + w / 2;
      pin.__cy = picked.top + h / 2;

      // 원 가장자리 → 핀 중심 안내선
      var cx = pin.__cx, cy = pin.__cy;
      var dx = cx - pt.x, dy = cy - pt.y;
      var dist = Math.max(1, Math.sqrt(dx * dx + dy * dy));
      var x1 = pt.x + (dx / dist) * r;
      var y1 = pt.y + (dy / dist) * r;
      if (dist > r + 2) {
        var line = document.createElementNS(SVG_NS, "line");
        line.setAttribute("class", "wm-leader");
        line.setAttribute("x1", x1.toFixed(1));
        line.setAttribute("y1", y1.toFixed(1));
        line.setAttribute("x2", cx.toFixed(1));
        line.setAttribute("y2", cy.toFixed(1));
        self.leaders.appendChild(line);
      }
    });
  };

  Network.prototype.candidateRects = function (x, y, r, w, h, gap) {
    var out = [];
    out.push({ left: x - w / 2, top: y - r - gap - h });     // 위
    out.push({ left: x - w / 2, top: y + r + gap });         // 아래
    out.push({ left: x + r + gap, top: y - h / 2 });         // 오른쪽
    out.push({ left: x - r - gap - w, top: y - h / 2 });     // 왼쪽
    out.push({ left: x + r + gap, top: y - r - gap - h });   // 오른쪽 위
    out.push({ left: x - r - gap - w, top: y - r - gap - h });// 왼쪽 위
    out.push({ left: x + r + gap, top: y + r + gap });       // 오른쪽 아래
    out.push({ left: x - r - gap - w, top: y + r + gap });   // 왼쪽 아래
    for (var k = 1; k <= 3; k++) out.push({ left: x - w / 2, top: y - r - gap - h - k * (h + 5) }); // 위로 쌓기
    for (k = 1; k <= 2; k++) out.push({ left: x - w / 2, top: y + r + gap + k * (h + 5) });         // 아래로 쌓기
    // 국가가 늘어나 겹치면 바깥 원을 넓혀 가며 빈자리를 찾는다
    var steps = [1.2, 1.9, 2.7, 3.6, 4.6, 5.7, 7.0, 8.4];
    for (var s = 0; s < steps.length; s++) {
      var dy = (r + gap) + steps[s] * (h + gap);
      var dx = (r + gap) + steps[s] * (w + gap) * 0.9;
      for (var a = 0; a < 12; a++) {
        var ang = (Math.PI * 2 * a) / 12;
        out.push({ left: x + Math.cos(ang) * dx - w / 2, top: y + Math.sin(ang) * dy - h / 2 });
      }
    }
    return out;
  };

  /* ---------- 툴팁 ---------- */
  Network.prototype.hover = function (code) {
    var c = this.countryFor(code);
    if (!c) return;
    var self = this;
    Object.keys(this.pins).forEach(function (k) { self.pins[k].classList.toggle("is-hot", k === code); });
    Object.keys(this.paths).forEach(function (k) { self.paths[k].classList.toggle("is-hot", k === code); });
    var pt = this.points[code];
    if (!pt) return;
    var tip = this.tipEl;
    tip.innerHTML =
      '<div class="wm-tip-head"><img src="' + esc(c.flag) + '" alt=""><strong>' + esc(c.name) + "</strong>" +
      (hasBoard(c) ? "" : '<span class="wm-tip-tag">LOCAL INTERP</span>') + "</div>" +
      '<div class="wm-tip-row">주요 도시 <b>' + esc(topCities(c, 3)) + "</b></div>" +
      '<div class="wm-tip-row">가능 언어 <b>' + esc(c.languages.join(" · ")) + "</b></div>";
    tip.classList.add("is-on");
    var tw = tip.offsetWidth, th = tip.offsetHeight;
    var x = pt.x - tw / 2;
    var y = pt.y - this.radii[code] - th - 14;
    if (y < 6) y = pt.y + this.radii[code] + 14;
    x = Math.min(Math.max(6, x), Math.max(6, this.width - tw - 6));
    y = Math.min(Math.max(6, y), Math.max(6, this.height - th - 6));
    tip.style.left = Math.round(x) + "px";
    tip.style.top = Math.round(y) + "px";
  };

  Network.prototype.unhover = function () {
    var self = this;
    Object.keys(this.pins).forEach(function (k) { self.pins[k].classList.remove("is-hot"); });
    Object.keys(this.paths).forEach(function (k) { self.paths[k].classList.remove("is-hot"); });
    if (this.tipEl) this.tipEl.classList.remove("is-on");
  };

  function topCities(c, n) {
    var text = c.cities.slice(0, n).map(function (x) { return x.name; }).join(" · ");
    if (c.cities.length > n) text += " 외 " + (c.cities.length - n) + "곳";
    return text;
  }

  /* ---------- 선택 ---------- */
  Network.prototype.select = function (code) {
    if (!code) return;
    var c = this.countryFor(code);
    if (this.mode === "link" && hasBoard(c)) {
      window.location.href = rosterHref(code);
      return;
    }
    if (this.mode === "filter" && c && !hasBoard(c)) {
      // LOCAL INTERP 전용 국가는 엑스포메이트 인력 게시판에 사람이 없다. 이전 국가 필터를 풀고 안내만 보여 준다.
      var nextLocal = this.selected === code ? "" : code;
      if (nextLocal && window.ExpoMateCoordinators && window.ExpoMateCoordinators.setCountry) {
        window.ExpoMateCoordinators.setCountry("", { noevent: true });
      }
      this.applySelection(nextLocal);
      return;
    }
    var next = this.selected === code ? "" : code;
    this.applySelection(next);
    if (window.ExpoMateCoordinators && window.ExpoMateCoordinators.setCountry) {
      window.ExpoMateCoordinators.setCountry(next);
    }
  };

  Network.prototype.applySelection = function (code) {
    this.selected = code || "";
    this.renderState();
  };

  Network.prototype.renderState = function () {
    var self = this;
    var code = this.selected;
    Object.keys(this.pins).forEach(function (k) {
      var on = k === code;
      self.pins[k].classList.toggle("is-selected", on);
      if (self.mode !== "link") self.pins[k].setAttribute("aria-pressed", on ? "true" : "false");
    });
    Object.keys(this.paths).forEach(function (k) { self.paths[k].classList.toggle("is-selected", k === code); });
    Object.keys(this.bubbles).forEach(function (k) { self.bubbles[k].classList.toggle("is-selected", k === code); });
    this.cards.forEach(function (card) {
      var on = card.getAttribute("data-country") === code;
      card.classList.toggle("is-selected", on);
      if (self.mode !== "link") card.setAttribute("aria-pressed", on ? "true" : "false");
    });
    this.renderDetail(code);
  };

  Network.prototype.renderDetail = function (code) {
    if (!this.detail) return;
    var c = code ? this.countryFor(code) : null;
    var boardN = this.net.countries.filter(function (x) { return x.hasBoard; }).length;
    var localN = this.net.countries.length - boardN;
    if (!c) {
      var top = this.net.countries.slice(0, 3).map(function (x) { return x.name; }).join(" · ");
      var hint = this.mode === "link"
        ? "지도나 국가 카드를 누르면 국가별 거점 도시와 가능 언어를 보여 줍니다. 엑스포메이트 인력 게시판이 있는 " + boardN + "개국은 게시판으로, 나머지 " + localN + "개국은 LOCAL INTERP 통역 매칭으로 연결됩니다."
        : "지도나 국가 카드를 누르면 국가별 거점 도시와 가능 언어를 보여 줍니다. 엑스포메이트 인력 게시판이 있는 " + boardN + "개국은 아래 인력 게시판이 해당 국가로 걸러집니다.";
      this.detail.innerHTML =
        '<div class="wm-detail-main"><p class="wm-detail-hint">' + esc(hint) +
        "</p><div class=\"wm-detail-meta\"><span><b>가장 많은 국가</b> " + esc(top) + "</span></div></div>";
      return;
    }
    var cities = topCities(c, 4);
    var langs = c.languages.join(" · ");
    var actions;
    var note = "";
    if (hasBoard(c)) {
      if (this.mode === "link") {
        actions = '<a class="btn btn-primary btn-sm" href="' + rosterHref(c.code) + '">' + esc(c.name) + " 인력 게시판에서 보기 →</a>";
      } else {
        actions =
          '<button type="button" class="btn btn-primary btn-sm" data-wm-jump="' + esc(c.code) + '">' + esc(c.name) + " 인력 게시판에서 보기 →</button>" +
          '<button type="button" class="wm-detail-clear" data-wm-clear>선택 해제</button>';
      }
    } else {
      if (this.mode === "filter") {
        note = "<p class=\"wm-detail-note\">이 국가는 LOCAL INTERP 통역사 등록 국가입니다. 엑스포메이트 인력 게시판에는 이 국가 인력이 없어 아래 게시판 필터가 적용되지 않습니다. 통역 매칭은 LOCAL INTERP에서 문의해 주세요.</p>";
      }
      actions =
        '<a class="btn btn-primary btn-sm" href="' + LOCAL_URL + '" target="_blank" rel="noopener">통역 매칭 문의 → localinterp.com</a>' +
        (this.mode === "link" ? "" : '<button type="button" class="wm-detail-clear" data-wm-clear>선택 해제</button>');
    }
    this.detail.innerHTML =
      '<img class="wm-detail-flag" src="' + esc(c.flag) + '" alt="' + esc(c.name) + ' 국기" width="44" height="31">' +
      '<div class="wm-detail-main">' +
        '<div class="wm-detail-title"><strong>' + esc(c.name) + "</strong><span>" + esc(c.nameEn) + "</span>" +
          (hasBoard(c) ? '<em>인력 게시판</em>' : '<em class="is-local">LOCAL INTERP</em>') + "</div>" +
        '<div class="wm-detail-meta">' +
          "<span><b>주요 도시</b> " + esc(cities) + "</span>" +
          "<span><b>가능 언어</b> " + esc(langs) + "</span>" +
        "</div>" + note +
      "</div>" +
      '<div class="wm-detail-actions">' + actions + "</div>";

    var self = this;
    var jump = this.detail.querySelector("[data-wm-jump]");
    if (jump) {
      jump.addEventListener("click", function () {
        if (window.ExpoMateCoordinators && window.ExpoMateCoordinators.setCountry) {
          window.ExpoMateCoordinators.setCountry(c.code);
        }
        var target = document.getElementById("coord-filter");
        if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    }
    var clear = this.detail.querySelector("[data-wm-clear]");
    if (clear) {
      clear.addEventListener("click", function () {
        self.applySelection("");
        if (window.ExpoMateCoordinators && window.ExpoMateCoordinators.setCountry) {
          window.ExpoMateCoordinators.setCountry("");
        }
      });
    }
  };

  /* ---------- 카드 · 전역 이벤트 ---------- */
  Network.prototype.bindCards = function () {
    var self = this;
    this.cards.forEach(function (card) {
      var code = card.getAttribute("data-country");
      if (self.mode === "link") return; // <a href> 로 이동
      card.addEventListener("click", function () { self.select(code); });
      card.addEventListener("mouseenter", function () { self.hover(code); });
      card.addEventListener("mouseleave", function () { self.unhover(); });
    });
  };

  Network.prototype.bindGlobal = function () {
    var self = this;
    window.addEventListener("expo:country-change", function (ev) {
      var code = ev && ev.detail ? ev.detail.code || "" : "";
      if (self.mode === "filter") self.applySelection(code && self.byCode[code] ? code : "");
    });

    var timer = null;
    window.addEventListener("resize", function () {
      if (timer) clearTimeout(timer);
      timer = setTimeout(function () {
        var w = Math.round(self.stage.clientWidth || 0);
        if (!w || w === self.width) return;
        self.renderMap();
      }, 160);
    });

    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(function () {
        if (self.pins && Object.keys(self.pins).length) self.layoutPins(Object.keys(self.pins));
      });
    }
  };

  /* ---------- 시작 ---------- */
  function init() {
    var roots = Array.prototype.slice.call(document.querySelectorAll("[data-network]"));
    if (!roots.length) return;
    if (!window.d3 || !window.topojson) {
      roots.forEach(function (r) { r.classList.add("wm-unavailable"); });
      return;
    }
    Promise.all([fetchJSON(DATA_URL), fetchJSON(WORLD_URL)])
      .then(function (res) {
        var net = res[0], topo = res[1];
        roots.forEach(function (root) { new Network(root, net, topo); });
      })
      .catch(function (err) {
        if (window.console && console.warn) console.warn("network map:", err);
        roots.forEach(function (r) {
          var loading = r.querySelector(".wm-loading");
          if (loading) loading.textContent = "세계 지도를 불러오지 못했습니다. 아래 국가별 카드를 참고해 주세요.";
          var stage = r.querySelector("[data-wm-stage]");
          if (stage) stage.style.minHeight = "0";
        });
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
