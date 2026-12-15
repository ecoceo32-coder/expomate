#!/usr/bin/env python3
"""build_top10.py — 「2027 글로벌 10대 전시회」 섹션 생성기

data/global_top10_2027.json 을 읽어 두 페이지의 마커 사이를 다시 그린다.
  - exhibitions/index.html : ex-hero 아래 10대 전시회 섹션 (ex-card 스타일)
  - index.html             : #schedule 아래 10대 전시회 섹션 (홈 카드)

마커는 `<!-- GT10:START -->` 와 `<!-- GT10:END -->` 이며, 이 사이만 바뀐다.
원본 JSON 을 고친 뒤 `python3 _tools/build_top10.py` 를 실행하고,
`--check` 로 마커 밖이 그대로인지·이미 최신인지 확인한다.

규칙: 사이트 본문·제목에 이모지 금지, 전화번호 노출 금지(공식 홈페이지·신청 링크만).
"""

import argparse
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
SRC = os.path.join(ROOT, "data", "global_top10_2027.json")
PAGES = {
    "exhibitions": os.path.join(ROOT, "exhibitions", "index.html"),
    "home": os.path.join(ROOT, "index.html"),
}
START = "<!-- GT10:START -->"
END = "<!-- GT10:END -->"

KO_MONTH = None


def esc(s):
    return html.escape(str(s or ""), quote=True)


def d_iso(iso):
    y, m, d = iso.split("-")
    return f"{y}.{m}.{d}"


def d_short(iso):
    return iso[5:].replace("-", ".")


def period_short(start, end):
    if start == end:
        return d_iso(start)
    if start[:4] == end[:4]:
        return f"{d_iso(start)} – {d_short(end)}"
    return f"{d_iso(start)} – {d_iso(end)}"


def sessions_text(item):
    ss = item.get("sessions") or []
    if len(ss) < 2:
        return ""
    return " · ".join(f"{s['phase']} {d_short(s['start'])}–{d_short(s['end'])}" for s in ss)

def apply_href(item):
    name = item["name"]
    from urllib.parse import quote
    return f"/?expo={quote(name)}&type=overseas#apply"


def ex_card(item):
    """전시회 정보 페이지 카드 — 기존 .ex-card 구조를 그대로 쓴다."""
    tags = ['<span class="tag overseas">해외</span>']
    if item.get("field"):
        tags.append(f'<span class="tag blue">{esc(item["field"])}</span>')
    meta = []
    ss = item.get("sessions") or []
    if len(ss) >= 2:
        meta.append(
            f'<div><dt>전체</dt><dd class="ex-period">{esc(period_short(item["start"], item["end"]))}</dd></div>'
        )
        for s in ss:
            note = f' · {esc(s["note"])}' if s.get("note") else ""
            meta.append(
                f'<div><dt>{esc(s["phase"])}</dt><dd class="ex-period">{esc(period_short(s["start"], s["end"]))}{note}</dd></div>'
            )
    else:
        meta.append(
            f'<div><dt>기간</dt><dd class="ex-period">{esc(period_short(item["start"], item["end"]))}</dd></div>'
        )
    place = " · ".join(x for x in [item.get("country"), item.get("city")] if x)
    if place:
        meta.append(f'<div><dt>국가·도시</dt><dd>{esc(place)}</dd></div>')
    if item.get("field"):
        meta.append(f'<div><dt>분야</dt><dd>{esc(item["field"])}</dd></div>')
    if item.get("host"):
        meta.append(f'<div><dt>주최</dt><dd>{esc(item["host"])}</dd></div>')
    return (
        '<article class="ex-card gt10-card">'
        '<div class="ex-card-top">'
        f'<span class="gt10-rank" aria-label="순위 {item["rank"]}">{item["rank"]}</span>'
        f'<div class="ex-tags">{"".join(tags)}</div>'
        "</div>"
        f'<h3>{esc(item["name"])}</h3>'
        + (f'<p class="ex-name-en">{esc(item["name_en"])}</p>' if item.get("name_en") and item["name_en"] != item["name"] else "")
        + f'<dl class="ex-meta">{"".join(meta)}</dl>'
        + (f'<p class="ex-desc">{esc(item["desc"])}</p>' if item.get("desc") else "")
        + '<div class="ex-actions">'
        f'<a class="btn btn-primary btn-sm" href="{esc(apply_href(item))}">대리참관 신청</a>'
        + (
            f'<a class="ex-src" href="{esc(item["homepage"])}" target="_blank" rel="noopener">'
            f'공식 홈페이지 ({esc(item.get("homepage_label") or "")}) ↗</a>'
            if item.get("homepage")
            else ""
        )
        + "</div></article>"
    )


