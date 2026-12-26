#!/usr/bin/env python3
"""data/coordinators.json → data/network.json (GLOBAL CNS 통합 글로벌 네트워크 집계).

글로벌씨엔스가 운영하는 엑스포메이트와 LOCAL INTERP 두 등록 자료를 합쳐
국가·도시·언어 통계만 공개용으로 집계한다.
개인정보(이름·연락처·이메일·생년월일·성별)는 담지 않는다.

- 엑스포메이트: data/coordinators.json (인력 게시판 공개 154명)
- LOCAL INTERP: downloads/LOCAL_INTERP_통역사_DB.csv (등록 262명, 제외 1명 빼고)
  작업 공간에 CSV 가 없으면 미리 만들어 둔 data/localinterp_aggregate.json 스냅숏을 읽는다.
- 인력 중복 제거: downloads/엑스포메이트_코디_지원자_DB.csv(아래 등록 자료)와
  LOCAL INTERP CSV 의 이메일이 같은 사람을 한 번만 센다.

사용:
    python3 _tools/build_network.py
"""
import csv
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "coordinators.json"
OUT = ROOT / "data" / "network.json"
LOCAL_SNAPSHOT = ROOT / "data" / "localinterp_aggregate.json"

LOCAL_CSV = Path("/workspace/downloads/LOCAL_INTERP_통역사_DB.csv")
EXPO_CSV = Path("/workspace/downloads/엑스포메이트_코디_지원자_DB.csv")

# ISO 3166-1 alpha-2 (국기 파일 이름 assets/flags/{code}.svg 와 같다)
# anchor = 지도 핀을 다는 위경도([경도, 위도])
COUNTRIES = {
    "kr": {"name": "대한민국", "nameEn": "South Korea", "id": "410", "anchor": [127.8, 36.4], "native": "한국어"},
    "us": {"name": "미국", "nameEn": "United States", "id": "840", "anchor": [-98.5, 39.5], "native": "영어"},
    "jp": {"name": "일본", "nameEn": "Japan", "id": "392", "anchor": [138.0, 36.2], "native": "일본어"},
    "sg": {"name": "싱가포르", "nameEn": "Singapore", "id": "702", "anchor": [103.82, 1.35], "native": "영어"},
    "ae": {"name": "아랍에미리트", "nameEn": "United Arab Emirates", "id": "784", "anchor": [54.2, 23.9], "native": "아랍어"},
    "es": {"name": "스페인", "nameEn": "Spain", "id": "724", "anchor": [-3.6, 40.2], "native": "스페인어"},
    "de": {"name": "독일", "nameEn": "Germany", "id": "276", "anchor": [10.4, 51.2], "native": "독일어"},
    "vn": {"name": "베트남", "nameEn": "Vietnam", "id": "704", "anchor": [106.6, 16.5], "native": "베트남어"},
    "tw": {"name": "대만", "nameEn": "Taiwan", "id": "158", "anchor": [121.0, 23.8], "native": "중국어"},
    "th": {"name": "태국", "nameEn": "Thailand", "id": "764", "anchor": [101.0, 15.2], "native": "태국어"},
    "cn": {"name": "중국", "nameEn": "China", "id": "156", "anchor": [104.5, 35.5], "native": "중국어"},
    "ca": {"name": "캐나다", "nameEn": "Canada", "id": "124", "anchor": [-106.0, 56.5], "native": "영어"},
    "jo": {"name": "요르단", "nameEn": "Jordan", "id": "400", "anchor": [36.5, 31.3], "native": "아랍어"},
    "ar": {"name": "아르헨티나", "nameEn": "Argentina", "id": "032", "anchor": [-64.5, -35.0], "native": "스페인어"},
    "ru": {"name": "러시아", "nameEn": "Russia", "id": "643", "anchor": [37.62, 55.76], "native": "러시아어"},
    "id": {"name": "인도네시아", "nameEn": "Indonesia", "id": "360", "anchor": [106.85, -6.2], "native": "인도네시아어"},
    "ph": {"name": "필리핀", "nameEn": "Philippines", "id": "608", "anchor": [121.0, 14.6], "native": "필리핀어"},
    "at": {"name": "오스트리아", "nameEn": "Austria", "id": "040", "anchor": [16.37, 48.21], "native": "독일어"},
    "eg": {"name": "이집트", "nameEn": "Egypt", "id": "818", "anchor": [31.24, 30.04], "native": "아랍어"},
    "hu": {"name": "헝가리", "nameEn": "Hungary", "id": "348", "anchor": [19.04, 47.5], "native": "헝가리어"},
    "se": {"name": "스웨덴", "nameEn": "Sweden", "id": "752", "anchor": [13.0, 55.6], "native": "스웨덴어"},
    "hk": {"name": "홍콩", "nameEn": "Hong Kong", "id": "344", "anchor": [114.17, 22.32], "native": "중국어"},
    "pg": {"name": "파푸아뉴기니", "nameEn": "Papua New Guinea", "id": "598", "anchor": [147.18, -9.44], "native": "영어"},
    "bd": {"name": "방글라데시", "nameEn": "Bangladesh", "id": "050", "anchor": [90.41, 23.81], "native": "벵골어"},
    "bw": {"name": "보츠와나", "nameEn": "Botswana", "id": "072", "anchor": [25.91, -24.65], "native": "영어"},
    "ug": {"name": "우간다", "nameEn": "Uganda", "id": "800", "anchor": [32.58, 0.35], "native": "영어"},
    "rs": {"name": "세르비아", "nameEn": "Serbia", "id": "688", "anchor": [20.46, 44.82], "native": "세르비아어"},
    "cz": {"name": "체코", "nameEn": "Czechia", "id": "203", "anchor": [15.4, 49.8], "native": "체코어"},
}

