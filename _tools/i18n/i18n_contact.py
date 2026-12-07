"""i18n_contact.py — 전화·카카오톡 문의 제거에 맞춰 4개 언어 사전(_tools/i18n/*.json) 갱신

- 바뀐 한국어 원문 키를 새 키/번역으로 치환 (이메일만 남김)
- '코디·통역 현황' 메뉴 항목 번역 추가
- 개인정보 안내·FAQ 블록 번역에서 카카오톡 문구를 이메일로 교체
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.join(ROOT, "_tools", "i18n"))

MAIL = "ecoceo32@gmail.com"

OLD_KAKAO_SUB = "평일 09:00–18:00 · pf.kakao.com/_xdlvvX"

# 새 한국어 키 → 언어별 번역
NEW = {
    "문의:": {
        "en": "Contact:", "zh": "咨询:", "ja": "お問い合わせ:", "vi": "Liên hệ:",
    },
    "이메일 문의": {
        "en": "Email us", "zh": "邮件咨询", "ja": "メールで問い合わせ", "vi": "Liên hệ qua email",
    },
    "서울시 서초구 강남대로 365, 1709호 (서초동, 도씨에빛1차) · 이메일": {
        "en": "365 Gangnam-daero, #1709, Seocho-gu, Seoul · Email",
        "zh": "首尔市瑞草区江南大路365号1709室 · 邮箱",
        "ja": "ソウル市瑞草区江南大路365 1709号 · メール",
        "vi": "365 Gangnam-daero, phòng 1709, quận Seocho, Seoul · Email",
    },
    "그날 오후, 주요 부스 사진과 현장 분위기를 이메일로 먼저 보냅니다.": {
        "en": "That afternoon we send key booth photos and floor notes by email.",
        "zh": "当天下午先通过邮件发送主要展位照片与现场情况。",
        "ja": "当日午後に主要ブースの写真と現場の様子をメールで先行送信します。",
        "vi": "Chiều hôm đó, chúng tôi gửi trước ảnh gian hàng chính và không khí hội trường qua email.",
    },
    "연락드려 희망 업체와 패키지를 확정합니다. 급한 일정은 이메일로 먼저 알려 주시면 서둘러 확인합니다.": {
        "en": "we will contact you to confirm booths and package. For urgent dates, email us first and we will check right away.",
        "zh": "我们会联系您确认企业与套餐。日程紧急时请先发邮件，我们会尽快确认。",
        "ja": "ご連絡し、希望企業とパッケージを確定します。急ぎの日程はメールで先にお知らせください。優先して確認します。",
        "vi": "liên hệ để chốt công ty và gói. Việc gấp, hãy gửi email trước để chúng tôi kiểm tra sớm.",
    },
    "개인정보 관련 문의는 이메일(ecoceo32@gmail.com)로 주십시오.": {
        "en": "For privacy inquiries, email us at ecoceo32@gmail.com.",
        "zh": "个人信息相关咨询请发送邮件至 ecoceo32@gmail.com。",
        "ja": "個人情報に関するお問い合わせはメール（ecoceo32@gmail.com）へ。",
        "vi": "Mọi thắc mắc về thông tin cá nhân xin gửi email tới ecoceo32@gmail.com.",
    },
    "급한 일정은 이메일로 먼저 알려 주십시오.": {
        "en": "For urgent dates, email us first.",
        "zh": "日程紧急时请先发邮件。",
        "ja": "急ぎの日程はメールで先にお知らせください。",
        "vi": "Việc gấp, hãy gửi email trước.",
    },
    "이메일로 문의하기": {
        "en": "Email us", "zh": "发送邮件咨询", "ja": "メールで問い合わせる", "vi": "Gửi email",
    },
    "전송이 지연되고 있습니다. 이 화면이 그대로이면 아래 이메일로도 보내 주세요.": {
        "en": "Sending is delayed. If this screen stays, please also send by email below.",
        "zh": "发送延迟。若页面停在此处，请通过下方邮件发送。",
        "ja": "送信が遅れています。画面が変わらない場合は下のメールでもお送りください。",
        "vi": "Gửi đang chậm. Nếu màn hình không đổi, hãy gửi qua email bên dưới.",
    },
    "전송이 확인되지 않았습니다. 다시 한 번 눌러 주세요. 계속 안 되면 아래 이메일로 보내 주세요.": {
        "en": "We could not confirm sending. Please press once more; if it persists, use email below.",
        "zh": "未确认发送成功，请再按一次；若仍不行，请用下方邮件。",
        "ja": "送信を確認できませんでした。もう一度押してください。続く場合は下のメールをご利用ください。",
        "vi": "Chưa xác nhận gửi. Hãy nhấn lại; nếu vẫn lỗi, dùng email bên dưới.",
    },
}

MENU_KEY = "코디·통역 현황"
MENU = {
    "en": "Coordinators", "zh": "协调人员", "ja": "コーディネーター", "vi": "Nhân sự",
}

# 옛 키 → 새 키
KEYMAP = {
    "카카오톡 상담": "이메일 문의",
    "카카오톡 문의": "이메일 문의",
    "서울시 서초구 강남대로 365, 1709호 (서초동, 도씨에빛1차) · 대표전화":
        "서울시 서초구 강남대로 365, 1709호 (서초동, 도씨에빛1차) · 이메일",
    "그날 오후, 주요 부스 사진과 현장 분위기를 카카오톡·이메일로 먼저 보냅니다.":
        "그날 오후, 주요 부스 사진과 현장 분위기를 이메일로 먼저 보냅니다.",
    "연락드려 희망 업체와 패키지를 확정합니다. 급한 일정은 카카오톡 상담이 빠릅니다.":
        "연락드려 희망 업체와 패키지를 확정합니다. 급한 일정은 이메일로 먼저 알려 주시면 서둘러 확인합니다.",
    "개인정보 관련 문의는 카카오톡 상담 채널(pf.kakao.com/_xdlvvX)로 주십시오.":
        "개인정보 관련 문의는 이메일(ecoceo32@gmail.com)로 주십시오.",
    "급한 일정은 카카오톡 문의가 빠릅니다.": "급한 일정은 이메일로 먼저 알려 주십시오.",
    "급한 일정은 카카오톡 상담이 빠릅니다.": "급한 일정은 이메일로 먼저 알려 주십시오.",
    "카카오톡으로 문의하기": "이메일로 문의하기",
    "카카오톡으로 상담하기": "이메일로 문의하기",
    "전송이 지연되고 있습니다. 이 화면이 그대로이면 아래 카카오톡 상담이나 이메일로도 보내 주세요.":
        "전송이 지연되고 있습니다. 이 화면이 그대로이면 아래 이메일로도 보내 주세요.",
    "전송이 확인되지 않았습니다. 다시 한 번 눌러 주세요. 계속 안 되면 아래 카카오톡 상담이나 이메일로 보내 주세요.":
        "전송이 확인되지 않았습니다. 다시 한 번 눌러 주세요. 계속 안 되면 아래 이메일로 보내 주세요.",
}

BLOCK_SUBS = {
    "en": [("by KakaoTalk or email", "by email"),
           ("contact us on KakaoTalk (pf.kakao.com/_xdlvvX)", f"email us at {MAIL}")],
    "zh": [("KakaoTalk 或邮件", "邮件"),
           ("请通过 KakaoTalk（pf.kakao.com/_xdlvvX）", f"请发送邮件至 {MAIL}")],
    "ja": [("カカオトークかメール", "メール"),
           ("はカカオトーク（pf.kakao.com/_xdlvvX）へ", f"はメール（{MAIL}）へ")],
    "vi": [("KakaoTalk hoặc email", "email"),
           ("xin liên hệ KakaoTalk (pf.kakao.com/_xdlvvX)", f"xin gửi email tới {MAIL}")],
}

for lang in ["en", "zh", "ja", "vi"]:
    path = f"{lang}.json"
    data = json.load(open(path, encoding="utf-8"))
    text = data["text"]

    out = {}
    for k, v in text.items():
        if k == OLD_KAKAO_SUB:
            continue  # 카카오 안내문은 더 이상 쓰지 않음
        new_key = KEYMAP.get(k, k)
        if new_key in out:
            continue
        if new_key in NEW:
            out[new_key] = NEW[new_key][lang]
        else:
            out[new_key] = v
        if k == "코디·통역 지원" or new_key == "코디·통역 지원":
            out[MENU_KEY] = MENU[lang]
    if MENU_KEY not in out:
        raise SystemExit(f"{lang}: 메뉴 키 삽입 실패")

    blocks = {}
    for k, v in data["block"].items():
        if isinstance(v, dict):
            blocks[k] = {lk: lv for lk, lv in v.items()}
            continue
        for old, new in BLOCK_SUBS[lang]:
            v = v.replace(old, new)
        blocks[k] = v

    data["text"] = out
    data["block"] = blocks
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(lang, "text keys:", len(out), "| 코디·통역 현황:", out[MENU_KEY])
