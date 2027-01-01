# 엑스포메이트 (ExpoMate) 홈페이지

전시회 대리참관 서비스 **엑스포메이트**의 단독 홈페이지입니다. 운영사는 **글로벌씨엔에스**입니다(대표 정주필).

- 슬로건: 바쁜 대표님 대신, 전시장을 뜁니다
- 보조 문구: 직원 한 명 보내는 비용보다 싸게, 전시회 성과는 더 확실하게

## 구성

```
index.html                     메인 랜딩 (CES 2027 사전예약·소개·패키지·견적 계산기·전시회·리포트·FAQ·신청)
thanks.html                    신청 완료 페이지 (폼 전송 성공 후 이동)
terms.html                     이용약관 (제1~14조·부칙, 사업자 정보)
blog/index.html                블로그 목록
blog/exhibition-proxy-guide/   칼럼 1 — 전시회 대리참관 완전 가이드
blog/ces-2027-remote-scouting/ 칼럼 2 — CES 2027 대리참관 준비
blog/b2b-exhibition-roi-cost/  칼럼 3 — 직원 출장 vs 대리참관 비용·성과
assets/css/style.css           메인·공통 스타일
assets/css/blog.css            블로그·아티클 스타일
assets/js/main.js              내비게이션·견적 계산기·전시회 필터·모달·폼 검증
assets/*.jpg                   히어로/부스/상담/보고서 이미지 (1200px, ≤130KB)
robots.txt, sitemap.xml        검색엔진용
verify.py, shots.py            로컬 검증·스크린샷 스크립트
SEARCH-REGISTRATION.md         검색 등록 절차와 현재 상태
```

## 로컬에서 보기

```bash
cd work/expomate
python3 -m http.server 8080
# http://127.0.0.1:8080/
```

정적 사이트라 빌드 과정이 없습니다. 파일을 고치면 바로 반영됩니다.

## 주요 동작

- **견적 계산기**: 패키지(기본/골드/프리미엄/해외) + 전시회 선택 → VAT 별도·포함 금액 자동 계산.
  - 기본 30만 / 골드 50만 / 프리미엄 100만원, VAT 10%. 희망 업체 수 제한·추가 요금 없음(신청 후 상담에서 조율).
  - 전시회 선택에서 CES 2027(해외)을 고르거나 해외 패키지를 고르면 별도 견적으로 표시.
- **CES 2027 카테고리별 사전예약**(`#ces`, 히어로 바로 아래 네이비 밴드): 카테고리 6종(직접 입력 포함) + 라이트 150만원·스탠다드 200만원(VAT 별도) + 풀패키지 맞춤 견적.
  - 카테고리 버튼 → 신청서 `#f-category` 자동 입력, 플랜 버튼 → `#f-expo`=CES 2027·`#f-package`=해당 CES 상품 자동 입력 후 `#apply`로 이동.
  - 신청서의 패키지 셀렉트에 `CES 2027 라이트 (150만원)`, `CES 2027 스탠다드 (200만원)`, `CES 2027 풀패키지 (맞춤 견적)` 옵션이 추가되어 있음.
- **전시회 카드**: 업종 필터 + 카드 클릭 시 신청서의 전시회명 자동 입력(CES는 CES 라이트 패키지로 전환).
- **모달**: 샘플 보고서 3종(기본 엑셀/골드/프리미엄), 개인정보, 환불 규정. ESC·배경 클릭으로 닫힘.
- **신청 폼**: Formspree(`https://formspree.io/f/xoewvlbw`) POST. 폼 처리 JS는 `assets/js/main.js`의 `FS_AJAX`.
  - 코디·통역 지원 폼은 별도 폼(`https://formspree.io/f/mgayvzqz`, `assets/js/recruit.js`).
  - `_next`는 `https://expomate.co.kr/thanks.html` — **도메인이 바뀌면 이 값도 바꿔야 합니다.** (JS가 꺼진 브라우저가 Formspree 기본 전송로를 탈 때 쓰입니다.)
  - 계정·무료 한도·알림 메일 형식·접수 후처리: `tools/HANDOVER.md` 참고. 2026-12-08 FormSubmit(Cloudflare 521 장애)에서 Formspree로 교체했습니다.

## 수정할 때

- **가격·문구**: `index.html`의 `.price-grid`와 견적 계산기(`data-package`)를 함께 고칩니다. `assets/js/main.js`의 `PKG` 객체와 `PKG_OPTION`도 같은 값이어야 합니다.
- **전시회 추가**: `index.html`의 `.expo-grid`에 카드 복사 → `data-cat`(it/mfg/battery/display/global)과 `data-expo`(신청서에 들어갈 이름) 수정. `#expo-list`(datalist)에도 추가.
- **블로그 글 추가**: `blog/` 아래 새 폴더에 `index.html` 작성 → `blog/index.html`의 카드 주석 위치에 복사 → `sitemap.xml`에 URL 추가. 아티클의 `Article`·`FAQPage` JSON-LD와 canonical·og URL도 새 주소로 바꿉니다.
- **이미지 교체**: `assets/`에 같은 파일명으로 넣으면 됩니다. 1200px 이하 JPG(q82) 권장.

