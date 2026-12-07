"""purge_partners.py — '미디어 파트너·CEO투데이·AI투데이·블록체인투데이·통역 협력·글로벌번역' 문구 제거 (2026-12-08 지시)

- 모든 페이지 푸터의 미디어 파트너 줄 삭제
- 홈 파트너 스트립 삭제, 미디어 3사 카드 → 패키지 결과물 안내로 교체, 신뢰 문구 정리
- 블로그·FAQ·llms.txt·feed.xml·JSON-LD 에서 해당 상호 제거
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

FOOTER = "      <p>미디어 파트너 CEO투데이 · AI투데이 · 블록체인투데이 · 통역 협력 글로벌번역</p>\n"

PAIRS = [
    # 푸터 줄
    (FOOTER, ""),
    # JSON-LD alternateName
    ('      "alternateName": "글로벌번역",\n', ""),
    # 홈 히어로 배지
    ("<span>미디어 3사<br>현장 리포트</span>", "<span>현장 사진<br>명함·보고서</span>"),
    # 홈 신뢰 문구
    ("엑스포메이트는 코엑스·킨텍스에서 시작해, 미디어 3사와 통역 네트워크를 등에 업고 움직입니다.",
     "엑스포메이트는 코엑스·킨텍스에서 시작해, 현장을 직접 뛰는 코디·통역 인력과 함께 움직입니다."),
    ("<li><strong>언론사 기반</strong><span>미디어 3사가 함께 만드는 현장 기록.</span></li>",
     "<li><strong>현장 기록</strong><span>사진·명함·보고서를 한 번에 정리합니다.</span></li>"),
    ("<li><strong>통역 네트워크</strong><span>글로벌번역과 함께 해외·외국 부스까지.</span></li>",
     "<li><strong>통역 지원</strong><span>해외 전시회는 현지 통역과 함께 상담합니다.</span></li>"),
    # FAQ (본문·JSON-LD)
    ("통역 협력사 <strong>글로벌번역</strong>의 네트워크로 외국 부스 상담과 통역도 함께 진행할 수 있습니다.",
     "현지 통역 인력을 함께 붙여 외국 부스 상담도 진행할 수 있습니다."),
    ("통역 협력사 글로벌번역의 네트워크로 외국 부스 상담과 통역도 함께 진행할 수 있습니다.",
     "현지 통역 인력을 함께 붙여 외국 부스 상담도 진행할 수 있습니다."),
    # 계산기·FAQ 텍스트(JS/사전과 동일 문장)
    ("해외 전시회는 위 패키지 기준에 항공·숙박·입장료 실비를 더해 별도 견적을 냅니다. 글로벌번역 통역 네트워크로 외국 부스 상담도 가능합니다.",
     "해외 전시회는 위 패키지 기준에 항공·숙박·입장료 실비를 더해 별도 견적을 냅니다. 현지 통역 인력을 붙여 외국 부스 상담도 가능합니다."),
    ("위 패키지 기준에 항공·숙박·입장료 실비를 더해 별도 견적을 냅니다. 글로벌번역 통역 네트워크로 외국 부스 상담도 가능합니다.",
     "위 패키지 기준에 항공·숙박·입장료 실비를 더해 별도 견적을 냅니다. 현지 통역 인력을 붙여 외국 부스 상담도 가능합니다."),
    ("라스베이거스. 해외 별도 견적, 글로벌번역 통역 가능.",
     "라스베이거스. 해외 별도 견적, 현지 통역 가능."),
    ("글로벌번역과 함께 해외·외국 부스까지.", "해외 전시회는 현지 통역과 함께 상담합니다."),
    # 블로그 — CES 2027 현장 밀착 취재
    ("국내 전시회와 다른 비용 구조, 현장에서 확인할 5가지, 글로벌번역 통역을 붙이는 방법, D-30부터",
     "국내 전시회와 다른 비용 구조, 현장에서 확인할 5가지, 현지 통역을 붙이는 방법, D-30부터"),
    ("가능합니다. 통역 협력사 글로벌번역의 네트워크로 통역을 붙일 수 있습니다.",
     "가능합니다. 현지 통역 인력을 함께 붙일 수 있습니다."),
    ("<li>통역은 글로벌번역 네트워크로 붙이고,", "<li>통역은 현지 통역 인력으로 붙이고,"),
    ("엑스포메이트는 통역 협력사 글로벌번역의 네트워크로 통역을 함께 붙입니다.",
     "엑스포메이트는 현지 통역 인력을 함께 붙입니다."),
    # 블로그 — CES 2027 비용
    ("스탠다드에 통역(글로벌번역 네트워크)을 붙이는 조합.", "스탠다드에 현지 통역을 붙이는 조합."),
    # llms.txt
    ("통역 협력사 글로벌번역 네트워크로 외국 부스 상담·통역을 함께 진행할 수 있습니다.",
     "현지 통역 인력을 붙여 외국 부스 상담·통역을 함께 진행할 수 있습니다."),
]

# 파트너 스트립 블록 삭제
STRIP_RE = re.compile(r'\n    <div class="container partner-strip">.*?</div>\n(?=  </section>)', re.S)

# 미디어 3사 카드 → 패키지별 결과물 안내
MEDIA_OLD_RE = re.compile(r'        <div class="media-list">.*?\n        </div>\n(?=      </div>)', re.S)
MEDIA_NEW = '''        <div class="media-list">
          <p class="media-title">패키지별 결과물</p>
          <div class="media-card">
            <span class="media-logo">01</span>
            <div><strong>기본 · 사진과 명함</strong><p>방문한 부스 사진과 확보한 명함 원본을 그대로 전달합니다.</p></div>
          </div>
          <div class="media-card">
            <span class="media-logo ai">02</span>
            <div><strong>골드 · 업체별 보고서</strong><p>부스별 제품·담당자·상담 내용을 정리한 일반 보고서.</p></div>
          </div>
          <div class="media-card">
            <span class="media-logo bc">03</span>
            <div><strong>프리미엄 · 상담 리포트</strong><p>실제 상담 결과와 후속 대응 제안까지 담습니다.</p></div>
          </div>
          <p class="media-note">패키지별 샘플은 왼쪽 미리보기에서 확인하실 수 있습니다. 신청 고객의 현장 사진은 동의 없이 외부에 쓰지 않습니다.</p>
        </div>
'''

targets = []
for dirpath, dirnames, filenames in os.walk("."):
    dirnames[:] = [d for d in dirnames if d not in {".git", "work", "shots", "evidence"}]
    for fn in filenames:
        if fn.endswith((".html", ".js", ".xml", ".txt")):
            targets.append(os.path.join(dirpath, fn))

report = {}
for path in sorted(targets):
    if path.endswith("_tools/i18n/strings.txt"):
        continue
    text = open(path, encoding="utf-8").read()
    orig = text
    n = 0
    for old, new in PAIRS:
        c = text.count(old)
        if c:
            text = text.replace(old, new)
            n += c
    text, k = STRIP_RE.subn("", text)
    n += k
    if path == "./index.html":
        text, k = MEDIA_OLD_RE.subn(MEDIA_NEW, text)
        n += k
    if text != orig:
        open(path, "w", encoding="utf-8").write(text)
        report[path] = n

for p, n in report.items():
    print(p, n)
print("changed files:", len(report))