# LOCAL INTERP 통역사 등록 자료의 '국가' 표기 → ISO 코드
LOCAL_COUNTRY = {
    "한국": "kr", "미국": "us", "일본": "jp", "싱가포르": "sg", "아랍에미리트": "ae",
    "스페인": "es", "독일": "de", "베트남": "vn", "대만": "tw", "태국": "th",
    "중국": "cn", "캐나다": "ca", "요르단": "jo", "아르헨티나": "ar", "러시아": "ru",
    "인도네시아": "id", "필리핀": "ph", "오스트리아": "at", "이집트": "eg", "헝가리": "hu",
    "스웨덴": "se", "홍콩": "hk", "파푸아뉴기니": "pg", "방글라데시": "bd", "보츠와나": "bw",
    "우간다": "ug", "세르비아": "rs", "체코": "cz",
}

KR_PREFIXES = ("서울", "경기", "인천", "부산", "대구", "대전", "광주", "울산", "세종",
               "강원", "충북", "충남", "전북", "전남", "경북", "경남", "제주", "한국")

PREFIX_COUNTRY = [
    ("미국", "us"), ("싱가포르", "sg"), ("독일", "de"), ("태국", "th"), ("중국", "cn"),
    ("아랍에미리트", "ae"), ("베트남", "vn"), ("스페인", "es"), ("대만", "tw"),
    ("체코", "cz"), ("아르헨티나", "ar"), ("일본", "jp"),
]

# 한국 거주 도시 → 시·도 (거점 도시는 시·도 단위로 묶는다)
KR_CITY2PROV = {
    "수원": "경기", "용인": "경기", "고양": "경기", "성남": "경기", "평택": "경기",
    "안양": "경기", "김포": "경기", "남양주": "경기", "양주": "경기", "부천": "경기",
    "안산": "경기", "군포": "경기", "이천": "경기", "파주": "경기", "화성": "경기",
    "창원": "경남", "창녕": "경남", "거제": "경남", "김해": "경남",
    "구미": "경북", "포항": "경북", "경주": "경북",
    "충주": "충북", "청주": "충북", "천안": "충남", "아산": "충남",
    "전주": "전북", "익산": "전북", "여수": "전남", "순천": "전남",
    "춘천": "강원", "원주": "강원", "강릉": "강원",
}
KR_PROVINCES = ("서울", "경기", "인천", "부산", "대구", "대전", "광주", "울산", "세종",
                "강원", "충북", "충남", "전북", "전남", "경북", "경남", "제주")

# 미국 도시 분류 (위에서부터 먼저 맞는 것, 문자열 포함 여부)
US_CITIES = [
    (("라스베이거스", "헨더슨"), "라스베이거스"),
    (("솔트레이크시티", "유타"), "솔트레이크시티"),
    (("뉴욕",), "뉴욕"),
    (("뉴저지",), "뉴저지"),
    (("로스앤젤레스",), "로스앤젤레스"),
    (("오렌지카운티", "어바인"), "오렌지카운티"),
    (("롱비치",), "롱비치"),
    (("샌디에이고",), "샌디에이고"),
    (("샌프란시스코",), "샌프란시스코"),
    (("시카고",), "시카고"),
    (("로렌스빌", "애틀랜타"), "애틀랜타"),
    (("달라스", "댈러스", "텍사스", "DFW"), "댈러스"),
    (("비버턴", "포틀랜드"), "포틀랜드"),
    (("미시간",), "미시간"),
    (("캘리포니아",), "캘리포니아"),
    (("필라델피아",), "필라델피아"),
]