## 배포 (GitHub Pages 기준)

현재 저장소는 만들지 않았습니다(2026-12-02, `gh` 토큰이 유효하지 않아 push 불가). 사용자가 저장소 생성을 승인하면 아래 순서로 진행합니다.

```bash
cd work/expomate
git init -b main
git add .
git commit -m "ExpoMate website + blog"
gh repo create expomate-site --public --source=. --push
# GitHub → Settings → Pages → Source: Deploy from a branch → main / (root)
```

- `.nojekyll` 포함되어 있어 `_next` 같은 파일도 그대로 배포됩니다.
- 임시 주소는 `https://<계정>.github.io/expomate-site/`가 되므로, 그대로 쓸 경우 `sitemap.xml`·canonical·`_next`의 `expomate.co.kr`을 임시 주소로 일괄 치환해야 합니다. **도메인 연결 시 다시 원래 값으로 되돌립니다.**
- 도메인 연결: GitHub Pages Custom domain에 `expomate.co.kr` 입력 → DNS에 A 레코드(185.199.108.153 등) 또는 CNAME 설정 → Enforce HTTPS.
- Netlify/Vercel을 쓸 경우 루트 디렉터리를 그대로 올리면 됩니다(`netlify.toml` 불필요).

## 확정이 필요한 값 (기획서·상담에서 정할 것)

| 항목 | 현재 사이트에 쓴 값 | 비고 |
|---|---|---|
| 도메인 | `expomate.co.kr` | DNS 조회 결과 레코드 없음(2026-12-02). 미등록/미연결. 키프리스 상표 확인 필요 |
| 희망 업체 수 | 제한 없음(패키지 금액 고정) | 2026-12-05 사용자 지시로 업체 수 제한과 초과 요금 규정 삭제. 현장 동선·상담 일정에 맞춰 신청 후 조율 |
| 결과물 전달 | 종료 후 2영업일 이내 | 사이트용으로 정한 운영 기준. 실제 SLA 확인 필요 |
| 환불 | 7일 전 전액, 7일 이내 공제 후 환불, 당일 환불 불가 | 기획서 예시 기준으로 작성. 세부 기준은 계약서 확정 필요 |
| 사업자 정보 | 글로벌씨엔에스 / 대표 정주필 / 211-08-02448 / 통신판매업신고 제 2012-서울서초-1425호 / 서울시 서초구 강남대로 365, 1709호 (서초동, 도씨에빛1차) / info@expomate.co.kr | globaltrans.co.kr 푸터의 공개 정보 기준(2026-12-02). 이메일은 2026-12-09 공식 주소 info@expomate.co.kr로 통일(→ ecoceo32@gmail.com 포워딩) |
| CES 2027 패키지 | 라이트 1,500,000원 / 스탠다드 2,000,000원 (VAT 별도) | 2026-12-06 사용자 지시("2번 150~200으로 진행")로 확정. 입장권·세부 포함 범위는 상담에서 확정(사이트에도 그렇게 안내) |
| 프리미엄 인력 | 경험자 또는 기자 | 기획서 결정 사항 미확정 |

## 검증

```bash
python3 verify.py    # 기능·SEO 검사 (로컬 서버를 스크립트가 직접 띄움)
python3 shots.py     # 데스크톱 1280 / 모바일 390 스크린샷
```

- `verify.py`는 Chromium 실행을 위해 `LD_LIBRARY_PATH=/workspace/.cache/cd/root/usr/lib/x86_64-linux-gnu`를 사용합니다.
- 결과: `verify_report.json`, 스크린샷: `downloads/expomate_desktop.png`, `downloads/expomate_mobile.png`.

## 전시회 정보 페이지 (`/exhibitions/`)

국내·해외 전시회 일정을 데이터로 불러와 카드로 보여 주고, 카드에서 바로 대리참관 신청(메인 `#apply` 폼에 전시회명 자동 입력)으로 이어지는 페이지입니다.

| 구성 | 파일 |
|---|---|
| 화면 | `exhibitions/index.html`, `assets/css/exhibitions.css`, `assets/js/exhibitions.js` |
| 데이터 | `data/exhibitions.json` (국내 `domestic`, 해외 `overseas`, `global_top10`, `updated_at`, `sources`) |
| 10대 전시회 | `data/global_top10_2027.json` (수기 관리) → `_tools/build_top10.py` |
| 수집 | `_tools/fetch_exhibitions.py` |
| 자동 갱신 | `.github/workflows/update-exhibitions.yml` (매주 월요일 03:00 KST, 수동 실행 가능) |