def home_card(item):
    tags = '<span class="tag overseas">해외</span>'
    if item.get("field"):
        tags += f'<span class="tag blue">{esc(item["field"])}</span>'
    place = " · ".join(x for x in [item.get("country"), item.get("city")] if x)
    stext = sessions_text(item)
    return (
        '<article class="gt10-home-card">'
        '<div class="gt10-home-top">'
        f'<span class="gt10-rank" aria-label="순위 {item["rank"]}">{item["rank"]}</span>'
        f'<div class="expo-tags">{tags}</div>'
        "</div>"
        f'<h3>{esc(item["name"])}</h3>'
        f'<p class="gt10-home-meta"><strong>{esc(period_short(item["start"], item["end"]))}</strong> · {esc(place)}</p>'
        + (f'<p class="gt10-home-session">{esc(stext)}</p>' if stext else "")
        + f'<p class="gt10-home-host">주최 {esc(item.get("host") or "")}</p>'
        + f'<button type="button" class="expo-cta" data-expo="{esc(item["name"])}">이 전시회 대리참관 신청 <span aria-hidden="true">→</span></button>'
        "</article>"
    )


def exhibitions_block(data):
    items = data["items"]
    cards = "\n        ".join(ex_card(it) for it in items)
    return f'''{START}
  <section class="ex-featured" id="top10" aria-labelledby="gt10-title">
    <div class="container">
      <div class="gt10-head">
        <div>
          <p class="eyebrow"><span class="dot"></span> 2027 글로벌 10대 전시회</p>
          <h2 id="gt10-title">내년에 꼭 봐야 할 세계 10대 전시회</h2>
          <p class="gt10-sub">주최 측 공식 홈페이지에서 2026년 12월 15일에 확인한 2027년 일정입니다. 규모·업종·지역이 서로 다른 열 곳을 골랐습니다. 카드에서 바로 대리참관을 신청하면 전시회명이 신청서에 그대로 들어갑니다.</p>
        </div>
        <div class="gt10-side">
          <p class="gt10-side-k">해외 대리참관</p>
          <p class="gt10-side-v">항공·숙박·입장료 실비를 더해 별도 견적</p>
          <p class="gt10-side-k">코디·현지 통역</p>
          <p class="gt10-side-v">전시회 일정에 맞춰 함께 배치</p>
        </div>
      </div>
      <div class="ex-grid gt10-grid">
        {cards}
      </div>
      <p class="gt10-note">일정과 장소는 주최 측 사정으로 바뀔 수 있습니다. 표시한 날짜는 공식 홈페이지 기준이며, 방문 전에 다시 확인해 주세요. 여기 없는 전시회도 신청서에 이름을 적어 주시면 검토합니다.</p>
    </div>
  </section>
  {END}'''


def home_block(data):
    items = data["items"]
    cards = "\n        ".join(home_card(it) for it in items)
    return f'''{START}
  <section class="section section-top10" id="top10">
    <div class="container">
      <div class="section-head">
        <p class="eyebrow">2027 글로벌 10대 전시회</p>
        <h2>내년에 꼭 봐야 할 세계 10대 전시회</h2>
        <p class="section-desc">주최 측 공식 홈페이지에서 확인한 2027년 일정입니다. 규모·업종·지역이 서로 다른 열 곳을 골랐습니다. 카드를 누르면 신청서에 전시회명이 들어가고, 해외 전시회는 항공·숙박·입장료 실비를 더해 별도 견적을 냅니다.</p>
      </div>
      <div class="gt10-home-grid">
        {cards}
      </div>
      <div class="gt10-home-foot">
        <a class="btn btn-outline" href="/exhibitions/#top10">10대 전시회 일정·공식 홈페이지 보기</a>
      </div>
    </div>
  </section>
  {END}'''


def replace_block(path, block):
    with open(path, encoding="utf-8") as f:
        src = f.read()
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not pattern.search(src):
        raise SystemExit(f"마커를 찾지 못했습니다: {path}")
    out = pattern.sub(lambda _m: block, src, count=1)
    changed = out != src
    if changed:
        with open(path, "w", encoding="utf-8") as f:
            f.write(out)
    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="이미 최신이면 0, 아니면 1로 끝난다")
    args = ap.parse_args()

    with open(SRC, encoding="utf-8") as f:
        data = json.load(f)
    items = data.get("items") or []
    if len(items) != 10:
        raise SystemExit(f"10대 전시회 항목이 10건이 아닙니다: {len(items)}")

    blocks = {"exhibitions": exhibitions_block(data), "home": home_block(data)}
    stale = []
    for key, path in PAGES.items():
        changed = replace_block(path, blocks[key])
        print(("updated " if changed else "same    ") + path)
        if changed:
            stale.append(key)
    if args.check and stale:
        sys.exit(1)


if __name__ == "__main__":
    main()
