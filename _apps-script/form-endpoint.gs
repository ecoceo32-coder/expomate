/**
 * 홈페이지 공통 접수 웹앱 (엑스포메이트, 메디지오 등 여러 사이트 공용)
 *
 * POST 파라미터
 *   siteName      사이트 이름            (예: 엑스포메이트)
 *   subjectPrefix 메일 제목 머리말        (예: [엑스포메이트])
 *   title         관리자 메일 제목 뒷부분 (기본: 신청이 접수되었습니다)
 *   replyMessage  신청자 확인 메일 인사말
 *   adminEmail    관리자 주소 (기본 ecoceo32@gmail.com)
 *   email         신청자 이메일 (확인 메일 수신)
 *   그 밖의 모든 항목은 표로 정리해 두 메일에 함께 담긴다.
 *
 * 응답: {"ok":true,"sent":true}
 */
var DEFAULT_ADMIN = 'ecoceo32@gmail.com';
var CONTROL = { siteName: 1, subjectPrefix: 1, title: 1, replyMessage: 1, adminEmail: 1, _honey: 1 };

function doPost(e) {
  try {
    var p = params_(e);
    var site = p.siteName || '엑스포메이트';
    var prefix = p.subjectPrefix || '[' + site + ']';
    var admin = p.adminEmail || DEFAULT_ADMIN;
    var title = p.title || '신청이 접수되었습니다';
    var applicant = String(p.email || p['이메일'] || '').trim();
    var subject = prefix + ' ' + title;
    var rows = rows_(p);

    // 1) 관리자 알림 메일
    MailApp.sendEmail({
      to: admin,
      subject: subject,
      name: site,
      replyTo: applicant || admin,
      htmlBody: wrap_(site,
        '<p style="margin:0 0 12px">홈페이지에서 새 신청이 접수되었습니다.</p>' +
        table_(rows) +
        '<p style="color:#6b7280;font-size:12px;margin:16px 0 0">' + esc_(site) + ' · ' + stamp_() + '</p>')
    });

    // 2) 신청자 확인 메일
    if (applicant && applicant.indexOf('@') > 0) {
      var intro = p.replyMessage || ('안녕하세요, ' + site + ' 담당자입니다.<br>보내주신 신청서가 정상 접수되었습니다.');
      MailApp.sendEmail({
        to: applicant,
        subject: subject,
        name: site,
        replyTo: admin,
        htmlBody: wrap_(site,
          '<p style="margin:0 0 12px">' + intro + '</p>' +
          '<p style="margin:0 0 16px">영업일 기준 1일 이내에 담당자가 확인 후 연락드리겠습니다.</p>' +
          table_(rows) +
          '<p style="color:#6b7280;font-size:12px;margin:16px 0 0">본 메일은 발신 전용입니다. 문의는 이 메일에 회신해 주세요.</p>')
      });
    }
    return json_({ ok: true, sent: true, site: site });
  } catch (err) {
    return json_({ ok: false, error: String(err) });
  }
}

function doGet() {
  return json_({ ok: true, service: 'form-endpoint' });
}

function params_(e) {
  var out = {};
  if (e && e.parameter) {
    for (var k in e.parameter) out[k] = e.parameter[k];
  }
  var c = e && e.postData && e.postData.contents;
  if (c && c.charAt(0) === '{') {
    try {
      var j = JSON.parse(c);
      for (var k2 in j) out[k2] = j[k2];
    } catch (err) {}
  }
  return out;
}

function rows_(p) {
  var rows = [];
  for (var k in p) {
    if (CONTROL[k]) continue;
    var v = p[k];
    if (v === '' || v === null || v === undefined) continue;
    rows.push([k, String(v)]);
  }
  return rows;
}

function table_(rows) {
  var h = '<table style="border-collapse:collapse;width:100%;font-family:sans-serif;font-size:14px">';
  for (var i = 0; i < rows.length; i++) {
    h += '<tr><th style="text-align:left;padding:8px;border-bottom:1px solid #e5e7eb;background:#f8fafc;width:30%">' +
      esc_(rows[i][0]) + '</th><td style="padding:8px;border-bottom:1px solid #e5e7eb">' + esc_(rows[i][1]) + '</td></tr>';
  }
  return h + '</table>';
}

function wrap_(site, body) {
  return '<div style="max-width:640px;margin:0 auto;padding:24px;font-family:sans-serif;color:#111827">' +
    '<h2 style="color:#1d4ed8;font-size:18px;margin:0 0 16px">' + esc_(site) + '</h2>' +
    body + '</div>';
}

function stamp_() {
  return Utilities.formatDate(new Date(), 'Asia/Seoul', 'yyyy-MM-dd HH:mm');
}

function esc_(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function json_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