- 국내: 한국전시산업진흥회(AKEI) 국내전시일정(`bo_table=schedule`, 월별 목록을 페이지 끝까지 파싱).
- 해외: KOTRA 글로벌 전시 플랫폼(GEP) `selectOvrssExbiInfoList.do` POST 연동. GEP 목록 응답은 100건당 9MB(썸네일 base64)라 **참가업체 1,000개 초과(prtpcoCnt=4)** 대형 전시회만 받습니다 — 연 300건 안팎.
- 수동 실행:

```bash
python3 _tools/fetch_exhibitions.py            # 오늘부터 12개월
python3 _tools/fetch_exhibitions.py --quick    # 연결 점검(국내 1개월·해외 1페이지)
python3 _tools/fetch_exhibitions.py --only overseas
```

### 2027 글로벌 10대 전시회 (수기 관리, 주간 갱신과 분리)

2027년 세계 10대 전시회는 주최 측 공식 홈페이지에서 확인한 값이라 자동 수집에 맡기지 않습니다. `data/global_top10_2027.json`에 두고, 수집기가 이 파일을 읽어 `exhibitions.json`에 합칩니다. 그래서 주간 갱신이 돌아도 지워지지 않습니다.

- 합치는 방식: 해외 목록에서 같은 전시회(CES·Hannover Messe·CHINAPLAS·캔톤페어 1·2기·CIIE·CIFF 두 기간)를 찾아 비어 있던 공식 홈페이지·주최·분야를 채우고, 없던 전시회(MWC Barcelona·CIFF·IFA·Anuga·MEDICA·캔톤페어 3기)는 `source: "ExpoMate"`로 새로 넣습니다. `featured`(순위)가 붙은 항목이 10대 전시회입니다.
- 문구·일정을 바꿀 때:

```bash
python3 _tools/build_top10.py          # 두 페이지의 GT10:START~END 사이 재생성
python3 _tools/build_top10.py --check  # 최신인지 확인
python3 _tools/fetch_exhibitions.py --top10-only   # DB만 다시 합치기(수집 없음)
python3 _tools/verify_top10.py         # 10건 노출·카운트·중복·레이아웃 검증
```

## 2027 한국 전시회 캘린더 (`/korea-exhibitions/`)

코엑스(COEX)·킨텍스(KINTEX)·벡스코(BEXCO) 공식 홈페이지가 공개한 **2027년 전시회 일정**을 월간 캘린더·목록·상세 팝업으로 보여 주는 페이지입니다. 상세 팝업의 `이 전시회 대리참관·통역 신청`은 `/?expo=<전시회명>&utm_source=한국전시회일정#apply` 로 이어져 메인 신청서에 전시회명이 자동으로 채워집니다.

| 구성 | 파일 |
|---|---|
| 화면 | `korea-exhibitions/index.html`, `assets/css/korea-exhibitions.css`, `assets/js/korea-exhibitions.js` |
| 데이터 | `data/korea-exhibitions-2027.json` (`items[]` — id·venue·title·start_date·end_date·hall·category·url·homepage·host, `counts`, `months`, `as_of`, `updated_at`) |
| 수집 | `_tools/fetch_korea_exhibitions.py` (표준 라이브러리만 사용) |
| 정적 블록 | `_tools/build_korea_exhibitions.py` — `korea-exhibitions/index.html`의 `KX_JSONLD`(ItemList/Event JSON-LD)·`KX_STATUS`(기준일 공개 범위 문단) 재생성 |

- 출처: 코엑스 행사 일정(`coex.co.kr/event/full-schedules/`, 분류 Exhibition만), 킨텍스 전체 일정(`kintex.com/web/ko/event/list.do`, 분류 전시회만), 벡스코 행사일정(`bexco.co.kr/.../EventScheduleMgr/list.do`, 분류 전시만). 공연·회의·문화행사는 넣지 않습니다.
- 날짜를 추정하지 않습니다. 전시장이 아직 공개하지 않은 월은 비워 두고, 그 사실을 페이지의 `지금 공개된 2027년 일정 범위` 문단에 그대로 적습니다(예: 2027-01-01 기준 킨텍스는 1월·4월 2건만 공개).
- 분류 6종(산업 / IT·AI / 뷰티·식품 / 의료·바이오 / 모빌리티·에너지 / 소비재·기타)은 코엑스 공식 분야 태그를 우선 쓰고, 없으면 제목·소개글 키워드로 정합니다(`OVERRIDES`·`KEYWORD_RULES`).
- 갱신:

```bash
python3 _tools/fetch_korea_exhibitions.py      # 세 전시장 다시 수집 → data/korea-exhibitions-2027.json
python3 _tools/build_korea_exhibitions.py      # JSON-LD·공개 범위 문단 다시 쓰기
```
