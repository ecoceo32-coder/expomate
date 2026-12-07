"""i18n_partners.py — 미디어 파트너·상호 제거에 맞춰 4개 언어 사전 갱신 (2026-12-08)"""
import glob
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.join(ROOT, "_tools", "i18n"))
LANGS = ["en", "zh", "ja", "vi"]

BANNED_IN_KEY = ["미디어 파트너", "미디어 3사", "통역 협력", "글로벌번역",
                 "CEO투데이", "AI투데이", "블록체인투데이"]

RENAME = {
    "위 패키지 기준에 항공·숙박·입장료 실비를 더해 별도 견적을 냅니다. 글로벌번역 통역 네트워크로 외국 부스 상담도 가능합니다.": (
        "위 패키지 기준에 항공·숙박·입장료 실비를 더해 별도 견적을 냅니다. 현지 통역 인력을 붙여 외국 부스 상담도 가능합니다.",
        {"en": "We quote the package plus actual airfare, lodging and admission. Interpretation at foreign booths is available with local interpreters.",
         "zh": "在上述套餐基础上加机票、住宿、门票实费另行报价。可安排当地翻译进行外国展位洽谈。",
         "ja": "上記パッケージに航空券・宿泊・入場料の実費を加えて別途見積もります。現地通訳を付けて外国ブースの商談も可能です。",
         "vi": "Chúng tôi báo giá riêng bằng giá gói cộng vé máy bay, khách sạn và vé vào cửa thực tế. Có thể bố trí phiên dịch địa phương cho gian hàng nước ngoài."}),
    "해외 전시회는 위 패키지 기준에 항공·숙박·입장료 실비를 더해 별도 견적을 냅니다. 글로벌번역 통역 네트워크로 외국 부스 상담도 가능합니다.": (
        "해외 전시회는 위 패키지 기준에 항공·숙박·입장료 실비를 더해 별도 견적을 냅니다. 현지 통역 인력을 붙여 외국 부스 상담도 가능합니다.",
        {"en": "For overseas shows we add actual airfare, hotel and admission costs to the package above and quote separately. Interpretation for foreign booths is available with local interpreters.",
         "zh": "海外展会是在上述套餐基准上加上机票、住宿、门票实费后单独报价。可安排当地翻译进行外语展位洽谈。",
         "ja": "海外展示会は上記パッケージ基準に航空券・宿泊・入場料の実費を加えて別途見積もります。現地通訳を付けて外国ブースの商談も可能です。",
         "vi": "Triển lãm nước ngoài được tính thêm chi phí thực tế vé máy bay, khách sạn, vé vào cửa vào gói trên và báo giá riêng. Có thể bố trí phiên dịch địa phương cho gian hàng nước ngoài."}),
    "라스베이거스. 해외 별도 견적, 글로벌번역 통역 가능.": (
        "라스베이거스. 해외 별도 견적, 현지 통역 가능.",
        {"en": "Las Vegas. Separate quote; local interpretation available.",
         "zh": "拉斯维加斯。海外另行报价，可安排当地翻译。",
         "ja": "ラスベガス。海外は別途見積、現地通訳手配可。",
         "vi": "Las Vegas. Báo giá riêng; có thể bố trí phiên dịch địa phương."}),
    "해외는 KOTRA가 있지만 국내 전시회를 전문으로 대신 도는 서비스는 없었습니다. 엑스포메이트는 코엑스·킨텍스에서 시작해, 미디어 3사와 통역 네트워크를 등에 업고 움직입니다.": (
        "해외는 KOTRA가 있지만 국내 전시회를 전문으로 대신 도는 서비스는 없었습니다. 엑스포메이트는 코엑스·킨텍스에서 시작해, 현장을 직접 뛰는 코디·통역 인력과 함께 움직입니다.",
        {"en": "KOTRA covers overseas shows, but no service specialized in walking Korean exhibitions for you. ExpoMate starts at COEX and KINTEX, working with coordinators and interpreters who run the floor themselves.",
         "zh": "海外有 KOTRA，但还没有专门代为参观国内展会的服务。ExpoMate 从 COEX、KINTEX 开始，与亲自跑现场的协调·翻译人员一起工作。",
         "ja": "海外にはKOTRAがありますが、国内展示会を専門に代わりに回るサービスはありませんでした。ExpoMateはCOEX・KINTEXから始め、現場を自ら走るコーディネーター・通訳人材と共に動きます。",
         "vi": "Ở nước ngoài đã có KOTRA, nhưng chưa có dịch vụ chuyên tham quan triển lãm trong nước thay bạn. ExpoMate bắt đầu từ COEX và KINTEX, cùng làm việc với đội ngũ điều phối và phiên dịch trực tiếp tại hiện trường."}),
    "언론사 기반": ("현장 기록",
                {"en": "Site records", "zh": "现场记录", "ja": "現場記録", "vi": "Ghi chép hiện trường"}),
    "미디어 3사가 함께 만드는 현장 기록.": ("사진·명함·보고서를 한 번에 정리합니다.",
                                    {"en": "Photos, business cards and a report, organized in one go.",
                                     "zh": "照片、名片与报告一次整理。",
                                     "ja": "写真・名刺・報告書を一度に整理します。",
                                     "vi": "Ảnh, danh thiếp và báo cáo được tổng hợp một lần."}),
    "통역 네트워크": ("통역 지원",
                 {"en": "Interpretation support", "zh": "翻译支持",
                  "ja": "通訳サポート", "vi": "Hỗ trợ phiên dịch"}),
    "글로벌번역과 함께 해외·외국 부스까지.": ("해외 전시회는 현지 통역과 함께 상담합니다.",
                                    {"en": "Overseas shows are covered together with local interpreters.",
                                     "zh": "海外展会由当地翻译陪同洽谈。",
                                     "ja": "海外展示会は現地通訳と共に商談します。",
                                     "vi": "Triển lãm nước ngoài được tư vấn cùng phiên dịch địa phương."}),
    "미디어 3사 현장 리포트": ("패키지별 결과물",
                          {"en": "Deliverables by package", "zh": "各套餐成果物",
                           "ja": "パッケージ別の成果物", "vi": "Kết quả theo gói"}),
    "현장 리포트는 전시회 기간 중 각 매체에 게재됩니다. 신청 고객의 현장 사진은 동의 없이 기사에 쓰지 않습니다.": (
        "패키지별 샘플은 왼쪽 미리보기에서 확인하실 수 있습니다. 신청 고객의 현장 사진은 동의 없이 외부에 쓰지 않습니다.",
        {"en": "See the sample for each package in the preview on the left. Client site photos are never used outside without consent.",
         "zh": "各套餐的样品可在左侧预览中查看。未经同意，不会将客户的现场照片用于对外用途。",
         "ja": "パッケージ別のサンプルは左のプレビューでご確認いただけます。お客様の現場写真は同意なく外部に使用しません。",
         "vi": "Xem mẫu từng gói ở phần xem trước bên trái. Ảnh hiện trường của khách không dùng ra bên ngoài khi chưa có sự đồng ý."}),
}

