# 검색 등록 (SEO/GEO) — 상태와 절차

기준일: 2026-12-02. 사이트는 로컬에서 완성되어 있고, **도메인(`expomate.co.kr`)이 아직 등록·연결되지 않아 검색엔진 등록 자체는 대기 상태**입니다.

## 1. 완료된 것 (기술 준비)

| 항목 | 상태 | 위치 |
|---|---|---|
| `robots.txt` | 완료 | `/robots.txt` — 전체 허용 + sitemap 위치 |
| `sitemap.xml` | 완료 | 홈 + `/blog/` + 칼럼 3편, 총 5개 URL, `lastmod` 2026-12-02 |
| canonical | 완료 | 5개 페이지 모두 `https://expomate.co.kr/...` |
| OG/Twitter 메타 | 완료 | 5개 페이지 모두 |
| 구조화 데이터 | 완료 | 홈: Organization·Service·FAQPage / 블로그: Blog / 칼럼: Article·FAQPage·BreadcrumbList |
| 모바일 대응 | 완료 | 390px 기준 확인 |
| 페이지 속도 | 완료 | 이미지 1200px·q82(93~120KB), 외부 의존은 Pretendard CDN 1개 |
| 내부 링크 | 완료 | 홈 ↔ 블로그 ↔ 칼럼 상호 연결 |

## 2. 아직 못 한 것 (도메인·계정 필요)

| 항목 | 막힌 이유 | 필요한 조치 |
|---|---|---|
| 네이버 서치어드바이저 | 사이트 소유확인은 **실제 접속 가능한 URL**이 필요. 도메인 미등록 | 도메인 등록·연결 후 진행. 로그인할 네이버 계정 확인 필요 |
| 구글 서치콘솔 | 동일 | 도메인 연결 후 진행. 로그인할 구글 계정 확인 필요(현재 연결된 `ecoceo32@gmail.com` 사용 여부) |
| 다음 검색등록 | 동일 | 도메인 연결 후 진행 |
| 빙 웹마스터 | 동일 (구글 서치콘솔에서 가져오기 가능) | 도메인 연결 후 진행 |
| GitHub Pages 배포 | `gh` 토큰 무효(`gh auth status` 실패), 저장소 미생성 | 저장소 생성 승인 필요 |

> 도메인 없이 임시 주소로 먼저 등록할 수도 있지만, 나중에 도메인을 붙이면 canonical·sitemap·소유확인이 모두 다시 필요합니다. **도메인을 먼저 연결한 뒤 한 번에 등록하는 편이 안전합니다.**

## 3. 도메인 연결 후 실행 순서

### 네이버 서치어드바이저
1. https://searchadvisor.naver.com/ 로그인
2. 웹마스터 도구 → 사이트 추가 → `https://expomate.co.kr`
3. 소유확인: HTML 파일 다운로드 → 사이트 루트에 업로드(예: `naver8f3...html`) 후 확인 버튼.
   - 파일 업로드가 어려우면 meta 태그 방식을 `index.html` `<head>`에 추가.
4. 요청 → 사이트맵 제출 → `https://expomate.co.kr/sitemap.xml`
5. 수집 요청: 홈, `/blog/`, 칼럼 3편 (하루 요청 한도 주의)
6. RSS 제출은 블로그 RSS(`/blog/feed.xml`)를 만들었을 때만. (현재 없음)

### 구글 서치콘솔
1. https://search.google.com/search-console 로그인
2. 속성 추가 → URL 접두어 `https://expomate.co.kr/`
3. 소유확인: HTML 파일 업로드 또는 HTML 태그(`index.html` head)
4. Sitemaps → `sitemap.xml` 제출
5. URL 검사 → 색인 생성 요청 (홈·블로그·칼럼 3편)

### 빙 웹마스터
1. https://www.bing.com/webmasters 로그인
2. "Import from Google Search Console"로 가져오기 (가장 빠름)
3. Sitemap 제출 확인, IndexNow 사용 시 키 파일 업로드

### 다음 검색등록
1. https://register.search.daum.net/ 접속
2. 개인/기업 구분 후 사이트 URL·이름·설명 입력, 수집 허용 설정
3. 등록 결과는 메일로 통보

## 4. 등록 후 확인할 것

- 네이버: 사이트맵 제출 후 수집 현황, "수집 제외" 사유
- 구글: 페이지 색인 생성 여부(`site:expomate.co.kr`), Core Web Vitals
- 빙/다음: 색인 수
- 검색 유입: UTM(`?utm_source=ceotoday|aitoday|blockchaintoday`)로 매체별 신청 출처 측정 — 신청 폼의 `유입경로` 필드에 자동 기록됩니다.

## 5. GEO(AI 검색 인용) 준비 상태

- FAQPage 구조화 데이터: 홈 6문항 + 칼럼별 3문항
- 질문형 H2와 첫 문단 직답 구조 (칼럼 3편)
- 숫자·표·기준일 명시 (가격, 초과 요금, VAT, 전달 기간)
- 조직·서비스·가격 Offer 스키마 (홈)
- `llms.txt`는 아직 없음. 필요하면 추가 가능(주요 URL·요약·가격·연락처 목록).

## 6. 사용자에게 확인이 필요한 것

1. **도메인**: `expomate.co.kr` 등록 진행 여부(현재 DNS 없음). 미등록이면 `expomate.kr` 또는 "엑스포메이트 코리아" 대안.
2. **등록 계정**: 네이버·구글·다음·빙 로그인에 쓸 계정. 구글은 연결된 `ecoceo32@gmail.com`로 진행해도 되는지.
3. **배포 승인**: GitHub 저장소 생성·Pages 배포를 진행해도 되는지(현재 `gh` 토큰 무효로 재연결 필요).
4. **상표**: 키프리스에서 "엑스포메이트"(35류 중심) 확인 — 사이트 오픈 전 확인 권장.