# 경력 문구에서 읽는 언어 (대표 표현만)
LANG_PATTERNS = [
    ("영어", re.compile(r"영어|TOEIC|TOEFL|OPIC|OPIc|IELTS|토익|토플|오픽")),
    ("일본어", re.compile(r"일본어|JLPT|JPT")),
    ("중국어", re.compile(r"중국어|HSK|한어|광둥어")),
    ("스페인어", re.compile(r"스페인어|DELE")),
    ("독일어", re.compile(r"독일어|Goethe|DSH")),
    ("태국어", re.compile(r"태국어")),
    ("베트남어", re.compile(r"베트남어")),
    ("프랑스어", re.compile(r"프랑스어|DELF")),
    ("아랍어", re.compile(r"아랍어")),
    ("러시아어", re.compile(r"러시아어")),
]

# LOCAL INTERP '가능 언어' 표기에서 찾는 표준 언어 이름
LOCAL_LANG_TOKENS = [
    "한국어", "영어", "중국어", "일본어", "스페인어", "베트남어", "태국어", "독일어",
    "러시아어", "프랑스어", "인도네시아어", "아랍어", "힌디어", "이탈리아어", "미얀마어",
    "포르투갈어", "필리핀어", "헝가리어", "대만어", "벵골어", "말레이시아어", "광동어",
    "세르비아어", "우르두어", "체코어", "스웨덴어",
]

UNKNOWN_CITY = "지역 미기재"
LOCAL_URL = "https://localinterp.com/"
BOARD_HREF = "coordinators.html?country=%s#coord-filter"


# ---------------------------------------------------------------------------
# 국가·도시 문자열 정리
# ---------------------------------------------------------------------------
def country_code(region: str):
    r = (region or "").strip()
    for p in KR_PREFIXES:
        if r.startswith(p):
            return "kr"
    for p, code in PREFIX_COUNTRY:
        if r.startswith(p):
            return code
    # 알 수 없는 지역은 대한민국으로 단정하지 않고 None
    return None


def _clean_city(raw: str) -> str:
    s = (raw or "").strip()
    s = re.sub(r"\s*\(.*$", "", s)
    s = s.replace("–", "·").strip()
    return s


def city_name(code: str, region: str) -> str:
    """엑스포메이트 거주 지역 문자열(region) → 거점 도시 이름."""
    r = (region or "").strip()
    if code == "kr":
        for prov in KR_PROVINCES:
            if r.startswith(prov):
                return prov
        first = re.split(r"[\s·]", _clean_city(r))[0]
        return KR_CITY2PROV.get(first, UNKNOWN_CITY)
    if code == "us":
        for keys, city in US_CITIES:
            if any(k in r for k in keys):
                return city
        return UNKNOWN_CITY
    if code == "sg":
        return "싱가포르"
    if code == "de":
        for city in ("함부르크", "뮌헨", "슈투트가르트", "쾰른"):
            if city in r:
                return city
        return UNKNOWN_CITY
    if code == "th":
        for city in ("방콕", "치앙마이", "코사무이"):
            if city in r:
                return city
        return UNKNOWN_CITY
    if code == "cn":
        for city in ("광저우", "선전", "칭다오"):
            if city in r:
                return city
        if "전역" in r:
            return "중국 전역"
        return UNKNOWN_CITY
    if code == "ae":
        for city in ("두바이", "아부다비", "샤르자"):
            if city in r:
                return city
        return UNKNOWN_CITY
    if code == "vn":
        if "호치민" in r or "호찌민" in r:
            return "호치민"
        if "하노이" in r:
            return "하노이"
        return "베트남"
    if code == "es":
        if "바르셀로나" in r:
            return "바르셀로나"
        if "마드리드" in r:
            return "마드리드"
        return UNKNOWN_CITY
    if code == "tw":
        for city in ("타이베이", "타이중", "가오슝", "타오위안"):
            if city in r:
                return city
        if "전역" in r or "전 지역" in r:
            return "대만 전역"
        return UNKNOWN_CITY
    if code == "cz":
        return "체코"
    if code == "ar":
        return "부에노스아이레스"
    if code == "jp":
        if "교토" in r or "오사카" in r or "고베" in r:
            return "교토·오사카·고베"
        if "도쿄" in r:
            return "도쿄"
        return UNKNOWN_CITY
    return UNKNOWN_CITY