ADD = {
    "현장 사진": {"en": "Site photos", "zh": "现场照片", "ja": "現場写真", "vi": "Ảnh hiện trường"},
    "명함·보고서": {"en": "Cards & reports", "zh": "名片与报告", "ja": "名刺・報告書", "vi": "Danh thiếp & báo cáo"},
    "기본 · 사진과 명함": {"en": "Basic · Photos and cards", "zh": "基础 · 照片与名片",
                     "ja": "基本 · 写真と名刺", "vi": "Cơ bản · Ảnh và danh thiếp"},
    "방문한 부스 사진과 확보한 명함 원본을 그대로 전달합니다.": {
        "en": "Booth photos from the visit and the original business cards, handed over as they are.",
        "zh": "直接转交访问展位的照片与获取的名片原件。",
        "ja": "訪問したブースの写真と確保した名刺の原本をそのままお渡しします。",
        "vi": "Giao nguyên ảnh gian hàng đã thăm và danh thiếp gốc thu được."},
    "골드 · 업체별 보고서": {"en": "Gold · Per-company report", "zh": "黄金 · 分企业报告",
                      "ja": "ゴールド · 企業別報告書", "vi": "Vàng · Báo cáo từng công ty"},
    "부스별 제품·담당자·상담 내용을 정리한 일반 보고서.": {
        "en": "A general report covering products, contacts and conversations, booth by booth.",
        "zh": "按展位整理产品、负责人与洽谈内容的常规报告。",
        "ja": "ブース別に製品・担当者・商談内容を整理した一般報告書。",
        "vi": "Báo cáo thường quy tổng hợp sản phẩm, người phụ trách và nội dung trao đổi theo từng gian hàng."},
    "프리미엄 · 상담 리포트": {"en": "Premium · Consultation report", "zh": "高级 · 洽谈报告",
                        "ja": "プレミアム · 商談レポート", "vi": "Cao cấp · Báo cáo tư vấn"},
    "실제 상담 결과와 후속 대응 제안까지 담습니다.": {
        "en": "Includes the actual meeting results and follow-up suggestions.",
        "zh": "包含实际洽谈结果与后续应对建议。",
        "ja": "実際の商談結果とフォローアップ提案まで含みます。",
        "vi": "Bao gồm kết quả tư vấn thực tế và đề xuất theo dõi tiếp."},
}

