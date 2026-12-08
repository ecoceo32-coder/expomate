# 폼 백엔드 인계 — FormSubmit → Formspree (2026-12-08)

엑스포메이트의 상담·지원 폼 두 개가 2026-12-08 오전부터 **FormSubmit(https://formsubmit.co)**
장애(Cloudflare 521)로 접수 자체가 막혔습니다. 방문자는 신청 후 `HTTP ERROR 521` 화면을 봤습니다.
같은 날 **Formspree**로 백엔드를 바꿔 두 폼을 복구했습니다.

## 1. 새 백엔드

| 항목 | 값 |
|---|---|
| 서비스 | Formspree (https://formspree.io) — 무료 플랜 |
| 계정 | `ecoceo32@gmail.com` (표시 이름 Jupil Joung, 워크스페이스 "My First Project") |
| 대리참관 신청 폼 | `https://formspree.io/f/xoewvlbw` (폼 이름: 엑스포메이트 대리참관 신청) |
| 코디·통역 지원 폼 | `https://formspree.io/f/mgayvzqz` (폼 이름: 엑스포메이트 코디·통역 지원) |
| 알림 받는 주소 | `ecoceo32@gmail.com` |
| 무료 한도 | **월 50건** (계정 기준), 제출 이력 30일 보관, 커스텀 리다이렉트·허니팟 포함 |
| 대시보드 | https://formspree.io/forms (접수·스팸함·설정·폼 끄기 모두 여기) |

### 키 보관
- **Formspree의 폼 ID(`xoewvlbw`, `mgayvzqz`)는 공개 값입니다.** 웹페이지 소스에 그대로 들어가며,
  비밀 키가 아닙니다(Web3Forms식 access key와 같은 성격). 그래서 저장소에 커밋되어 있습니다.
- 대시보드 로그인 비밀번호는 **작업을 진행한 쪽이 임시로 만들어 쓰고 어디에도 남기지 않았습니다.**
  대시보드에 들어가야 하면 https://formspree.io/login 에서 `ecoceo32@gmail.com`으로
  **Forgot your password?** → 메일로 온 재설정 링크로 새 비밀번호를 정하면 됩니다.

### 왜 Web3Forms가 아닌가
브리프 1순위였던 Web3Forms는 접수 키를 발급하는 화면(`app.web3forms.com`)이
Cloudflare "보안 확인" 무한 대기로 막혀 키를 받을 수 없었습니다(새 세션·홈페이지 경유 포함 3회 이상 시도).
제출 API 자체는 살아 있지만 서버(스크립트) 제출은 유료 플랜 전용이라, 브리프 2순위인 Formspree로 갔습니다.

## 2. 사이트에서 바뀐 것

| 파일 | 변경 |
|---|---|
| `index.html` | `#apply-form` action → `https://formspree.io/f/xoewvlbw`. hidden 필드 정리 |
| `recruit/index.html` | `#recruit-form` action → `https://formspree.io/f/mgayvzqz`. hidden 필드 정리 |
| `assets/js/main.js` | `FS_AJAX` → Formspree 엔드포인트, 성공 판정에 `ok:true` 추가, 허니팟 이름 반영 |
| `assets/js/recruit.js` | 위와 동일(지원 폼) |
| `verify.py`, `_tools/verify_live_contact.py`, `_tools/i18n/*` | 폼 검사·QA 스크립트의 엔드포인트/모의 응답 갱신 |
| `_tools/test_form_formspree.py` | 폼 제출 로컬 검사(요청 가로채 성공·실패 경로 검증) — 새로 추가 |

### 필드 매핑 (FormSubmit → Formspree)

| FormSubmit | Formspree | 비고 |
|---|---|---|
| `_subject` | `subject` | 알림 메일 제목이 됨 |
| `_next` | `_next` | JS가 꺼진 브라우저의 기본 전송 후 이동 주소(성공 시 `thanks.html`) |
| `_replyto` | (삭제) | `email` 필드가 회신주소(Reply-To) 역할을 함 |
| `_template` | (삭제) | Formspree에는 표 템플릿 개념 없음 |
| `_captcha` | (삭제) | 무료 플랜은 `_captcha` 제어 불가(자체 Formshield 사용) |
| `_honey` | `_gotcha` | Formspree 허니팟. 값이 차 있으면 스팸 처리 |
| `email` | `email` | 신청자 이메일(회신주소). JS가 `#f-email` 값을 복사 |

- 필드 이름·검증(`required`, 연락처 8자리 검사, 개인정보 동의), 실패 시 오류 문구와
  `mailto:` 대체 링크, `thanks.html`·`recruit/thanks.html` 내용은 **그대로**입니다.
- 제출은 지금도 `fetch` POST(`Accept: application/json`) → 성공 응답(`{"ok":true}`)이면
  각 폼의 thanks 페이지로 `location.replace`. 실패면 오류 문구 + 이메일 대체 링크.

## 3. 관리자 알림 메일 형식 (2026-12-08 실제 수신 확인)

```
보낸사람: Formspree <noreply@formspree.io>
제목:    [엑스포메이트] 대리참관 신청이 접수되었습니다   (또는 코디·현지 통역 지원서가 접수되었습니다)
Reply-To: 신청자가 적은 이메일
본문(텍스트):
  Hey there,

  Someone just submitted your form on expomate.co.kr/. Here's what they had to say:

  email:
  <신청자 이메일>

  회사명:
  <값>

  담당자명:
  <값>
  ...

  Submitted 04:47 AM - 08 December 2026
  ---
  You are receiving this because you confirmed this email address ...
```

- **표(table)가 아니라 `라벨:` 다음 줄에 값이 오는 블록**이 빈 줄로 구분되는 형식입니다.
  값이 비어 있으면 라벨 다음이 곧바로 빈 줄입니다(예: `가능 외국어:` → 빈 줄).
- 블록 순서는 폼 필드 순서와 같고, 빈 값 필드도 빠지지 않고 나옵니다.
- 스팸 필터(Formshield)가 `테스트`·`폼복구테스트` 같은 시험 문구가 들어간 접수를 **스팸함으로 보내면
  메일이 아예 오지 않습니다.** 실제 문의 문구의 접수는 정상 수신합니다(같은 조건에서 확인).
  접수가 안 보이면 대시보드의 해당 폼 **Spam** 탭을 확인하고, 필요하면 선택 후 **Not Spam**
  (그러면 알림 메일이 다시 발송됩니다).

## 4. 접수 후처리 파이프라인

`scheduled-actions/💌-엑스포메이트-접수-확인-메일/` (30분 간격, 등록은 그대로 유지)

- `check.sh`의 Gmail 검색어를 `from:submissions@formsubmit.co subject:"엑스포메이트"` →
  **`from:noreply@formspree.io subject:"엑스포메이트"`** 로 바꿨습니다.
  (`Welcome to Formspree` 같은 다른 안내 메일은 보낸주소·제목이 달라 걸리지 않습니다.)
- `action.md`의 본문 파싱 규칙을 위 블록 형식으로 고쳤습니다.
  (`지원_구분` 같은 밑줄 표기도 실제 필드명 `지원 구분`으로 정리, `희망 업체 수` → `희망 업체`.)
- **신청자 확인 메일은 계속 우리 Gmail(`ecoceo32@gmail.com`)에서 이 작업이 직접 보냅니다.**
  Formspree 자동회신(유료)은 쓰지 않습니다(중복 발송 방지).
- 구글 시트 DB(`10sUNqZxykFD7pM4u4HT6t0VJzPH-gJvDmLc55NvAZmI`) 기록 방식은 그대로입니다.

## 5. 검증 기록 (2026-12-08)

- 로컬 폼 검사 `python3 _tools/test_form_formspree.py` → **12/12 통과**
  (성공 시 thanks 이동, 실패 시 오류 문구·대체 링크, 요청 필드/엔드포인트, `_gotcha`·`_next` 미전송).
- 라이브 실제 제출(브라우저):
  - `https://expomate.co.kr/` 대리참관 신청 → `https://expomate.co.kr/thanks.html` 이동
  - `https://expomate.co.kr/recruit/` 지원서 → `https://expomate.co.kr/recruit/thanks.html` 이동
  - 관리자 메일 수신 확인(아래 표), 스크린샷 `shots/form-backend-20261208/`

| 접수 시각(KST) | 폼 | 알림 메일 messageId | 비고 |
|---|---|---|---|
| 13:38 | 대리참관 | `1a253f24a3939d5d` | API 직접 시험(제목·본문 형식 확인용) |
| 13:45 | 대리참관 | `1a253f90c50383a1` | 라이브 제출. 스팸함에 들어가 **Not Spam** 후 알림 발송됨 |
| 13:46 | 코디·통역 | `1a253f9b3f634e48` | 라이브 제출. 위와 동일 경로 |
| 13:47 | 대리참관 | `1a253fab7222de55` | 실제 문의 문구로 재시험 → **스팸 없이 정상 수신** |

- `verify.py` 로컬 검사는 폼 항목 포함 통과, 기존부터 있던 `blog lists 5 posts`(현재 6편) 항목만 실패 —
  이번 변경과 무관한 기존 기대값입니다.

## 6. 남은 위험·알아 둘 것

1. **무료 한도 월 50건.** 두 폼 합쳐 50건을 넘으면 접수가 거절됩니다(응답 4xx → 사이트는 오류 문구 표시).
   넘길 것 같으면 유료 플랜으로 올리거나 폼을 나눠야 합니다. 현재 사용량은 대시보드 Overview에서 확인.
2. **스팸 필터(Formshield)의 조용한 차단.** 시험 문구가 섞인 접수는 스팸함으로 가고 메일이 오지 않습니다.
   실제 문의는 통과하는 것을 확인했지만, 가끔 진짜 문의가 걸릴 수 있으니 주 1회 정도 대시보드 Spam 탭을 보는 게 안전합니다.
   (무료 플랜은 필터 임계값·분류기 조정 불가.)
3. **자동회신 미지원(무료).** 신청자 확인 메일은 지금처럼 Gmail 파이프라인이 보냅니다.
4. **도메인 잠금 없음.** 폼 ID가 공개라 다른 사이트에서 이 엔드포인트로 스팸을 보낼 수 있습니다(도메인 제한은 유료).
   허니팟(`_gotcha`)과 Formshield가 1차 방어입니다.
5. **되돌리기.** 사이트만 FormSubmit으로 되돌리려면 `git revert bb66e9c`(Formspree 교체 커밋) 후
   `check.sh` 검색어와 `action.md` 파싱을 FormSubmit 표 형식으로 되돌려야 합니다. FormSubmit이 복구된 경우에만 의미가 있습니다.