def local_city(code: str, raw: str) -> str:
    """LOCAL INTERP '도시' 문자열 → 거점 도시 이름 (city_name 과 같은 표기로 맞춘다)."""
    r = (raw or "").strip()
    if not r:
        return ""
    if code == "kr":
        for prov in KR_PROVINCES:
            if r.startswith(prov):
                return prov
        first = re.split(r"[\s·]", _clean_city(r))[0]
        return KR_CITY2PROV.get(first, UNKNOWN_CITY)
    if code == "us":
        c0 = _clean_city(r)
        for keys, city in US_CITIES:
            if any(k in c0 for k in keys):
                return city
        return UNKNOWN_CITY
    c = _clean_city(r)
    if code == "jp":
        if "교토" in r or "오사카" in r or "고베" in r:
            return "교토·오사카·고베"
        if "도쿄" in r:
            return "도쿄"
        return c
    if code == "th":
        if "방콕" in c:
            return "방콕"
        if "치앙마이" in c:
            return "치앙마이"
        if "코사무이" in c:
            return "코사무이"
        return c
    if code == "tw":
        if "전 지역" in r or "전역" in r:
            return "대만 전역"
        for city in ("타이베이", "타이중", "가오슝", "타오위안"):
            if city in c:
                return city
        return c
    if code == "cn":
        if "전역" in c or "전 지역" in c:
            return "중국 전역"
        for city in ("광저우", "선전", "칭다오"):
            if city in c:
                return city
        return c
    if code == "vn":
        if "호치민" in c or "호찌민" in c:
            return "호치민"
        if "하노이" in c:
            return "하노이"
        return "베트남"
    if code == "ae":
        for city in ("두바이", "아부다비", "샤르자"):
            if city in c:
                return city
        return c
    if code == "de":
        for city in ("함부르크", "뮌헨", "슈투트가르트", "쾰른"):
            if city in c:
                return city
        return c
    if code == "es":
        if "바르셀로나" in c:
            return "바르셀로나"
        if "마드리드" in c:
            return "마드리드"
        return c
    if code == "ca":
        for city in ("밴쿠버", "몬트리올", "사스카툰", "오타와", "토론토"):
            if city in c:
                return "토론토" if city == "토론토" else city
        return c
    if code == "sg":
        return "싱가포르"
    if code in ("jo", "ru", "ph", "at", "eg", "hu", "se", "hk", "pg", "bd", "bw", "ug", "rs", "ar"):
        return c
    return c or UNKNOWN_CITY


def local_languages(raw: str):
    """LOCAL INTERP '가능 언어' 문자열에서 표준 언어 이름을 뽑는다."""
    s = raw or ""
    out = []
    for token in LOCAL_LANG_TOKENS:
        if token in s:
            out.append(token)
    return out


# ---------------------------------------------------------------------------
# LOCAL INTERP 집계 (CSV → 국가·도시·언어 통계만)
# ---------------------------------------------------------------------------
def _valid_local_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    return [r for r in rows if (r.get("상태") or "").strip() != "제외"]


def aggregate_local_from_csv(path):
    rows = _valid_local_rows(path)
    per = {}
    for r in rows:
        code = LOCAL_COUNTRY.get((r.get("국가") or "").strip())
        if not code:
            continue
        b = per.setdefault(code, {"total": 0, "cities": {}, "languages": {}})
        b["total"] += 1
        city = local_city(code, r.get("도시") or "")
        if city and city != UNKNOWN_CITY:
            b["cities"][city] = b["cities"].get(city, 0) + 1
        for lang in local_languages(r.get("가능 언어") or ""):
            b["languages"][lang] = b["languages"].get(lang, 0) + 1
    return {
        "source": "LOCAL INTERP 통역사 등록 자료",
        "updated": "",
        "total": len(rows),
        "countries": per,
    }


def load_local_aggregate():
    """작업 공간의 LOCAL INTERP CSV 가 있으면 지금 다시 집계하고, 없으면 스냅숏을 읽는다."""
    if LOCAL_CSV.exists():
        agg = aggregate_local_from_csv(LOCAL_CSV)
        snap = {}
        if LOCAL_SNAPSHOT.exists():
            try:
                snap = json.loads(LOCAL_SNAPSHOT.read_text(encoding="utf-8"))
            except Exception:
                snap = {}
        agg["updated"] = snap.get("updated") or "2026-12-26"
        agg["dedupe"] = compute_dedupe(agg)
        return agg
    if LOCAL_SNAPSHOT.exists():
        return json.loads(LOCAL_SNAPSHOT.read_text(encoding="utf-8"))
    return None


def _email(value):
    return (value or "").strip().lower()