FAQ5 = {
    "en": "<p>Yes. Overseas shows are quoted as the domestic package plus <strong>actual airfare, lodging and admission</strong>. We can attach local interpreters so foreign-booth consultations run smoothly.</p>",
    "zh": "<p>可以。海外展会在国内套餐基础上加<strong>机票、住宿、门票实费</strong>另行报价。可安排当地翻译，让外国展位洽谈顺利进行。</p>",
    "ja": "<p>可能です。海外展示会は国内パッケージ基準に<strong>航空券・宿泊・入場料の実費</strong>を加えて別途見積もります。現地通訳を付けて外国ブースの商談も行えます。</p>",
    "vi": "<p>Được. Triển lãm nước ngoài được báo giá bằng gói trong nước cộng <strong>vé máy bay, khách sạn và vé vào</strong> thực tế. Có thể bố trí phiên dịch địa phương để tư vấn tại gian hàng nước ngoài.</p>",
}

ADD.update({"패키지별 결과물": {"en": "Deliverables by package", "zh": "各套餐成果物", "ja": "パッケージ別の成果物", "vi": "Kết quả theo gói"}, "사진·명함·보고서를 한 번에 정리합니다.": {"en": "Photos, business cards and a report, organized in one go.", "zh": "照片、名片与报告一次整理。", "ja": "写真・名刺・報告書を一度に整理します。", "vi": "Ảnh, danh thiếp và báo cáo được tổng hợp một lần."}, "해외 전시회는 현지 통역과 함께 상담합니다.": {"en": "Overseas shows are covered together with local interpreters.", "zh": "海外展会由当地翻译陪同洽谈。", "ja": "海外展示会は現地通訳と共に商談します。", "vi": "Triển lãm nước ngoài được tư vấn cùng phiên dịch địa phương."}, "해외는 KOTRA가 있지만 국내 전시회를 전문으로 대신 도는 서비스는 없었습니다. 엑스포메이트는 코엑스·킨텍스에서 시작해, 현장을 직접 뛰는 코디·통역 인력과 함께 움직입니다.": {"en": "KOTRA covers overseas shows, but no service specialized in walking Korean exhibitions for you. ExpoMate starts at COEX and KINTEX, working with coordinators and interpreters who run the floor themselves.", "zh": "海外有 KOTRA，但还没有专门代为参观国内展会的服务。ExpoMate 从 COEX、KINTEX 开始，与亲自跑现场的协调·翻译人员一起工作。", "ja": "海外にはKOTRAがありますが、国内展示会を専門に代わりに回るサービスはありませんでした。ExpoMateはCOEX・KINTEXから始め、現場を自ら走るコーディネーター・通訳人材と共に動きます。", "vi": "Ở nước ngoài đã có KOTRA, nhưng chưa có dịch vụ chuyên tham quan triển lãm trong nước thay bạn. ExpoMate bắt đầu từ COEX và KINTEX, cùng làm việc với đội ngũ điều phối và phiên dịch trực tiếp tại hiện trường."}})

for lang in LANGS:
    path = f"{lang}.json"
    data = json.load(open(path, encoding="utf-8"))
    text = data["text"]

    out = {}
    for k, v in text.items():
        if k in RENAME:
            new_key, vals = RENAME[k]
            if new_key not in out:
                out[new_key] = vals[lang]
            continue
        if any(b in k for b in BANNED_IN_KEY):
            continue
        out[k] = v
    for k, vals in ADD.items():
        if k not in out:
            out[k] = vals[lang]

    data["text"] = out
    if "home.faq5" in data["block"]:
        data["block"]["home.faq5"] = FAQ5[lang]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(lang, "text keys:", len(out))