def compute_dedupe(local_agg):
    """엑스포메이트 등록 자료와 LOCAL INTERP 등록 자료의 이메일 일치로 중복을 뺀다."""
    if not EXPO_CSV.exists():
        return None
    with open(EXPO_CSV, newline="", encoding="utf-8-sig") as f:
        expo_rows = [r for r in csv.DictReader(f) if (r.get("상태") or "").strip() != "제외"]
    expo_emails = {_email(r.get("이메일")) for r in expo_rows if _email(r.get("이메일"))}
    local_rows = _valid_local_rows(LOCAL_CSV) if LOCAL_CSV.exists() else []
    local_emails = {_email(r.get("이메일")) for r in local_rows if _email(r.get("이메일"))}
    if not local_emails:
        return None
    shared = len(expo_emails & local_emails)
    return {
        "expomateRegistered": len(expo_emails),
        "localinterpRegistered": len(local_emails),
        "shared": shared,
        "unique": len(expo_emails | local_emails),
    }


# ---------------------------------------------------------------------------
# 엑스포메이트 인력 게시판 집계 (data/coordinators.json)
# ---------------------------------------------------------------------------
def languages_of(people):
    """국가별 가능 언어 — 국민 언어 + 경력·지역 문구에서 확인된 언어 (많이 나온 순)."""
    counts = {}
    native = people[0]["_native"]
    for p in people:
        blob = (p.get("career", "") + " " + p.get("region", ""))
        for lang, rx in LANG_PATTERNS:
            if rx.search(blob):
                counts[lang] = counts.get(lang, 0) + 1
    rest = [l for l, _ in sorted(counts.items(), key=lambda x: (-x[1], x[0])) if l not in ("한국어", native)]
    ordered = ["한국어"]
    if native != "한국어":
        ordered.append(native)
    ordered += rest
    return ordered


def aggregate(people):
    """엑스포메이트 인력 게시판 154명 → 국가별 통계."""
    buckets = {}
    for p in people:
        code = country_code(p.get("region", ""))
        if not code:
            continue
        b = buckets.setdefault(code, {"total": 0, "cities": {}, "roles": {}, "people": []})
        b["total"] += 1
        b["people"].append(p)
        city = city_name(code, p.get("region", ""))
        if city and city != UNKNOWN_CITY:
            b["cities"][city] = b["cities"].get(city, 0) + 1
        role = p.get("role") or ""
        role = role if role in ("코디", "통역", "코디·통역") else "미구분"
        b["roles"][role] = b["roles"].get(role, 0) + 1

    rows = {}
    for code, b in buckets.items():
        meta = COUNTRIES[code]
        for p in b["people"]:
            p["_native"] = meta["native"]
        langs = languages_of(b["people"])
        for p in b["people"]:
            p.pop("_native", None)
        rows[code] = {
            "total": b["total"],
            "cities": b["cities"],
            "languages": langs,
            "roles": {k: b["roles"].get(k, 0) for k in ("코디", "통역", "코디·통역", "미구분")},
        }
    return rows


# ---------------------------------------------------------------------------
# 통합 (엑스포메이트 + LOCAL INTERP)
# ---------------------------------------------------------------------------
def build(data, local=None):
    people = data.get("people", [])
    board = aggregate(people)
    if local is None:
        local = load_local_aggregate()
    local_countries = (local or {}).get("countries", {})

    codes = set(board) | set(local_countries)
    rows = []
    for code in codes:
        meta = COUNTRIES[code]
        b = board.get(code, {"total": 0, "cities": {}, "languages": [], "roles": {}})
        l = local_countries.get(code, {"total": 0, "cities": {}, "languages": {}})
        cities = {}
        for name, n in b["cities"].items():
            cities[name] = cities.get(name, 0) + n
        for name, n in l["cities"].items():
            cities[name] = cities.get(name, 0) + n
        city_list = [
            {"name": n, "count": c} for n, c in sorted(cities.items(), key=lambda x: (-x[1], x[0]))
        ]
        # 가능 언어: 한국어 → 그 나라 언어 → 나머지 (LOCAL 집계 + 게시판 언어 목록)
        primary = ["한국어"]
        if meta["native"] != "한국어":
            primary.append(meta["native"])
        rest_pool = set(l.get("languages", {})) | set(b.get("languages", []))
        rest = sorted(
            [x for x in rest_pool if x not in primary],
            key=lambda x: (-(l.get("languages", {}).get(x, 0) + (1 if x in b.get("languages", []) else 0)), x),
        )
        langs = (primary + rest)[:5]
        rows.append({
            "code": code,
            "name": meta["name"],
            "nameEn": meta["nameEn"],
            "iso": meta["id"],
            "anchor": meta["anchor"],
            "flag": "assets/flags/%s.svg" % code,
            "total": b["total"] + l["total"],
            "boardTotal": b["total"],
            "localCount": l["total"],
            "hasBoard": b["total"] > 0,
            "cities": city_list,
            "languages": langs,
            "roles": b["roles"],
        })

    rows.sort(key=lambda r: (-r["total"], r["name"]))
    total_people = sum(r["total"] for r in rows)
    all_cities = set()
    for r in rows:
        for c in r["cities"]:
            if c["name"] != UNKNOWN_CITY:
                all_cities.add((r["code"], c["name"]))
    all_langs = set()
    for code, l in local_countries.items():
        all_langs.update(l.get("languages", {}).keys())
    for code, b in board.items():
        all_langs.update(b.get("languages", []))
    for code in codes:
        all_langs.add(COUNTRIES[code]["native"])
    all_langs.discard("언어 확인 중")

    dedupe = (local or {}).get("dedupe") or {}
    roles = {"코디": 0, "통역": 0, "코디·통역": 0, "미구분": 0}
    for r in board.values():
        for k, v in r["roles"].items():
            roles[k] += v

    unique_people = dedupe.get("unique") or total_people
    out = {
        "updated": data.get("updated", ""),
        "source": "글로벌씨엔스 — 엑스포메이트 인력 게시판(data/coordinators.json) + LOCAL INTERP 통역사 등록 자료",
        "basis": "거주 지역 기준 · 개인정보 미포함(국가·도시·인원·언어·역할 통계만)",
        "total": unique_people,
        "registeredTotal": total_people,
        "countryCount": len(rows),
        "cityCount": len(all_cities),
        "languageCount": len(all_langs),
        "boardTotal": sum(r["boardTotal"] for r in rows),
        "localTotal": (local or {}).get("total", sum(r["localCount"] for r in rows)),
        "dedupe": dedupe,
        "groups": {
            "domestic": sum(1 for p in people if p.get("group") == "domestic"),
            "us": sum(1 for p in people if p.get("group") == "us"),
        },
        "roles": roles,
        "roleKnown": roles["코디"] + roles["통역"] + roles["코디·통역"],
        "countries": rows,
    }
    return out


# ---------------------------------------------------------------------------
# HTML 섹션 (index.html · coordinators.html 공용)
# ---------------------------------------------------------------------------
SECTION_START = "<!-- NETWORK:START -->"
SECTION_END = "<!-- NETWORK:END -->"


def esc(value):
    return html.escape(str(value if value is not None else ""), quote=True)


def cities_short(country, n=3):
    names = [c["name"] for c in country["cities"][:n]]
    rest = len(country["cities"]) - n
    text = " · ".join(names)
    if rest > 0:
        text += " 외 %d곳" % rest
    return text


def _kpi(label, value, unit, sub):
    return (
        '        <li class="wm-kpi">\n'
        f'          <span class="wm-kpi-label">{esc(label)}</span>\n'
        f'          <strong class="wm-kpi-value">{esc(value)}<small>{esc(unit)}</small></strong>\n'
        f'          <span class="wm-kpi-sub">{esc(sub)}</span>\n'
        '        </li>\n'
    )


def _card(country, action):
    langs = " · ".join(country["languages"][:4])
    cities = cities_short(country, 3)
    tag = "인력 게시판" if country["hasBoard"] else "LOCAL INTERP"
    tag_cls = "wm-card-tag" if country["hasBoard"] else "wm-card-tag is-local"
    inner = (
        '          <span class="wm-card-head">\n'
        f'            <img class="wm-flag" src="{esc(country["flag"])}" alt="{esc(country["name"])} 국기" width="38" height="27" loading="lazy">\n'
        '            <span class="wm-card-title">'
        f'<span class="wm-card-name">{esc(country["name"])}</span>'
        f'<span class="wm-card-en">{esc(country["nameEn"])}</span></span>\n'
        f'            <span class="{tag_cls}">{esc(tag)}</span>\n'
        '          </span>\n'
        f'          <span class="wm-card-meta">{esc(cities)}</span>\n'
        f'          <span class="wm-card-langs">{esc(langs)}</span>\n'
    )
    aria = '%s — 주요 도시 %s, 가능 언어 %s' % (country["name"], cities, langs)
    if country["hasBoard"]:
        if action == "link":
            return (
                f'        <a class="wm-card" href="{esc(BOARD_HREF % country["code"])}" data-country="{esc(country["code"])}" '
                f'aria-label="{esc(aria)} — 인력 게시판에서 보기">\n'
                f"{inner}"
                "        </a>\n"
            )
        return (
            f'        <button type="button" class="wm-card" data-country="{esc(country["code"])}" data-board="1" aria-pressed="false" '
            f'aria-label="{esc(aria)} — 인력 게시판에서 보기">\n'
            f"{inner}"
            "        </button>\n"
        )
    # LOCAL INTERP 전용 국가
    if action == "link":
        return (
            f'        <a class="wm-card is-local" href="{esc(LOCAL_URL)}" target="_blank" rel="noopener" '
            f'data-country="{esc(country["code"])}" data-board="0" aria-label="{esc(aria)} — LOCAL INTERP에서 통역 매칭 문의">\n'
            f"{inner}"
            "        </a>\n"
        )
    return (
        f'        <button type="button" class="wm-card is-local" data-country="{esc(country["code"])}" data-board="0" aria-pressed="false" '
        f'aria-label="{esc(aria)} — LOCAL INTERP에서 통역 매칭 문의">\n'
        f"{inner}"
        "        </button>\n"
    )


def section_html(net, action="filter"):
    countries = net["countries"]
    roles = net["roles"]
    updated = net.get("updated", "")
    dd = net.get("dedupe") or {}
    board_countries = sum(1 for c in countries if c["hasBoard"])
    local_countries = net["countryCount"] - board_countries

    base = "글로벌씨엔스가 운영하는 엑스포메이트 · LOCAL INTERP 통합 글로벌 네트워크 기준입니다."
    if action == "link":
        lead = (base + " 전시 코디, 비즈니스 통역, 현지 조사까지 전시 현장에서 필요한 인력을 "
                "%d개국에서 만날 수 있습니다. 지도나 국가 카드를 누르면 국가별 거점 도시와 가능 언어를 볼 수 있고, "
                "엑스포메이트 인력 게시판이 있는 %d개국은 게시판으로, 나머지 %d개국은 LOCAL INTERP 통역 매칭으로 연결됩니다."
                % (net["countryCount"], board_countries, local_countries))
        hint = "국가를 누르면 거점 도시와 가능 언어를 보여 줍니다"
        detail_hint = ("지도나 국가 카드를 누르면 국가별 거점 도시와 가능 언어를 보여 줍니다. "
                       "엑스포메이트 인력 게시판이 있는 %d개국은 게시판으로, 나머지 %d개국은 LOCAL INTERP 통역 매칭으로 연결됩니다."
                       % (board_countries, local_countries))
    else:
        lead = (base + " 전시 코디, 비즈니스 통역, 현지 조사까지 전시 현장에서 필요한 인력을 "
                "%d개국에서 만날 수 있습니다. 지도나 국가 카드를 누르면 국가별 거점 도시와 가능 언어를 볼 수 있고, "
                "엑스포메이트 인력 게시판이 있는 %d개국은 아래 게시판이 해당 국가로 걸러집니다."
                % (net["countryCount"], board_countries))
        hint = "국가를 누르면 거점 도시·가능 언어를 보여 주고, 게시판 국가는 아래 인력만 걸러 줍니다"
        detail_hint = ("지도나 국가 카드를 누르면 국가별 거점 도시와 가능 언어를 보여 줍니다. "
                       "엑스포메이트 인력 게시판이 있는 %d개국은 아래 인력 게시판이 해당 국가로 걸러집니다. "
                       "LOCAL INTERP 등록 국가는 통역 매칭 문의로 안내합니다." % board_countries)

    top3 = " · ".join(c["name"] for c in countries[:3])
    foot = ""
    if action == "link":
        foot = ('        <div class="wm-foot">\n'
                '          <a class="btn btn-outline" href="coordinators.html#network">코디·통역 인력 게시판 전체 보기</a>\n'
                f'          <a class="btn btn-outline" href="{esc(LOCAL_URL)}" target="_blank" rel="noopener">LOCAL INTERP 통역 매칭 문의</a>\n'
                '        </div>\n')

    lang_sub = " · ".join([l for l in ("한국어", "영어", "중국어", "일본어")]) + " 외"
    kpis = (
        _kpi("커버 국가", net["countryCount"], "개국", "글로벌씨엔스 통합 네트워크")
        + _kpi("활동 도시·지역", net["cityCount"], "곳", "주요 거점 도시·지역")
        + _kpi("가능 언어", net["languageCount"], "개 언어", lang_sub)
        + _kpi("네트워크 인력", net["total"], "명", "중복 등록 인력 제외")
    )
    cards = "".join(_card(c, action) for c in countries)

    lines = [
        f'  <section class="wm-section" id="network" aria-labelledby="wm-title" data-network="{action}">',
        '    <div class="container">',
        '      <div class="wm-head">',
        '        <p class="eyebrow"><span class="dot"></span> 글로벌 네트워크</p>',
        f'        <h2 id="wm-title">코디·통역 인력, <span class="wm-hl">{net["countryCount"]}개국 {net["cityCount"]}개 지역</span>에서 활동합니다</h2>',
        f'        <p class="wm-lead">{esc(lead)}</p>',
        '      </div>',
        '      <ul class="wm-kpis">',
        kpis.rstrip("\n"),
        '      </ul>',
        '      <div class="wm-board">',
        '        <div class="wm-stage" data-wm-stage>',
        '          <div class="wm-loading">세계 지도를 불러오는 중입니다.</div>',
        '        </div>',
        '        <div class="wm-legend">',
        '          <span class="wm-legend-key"><i></i>색이 진할수록 등록 인력이 많은 국가입니다</span>',
        f'          <span class="wm-legend-hint">{esc(hint)}</span>',
        '        </div>',
        '        <div class="wm-detail" data-wm-detail>',
        '          <div class="wm-detail-main">',
        f'            <p class="wm-detail-hint">{esc(detail_hint)}</p>',
        f'            <div class="wm-detail-meta"><span><b>가장 많은 국가</b> {esc(top3)}</span></div>',
        '          </div>',
        '        </div>',
        '      </div>',
        '      <div class="wm-cards-title">',
        '        <h3>국가별 국기와 거점 도시</h3>',
        f'        <span>{net["countryCount"]}개국 · {net["cityCount"]}개 도시·지역 · {esc(updated)} 기준</span>',
        '      </div>',
        '      <div class="wm-cards" role="list">',
        cards.rstrip("\n"),
        '      </div>',
    ]
    if dd.get("unique"):
        note = (
            "기준일 %s · %s 엑스포메이트 코디·통역 인력 자료 %d명(인력 게시판 공개 %d명 포함)과 "
            "LOCAL INTERP 통역사 자료 %d명에서 같은 이메일로 등록된 %d명을 한 번만 세어 %d명으로 집계했습니다. "
            "국가·도시·언어는 거주 지역 기준이며 이름·연락처 등 개인정보는 표시하지 않습니다."
            % (updated, base, dd["expomateRegistered"], net["boardTotal"], dd["localinterpRegistered"],
               dd["shared"], dd["unique"])
        )
    else:
        note = (
            "기준일 %s · %s 국가·도시·언어는 거주 지역 기준이며 이름·연락처 등 개인정보는 표시하지 않습니다."
            % (updated, base)
        )
    lines.append(f'      <p class="wm-note">{esc(note)}</p>')
    if foot:
        lines.append(foot.rstrip("\n"))
    lines += [
        '    </div>',
        '  </section>',
    ]
    return "\n".join(lines) + "\n"


def inject_index(net, path=None):
    """index.html 의 <!-- NETWORK:START --> ~ <!-- NETWORK:END --> 사이를 다시 쓴다."""
    target = Path(path) if path else (ROOT / "index.html")
    text = target.read_text(encoding="utf-8")
    pattern = re.compile(r"[ \t]*" + re.escape(SECTION_START) + r".*?" + re.escape(SECTION_END), re.S)
    if not pattern.search(text):
        raise SystemExit("index.html에 NETWORK 마커가 없습니다")
    block = "  " + SECTION_START + "\n" + section_html(net, "link") + "  " + SECTION_END
    new = pattern.sub(lambda m: block, text, count=1)
    if new == text:
        return False
    target.write_text(new, encoding="utf-8")
    return True


def write_json(out, path=None):
    target = Path(path) if path else OUT
    target.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    local = load_local_aggregate()
    out = build(data, local)
    write_json(out)
    print("OK data/network.json: %d명 · %d개국 · %d개 도시 · %d개 언어" % (
        out["total"], out["countryCount"], out["cityCount"], out["languageCount"]))
    dd = out.get("dedupe") or {}
    if dd:
        print("   중복 제거: 엑스포메이트 등록 %d + LOCAL INTERP %d − 이메일 일치 %d = %d" % (
            dd["expomateRegistered"], dd["localinterpRegistered"], dd["shared"], dd["unique"]))
    for r in out["countries"]:
        print("  %-3s %-8s %3d명 (게시판 %3d · LOCAL %3d)  %s | %s" % (
            r["code"], r["name"], r["total"], r["boardTotal"], r["localCount"],
            ", ".join("%s %d" % (c["name"], c["count"]) for c in r["cities"]),
            " · ".join(r["languages"])))
    changed = inject_index(out)
    print("index.html 네트워크 섹션 " + ("갱신" if changed else "변경 없음"))
    script = ROOT / "_tools" / "build_coordinators.py"
    if script.exists():
        subprocess.run([sys.executable, str(script)], check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
