/**
 * =====================================================================================
 *  AR Live Sync — استقبال جلسات AR Session Tracker لحظياً في Google Sheet + لوحة متابعة مباشرة
 *  Designed & Developed by Ahmed Rabie · Intellectual Property © Ahmed Rabie
 * -------------------------------------------------------------------------------------
 *  الفكرة:
 *   • الأخصائي يحفظ الجلسة على موبايله أولاً (زي ما هو)، والتطبيق يبعتها هنا تلقائياً.
 *   • doPost: يستقبل الجلسات ويكتبها في الشيت بدون تكرار (معرف الجلسة + رقم الإصدار rev):
 *       جديدة ← صف جديد · إصدار أحدث ← تحديث نفس الصف · نفس الإصدار أو أقدم ← بدون تغيير.
 *     ويرجّع للجهاز «إيصال استلام» لكل جلسة؛ الجهاز ما بيعتبرهاش وصلت غير بالإيصال.
 *   • تنبيهات فورية بالبريد: غياب/اعتذار، «أحتاج رأي المشرف»، ضعف استجابة في جلسات متتالية.
 *   • ملخص يومي بالبريد + لوحة متابعة لحظية (doGet ?view=live&k=...) للمركزين.
 *  الأمان:
 *   • كل أخصائي له «كود ربط» سري بيتولد من قائمة AR في الشيت (والسكربت بيحتفظ ببصمته فقط).
 *   • لوحة المتابعة لها مفتاح منفصل. والبيانات بتتكتب كنص حرفي (مفيش أي صيغة بتتنفذ من بيانات الأجهزة).
 *  التشغيل: راجع دليل LIVE-SYNC-SETUP (الإعداد مرة واحدة ~ 10 دقائق).
 *  (C3 — نسخة تطوير، مش منشورة) «بصمة النسخة» = رقم الإصدار + «آخر تعديل (الجهاز)» (العمود موجود من 1.0.0):
 *   • كل إيصال بيقول كمان هل النسخة اللي في الشيت هي نسخة الجهاز بالظبط: match = true / false / null (مش عارف)،
 *     ومعاه stored = {rev, upd, at, mine} للنسخة المحفوظة (mine للصياغة بس — مش لتحديد الملكية).
 *   • الـping ممكن يسأل عن جلسات اتسلّمت قبل كده (verify ≤ 50) والرد checks — قراية بس، مفيش أي كتابة.
 *   • مفيش عمود جديد، ومفيش تغيير في حالات الإيصال ولا في مين يكسب (الإصدار الأعلى بس هو اللي بيكتب).
 * =====================================================================================
 */

var ARLS = { name: "AR Live Sync", version: "1.1.0-c3-dev", build: "AR-LS-2026-v1.1-c3-dev", updated: "2026-12-16",
  format: "ar.session-sync", formatVersion: 1, syncApi: 2,
  sig: "Designed & Developed by Ahmed Rabie", ip: "Intellectual Property © Ahmed Rabie" };

/* ---------------------------------------------------------------- الشيتات والأعمدة */
var SH = { SESS: "الجلسات", ACT: "الأنشطة", KIDS: "الأطفال", ALERTS: "التنبيهات", DEV: "الأجهزة", TODAY: "لوحة اليوم", SET: "الإعدادات", LOG: "السجل" };
/* t: "s" نص حرفي · "n" رقم — w: عرض العمود */
var COLS = {};
COLS[SH.SESS] = [
  ["id", "معرف الجلسة", "s", 120], ["rev", "الإصدار", "n", 60], ["status", "الحالة", "s", 70], ["center", "المركز", "s", 110],
  ["centerId", "رمز المركز", "s", 80], ["specialist", "الأخصائي", "s", 120], ["childCode", "رمز الطفل", "s", 90], ["childName", "اسم الطفل", "s", 150],
  ["date", "التاريخ", "s", 90], ["time", "الوقت", "s", 55], ["duration", "المدة (د)", "n", 60], ["attendance", "الحضور", "s", 65],
  ["phase", "المرحلة", "s", 150], ["nActs", "عدد الأنشطة", "n", 60], ["r3", "✓", "n", 40], ["r2", "○", "n", 40], ["r1", "✗", "n", 40], ["r0", "⊘", "n", 40],
  ["rNone", "بدون تقييم", "n", 60], ["avg", "المتوسط ٪", "n", 70], ["flag", "طلب رأي المشرف", "s", 90], ["notes", "ملاحظة الجلسة", "s", 260],
  ["acts", "الأنشطة والاستجابة", "s", 320], ["behavior", "السلوك", "s", 180], ["difficulties", "الصعوبات", "s", 180], ["next", "المطلوب للجلسة القادمة", "s", 180],
  ["source", "المصدر", "s", 80], ["updatedAt", "آخر تعديل (الجهاز)", "s", 130], ["arrivedAt", "وصلت في", "s", 130], ["device", "الجهاز", "s", 95],
  ["appVersion", "إصدار التطبيق", "s", 70], ["childId", "معرف الطفل", "s", 200], ["perWeek", "جلسات أسبوعياً (الخطة)", "n", 80], ["domain", "التخصص", "s", 90],
  ["deleteDigest", "بصمة طلب الحذف", "s", 130], ["deleteSeal", "بصمة الصف المحذوف", "s", 130],
  ["contentKey","بصمة المحتوى","s",120], ["version","شاهد المراجعة","s",120]
];
COLS[SH.ACT] = [
  ["sid", "معرف الجلسة", "s", 120], ["rev", "الإصدار", "n", 55], ["current", "حالي", "s", 45], ["center", "المركز", "s", 100], ["specialist", "الأخصائي", "s", 110],
  ["childCode", "رمز الطفل", "s", 85], ["childName", "اسم الطفل", "s", 140], ["date", "التاريخ", "s", 90], ["phase", "المرحلة", "s", 140], ["n", "م", "n", 35],
  ["ref", "رقم النشاط", "s", 60], ["title", "النشاط", "s", 320], ["response", "الاستجابة", "s", 110], ["score", "الدرجة ٪", "n", 60], ["assist", "المساعدة", "s", 100], ["note", "ملاحظة", "s", 200]
];
COLS[SH.KIDS] = [
  ["childId", "معرف الطفل", "s", 200], ["childCode", "رمز الطفل", "s", 85], ["childName", "اسم الطفل", "s", 150], ["center", "المركز", "s", 100], ["specialist", "الأخصائي", "s", 110],
  ["phase", "المرحلة الحالية", "s", 150], ["perWeek", "جلسات أسبوعياً (الخطة)", "n", 80], ["total", "عدد الجلسات", "n", 70], ["present", "حضور", "n", 55], ["absent", "غياب/اعتذار", "n", 70],
  ["last", "آخر جلسة", "s", 90], ["lastAvg", "آخر متوسط ٪", "n", 70], ["avg5", "متوسط آخر 5 ٪", "n", 80], ["trend", "الاتجاه", "s", 60], ["week", "جلسات آخر 7 أيام", "n", 80], ["updated", "تحديث", "s", 130]
];
COLS[SH.ALERTS] = [
  ["at", "الوقت", "s", 130], ["type", "النوع", "s", 140], ["center", "المركز", "s", 100], ["specialist", "الأخصائي", "s", 110], ["child", "الطفل", "s", 150],
  ["details", "التفاصيل", "s", 320], ["sid", "معرف الجلسة", "s", 120], ["mail", "البريد", "s", 70], ["state", "الحالة", "s", 90], ["key", "المفتاح", "s", 160], ["childId", "معرف الطفل", "s", 180]
];
COLS[SH.DEV] = [
  ["device", "الجهاز", "s", 100], ["specialist", "الأخصائي", "s", 120], ["center", "المركز", "s", 100], ["lastSeen", "آخر اتصال", "s", 130], ["appVersion", "إصدار التطبيق", "s", 70],
  ["today", "جلسات اليوم (الجهاز)", "n", 80], ["pending", "تنتظر الإرسال", "n", 70], ["lastBackup", "آخر نسخة خارجية", "s", 130], ["children", "عدد الأطفال", "n", 65],
  ["installed", "مثبّت", "s", 50], ["persisted", "تخزين دائم", "s", 60], ["pairing", "كود الربط", "s", 80]
];
COLS[SH.LOG] = [["at", "الوقت", "s", 130], ["device", "الجهاز", "s", 95], ["specialist", "الأخصائي", "s", 110], ["kind", "النوع", "s", 70], ["count", "العدد", "n", 50], ["result", "النتيجة", "s", 220], ["ms", "المدة (ms)", "n", 70]];

var SETTINGS = [
  ["emails", "بريد التنبيهات", "", "أكتر من بريد؟ افصل بينهم بفاصلة (,)"],
  ["mailOn", "إرسال التنبيهات بالبريد", "نعم", "نعم / لا"],
  ["alertAbsence", "تنبيه الغياب والاعتذار", "نعم", "نعم / لا"],
  ["alertFlag", "تنبيه «أحتاج رأي المشرف»", "نعم", "نعم / لا"],
  ["alertWeak", "تنبيه ضعف الاستجابة المتكرر", "نعم", "نعم / لا"],
  ["weakPct", "حد ضعف الاستجابة ٪", 40, "متوسط الجلسة أقل من الرقم ده يعتبر ضعيف"],
  ["weakCount", "عدد الجلسات المتتالية", 3, "كام جلسة ضعيفة ورا بعض قبل التنبيه"],
  ["digestHour", "ساعة الملخص اليومي", 21, "من 0 إلى 23 بتوقيت القاهرة"],
  ["execUrl", "رابط الويب آب (/exec)", "", "بعد النشر: انسخ Web app URL وحطه هنا"],
  ["app2Url", "رابط تطبيق الأخصائي (اختياري)", "", "لو AR Session Tracker منشور على https: بيعمل رابط وQR للربط بلمسة"]
];

/* ---------------------------------------------------------------- أدوات عامة */
var __tz = "";
/* المنطقة الزمنية: منطقة الشيت (الإعداد الأولي بيضبطها على القاهرة) — مش محتاجين تعديل ملف المانيفست */
function tz_() { if (__tz) return __tz; try { __tz = ss_().getSpreadsheetTimeZone(); } catch (e) { } if (!__tz) { try { __tz = Session.getScriptTimeZone(); } catch (e2) { } } return __tz || (__tz = "Africa/Cairo"); }
function fmt_(d, f) { return Utilities.formatDate(d || new Date(), tz_(), f || "yyyy-MM-dd HH:mm:ss"); }
function today_() { return fmt_(new Date(), "yyyy-MM-dd"); }
function dayShift_(ymd, k) { var p = String(ymd).split("-"); var d = new Date(+p[0], +p[1] - 1, +p[2] + k, 12); return fmt_(d, "yyyy-MM-dd"); }
function str_(v, n) { v = v == null ? "" : String(v); v = v.replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, ""); return n ? v.slice(0, n) : v; }
function int_(v, d, lo, hi) { var x = parseInt(v, 10); if (isNaN(x)) return d; if (lo != null) x = Math.max(lo, x); if (hi != null) x = Math.min(hi, x); return x; }
function yes_(v) { v = String(v == null ? "" : v).trim().toLowerCase(); return v === "نعم" || v === "yes" || v === "true" || v === "1" || v === "y"; }
function hex_(bytes) { return bytes.map(function (b) { var x = (b < 0 ? b + 256 : b).toString(16); return x.length < 2 ? "0" + x : x; }).join(""); }
function sha_(s) { return hex_(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, String(s), Utilities.Charset.UTF_8)); }
function rand_(n) { var s = ""; while (s.length < n) s += Utilities.getUuid().replace(/-/g, ""); return s.slice(0, n); }
function esc_(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
function json_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
function props_() { return PropertiesService.getScriptProperties(); }
function ss_() { return SpreadsheetApp.getActiveSpreadsheet(); }

/* ---------------------------------------------------------------- الشيتات */
function ensureCols_(sh, n) { var mc = sh.getMaxColumns(); if (mc < n) sh.insertColumnsAfter(mc, n - mc); }
function ensureRows_(sh, last) { var mr = sh.getMaxRows(); if (mr < last) sh.insertRowsAfter(mr, Math.max(last - mr, 300)); }
/* قيمة نصية من الجهاز في خلية مش «نص عادي»: أي بداية ممكن تتفهم كصيغة بتتحيّد */
function safeText_(v) { return typeof v === "string" && /^[=+\-@]/.test(v) ? "'" + v : v; }
function sheet_(name) {
  var ss = ss_(), sh = ss.getSheetByName(name);
  if (!sh) { sh = ss.insertSheet(name); }
  var defs = COLS[name];
  if (defs) {
    ensureCols_(sh, defs.length);
    var head = sh.getLastColumn() ? sh.getRange(1, 1, 1, Math.max(sh.getLastColumn(), defs.length)).getValues()[0] : [];
    var missing = defs.some(function (d, i) { return head.indexOf(d[1]) < 0; });
    if (missing) {
      if (!sh.getLastRow()) {
        sh.getRange(1, 1, 1, defs.length).setValues([defs.map(function (d) { return d[1]; })]);
      } else { /* إصلاح: أعمدة ناقصة تتضاف في الآخر — البيانات الموجودة ما بتتحركش */
        var lc = sh.getLastColumn(); var add = defs.filter(function (d) { return head.indexOf(d[1]) < 0; });
        ensureCols_(sh, lc + add.length);
        sh.getRange(1, lc + 1, 1, add.length).setValues([add.map(function (d) { return d[1]; })]);
      }
      styleSheet_(sh, defs);
    }
  }
  return sh;
}
function styleSheet_(sh, defs) {
  try {
    sh.setRightToLeft(true); sh.setFrozenRows(1);
    var hr = sh.getRange(1, 1, 1, sh.getLastColumn());
    hr.setFontWeight("bold").setBackground("#0B2D6B").setFontColor("#FFFFFF").setHorizontalAlignment("center").setWrap(true);
    var map = headMap_(sh);
    defs.forEach(function (d) {
      var c = map[d[1]]; if (!c) return;
      sh.setColumnWidth(c, d[3] || 100);
      /* الأعمدة النصية «نص عادي» — أي قيمة بتتكتب حرفياً (مفيش تحويل لتاريخ ولا تنفيذ صيغ) */
      sh.getRange(1, c, sh.getMaxRows(), 1).setNumberFormat(d[2] === "n" ? "0" : "@");
    });
  } catch (e) { console.warn("styleSheet_", e); }
}
/* رقم كل عمود حسب عنوانه (لو حد رتّب الأعمدة يدوياً، السكربت يفضل شغال) */
var __hm = {};
function headMap_(sh) {
  var n = sh.getName(); if (__hm[n] && __hm[n].lc === sh.getLastColumn()) return __hm[n].m;
  var lc = sh.getLastColumn(), m = {};
  if (lc) sh.getRange(1, 1, 1, lc).getValues()[0].forEach(function (h, i) { if (h !== "" && !m[h]) m[h] = i + 1; });
  __hm[n] = { lc: lc, m: m }; return m;
}
function keyMap_(name) {
  var sh = sheet_(name), hm = headMap_(sh), km = {};
  COLS[name].forEach(function (d) { km[d[0]] = hm[d[1]]; });
  return { sh: sh, km: km, width: sh.getLastColumn() };
}
/* صف من كائن حسب ترتيب الأعمدة الفعلي في الشيت */
function rowOf_(K, o, base) {
  var r = base ? base.slice() : []; for (var i = r.length; i < K.width; i++) r.push("");
  Object.keys(K.km).forEach(function (k) { var c = K.km[k]; if (c && o.hasOwnProperty(k)) r[c - 1] = o[k] == null ? "" : o[k]; });
  return r;
}
function fmtRow_(name, K) {
  var r = []; for (var i = 0; i < K.width; i++) r.push("@");
  COLS[name].forEach(function (d) { var c = K.km[d[0]]; if (c) r[c - 1] = d[2] === "n" ? "0" : "@"; });
  return r;
}
function readAll_(K) {
  var lr = K.sh.getLastRow(); if (lr < 2) return [];
  return K.sh.getRange(2, 1, lr - 1, K.width).getValues();
}
function obj_(K, row) {
  var o = {}; Object.keys(K.km).forEach(function (k) { var c = K.km[k], v = c ? row[c - 1] : "";
    if (v instanceof Date) v = fmt_(v, k === "date" || k === "last" ? "yyyy-MM-dd" : k === "time" ? "HH:mm" : "yyyy-MM-dd HH:mm:ss");
    o[k] = v; }); return o;
}
function writeRows_(name, K, startRow, rows) {
  if (!rows.length) return;
  var f = fmtRow_(name, K), fm = rows.map(function () { return f; });
  ensureRows_(K.sh, startRow + rows.length - 1);
  var rg = K.sh.getRange(startRow, 1, rows.length, K.width);
  rg.setNumberFormats(fm); rg.setValues(rows);
}
function appendRows_(name, K, rows) { writeRows_(name, K, K.sh.getLastRow() + 1, rows); }

/* ---------------------------------------------------------------- الإعدادات */
function settings_() {
  var sh = ss_().getSheetByName(SH.SET), o = {};
  SETTINGS.forEach(function (s) { o[s[0]] = s[2]; });
  if (sh && sh.getLastRow() >= 2) {
    var byLabel = {}; SETTINGS.forEach(function (s) { byLabel[s[1]] = s[0]; });
    sh.getRange(2, 1, sh.getLastRow() - 1, 2).getValues().forEach(function (r) { var k = byLabel[String(r[0]).trim()]; if (k) o[k] = r[1]; });
  }
  o.mailOn = yes_(o.mailOn); o.alertAbsence = yes_(o.alertAbsence); o.alertFlag = yes_(o.alertFlag); o.alertWeak = yes_(o.alertWeak);
  o.weakPct = int_(o.weakPct, 40, 1, 100); o.weakCount = int_(o.weakCount, 3, 2, 10); o.digestHour = int_(o.digestHour, 21, 0, 23);
  o.emails = String(o.emails || "").split(/[,;\s]+/).map(function (x) { return x.trim(); }).filter(function (x) { return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(x); });
  o.execUrl = String(o.execUrl || "").trim(); o.app2Url = String(o.app2Url || "").trim();
  return o;
}
function execUrl_() {
  var u = settings_().execUrl;
  if (/^https:\/\/script\.google\.com\/macros\/s\/[\w-]+\/exec$/.test(u)) return u;
  try { var s = ScriptApp.getService().getUrl() || ""; if (/\/exec$/.test(s)) return s; } catch (e) { }
  return "";
}

/* =====================================================================================
   القائمة والإعداد (مرة واحدة)
   ===================================================================================== */
function onOpen() {
  SpreadsheetApp.getUi().createMenu("AR — المتابعة اللحظية")
    .addItem("① الإعداد الأولي (مرة واحدة)", "setup")
    .addItem("② إضافة أخصائي (كود ربط)", "showAddSpecialist")
    .addItem("الأخصائيون المرتبطون / إلغاء ربط", "showPairings")
    .addSeparator()
    .addItem("📊 رابط لوحة المتابعة", "showDashboardLink")
    .addItem("✉️ تجربة إرسال تنبيه بالبريد", "testEmail")
    .addItem("🔄 تحديث «الأطفال» و«لوحة اليوم» الآن", "rebuildSummaries")
    .addSeparator()
    .addItem("تغيير مفتاح لوحة المتابعة", "rotateViewKey")
    .addItem("عن AR Live Sync", "showAbout")
    .addToUi();
}

function setup() {
  var ss = ss_();
  try { ss.setSpreadsheetTimeZone("Africa/Cairo"); __tz = ""; } catch (e) { }
  [SH.SESS, SH.ACT, SH.KIDS, SH.ALERTS, SH.DEV, SH.LOG].forEach(function (n) { var sh = sheet_(n); styleSheet_(sh, COLS[n]); });
  /* الإعدادات */
  var st = ss.getSheetByName(SH.SET) || ss.insertSheet(SH.SET);
  st.setRightToLeft(true);
  var have = {}; if (st.getLastRow() >= 2) st.getRange(2, 1, st.getLastRow() - 1, 1).getValues().forEach(function (r) { have[String(r[0]).trim()] = 1; });
  if (!st.getLastRow()) st.getRange(1, 1, 1, 3).setValues([["الإعداد", "القيمة", "شرح"]]);
  var me = ""; try { me = Session.getEffectiveUser().getEmail() || ""; } catch (e) { }
  var add = SETTINGS.filter(function (s) { return !have[s[1]]; }).map(function (s) { return [s[1], s[0] === "emails" ? me : s[2], s[3]]; });
  if (add.length) st.getRange(st.getLastRow() + 1, 1, add.length, 3).setValues(add);
  st.getRange(1, 1, 1, 3).setFontWeight("bold").setBackground("#0B2D6B").setFontColor("#FFFFFF");
  st.setColumnWidth(1, 230); st.setColumnWidth(2, 300); st.setColumnWidth(3, 380); st.setFrozenRows(1);
  /* لوحة اليوم */
  if (!ss.getSheetByName(SH.TODAY)) ss.insertSheet(SH.TODAY, 0);
  /* الورقة الفاضية الافتراضية (Sheet1 / ورقة1) ملهاش لازمة */
  ss.getSheets().forEach(function (x) { if (/^(Sheet1|ورقة1|الورقة1|ورقة 1)$/.test(x.getName()) && !x.getLastRow() && ss.getSheets().length > 1) { try { ss.deleteSheet(x); } catch (e) { } } });
  /* مفتاح لوحة المتابعة */
  if (!props_().getProperty("VIEW_KEY")) props_().setProperty("VIEW_KEY", rand_(32));
  /* المؤقتات: الملخص اليومي + تحديث لوحة اليوم كل ساعة */
  installTriggers_();
  refreshToday_(true);
  try { SpreadsheetApp.getUi().alert("AR — الإعداد الأولي", "✓ اتجهزت الشيتات والإعدادات والمؤقتات.\n\nالخطوة الجاية: انشر السكربت كـ Web app (Deploy ← New deployment ← Web app ← Execute as: Me ← Who has access: Anyone)، وانسخ الرابط في «الإعدادات» ← «رابط الويب آب (/exec)».\nبعدها من القائمة: «② إضافة أخصائي».", SpreadsheetApp.getUi().ButtonSet.OK); } catch (e) { }
  return true;
}
function installTriggers_() {
  var s = settings_();
  ScriptApp.getProjectTriggers().forEach(function (t) { var f = t.getHandlerFunction(); if (f === "dailyDigest" || f === "hourly") ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger("dailyDigest").timeBased().atHour(s.digestHour).everyDays(1).inTimezone("Africa/Cairo").create();
  ScriptApp.newTrigger("hourly").timeBased().everyHours(1).create();
}

/* =====================================================================================
   الربط: كود لكل أخصائي (السكربت بيحتفظ ببصمة SHA-256 للكود فقط)
   ===================================================================================== */
function showAddSpecialist() {
  var t = HtmlService.createTemplateFromFile("Pair");
  t.mode = "add"; t.app2Url = settings_().app2Url; t.execOk = !!execUrl_();
  SpreadsheetApp.getUi().showModalDialog(t.evaluate().setWidth(560).setHeight(640), "إضافة أخصائي — كود الربط");
}
function centerOf_(id, name) {
  var C = { nextstep: "NextStep", mustafa: "مركز المصطفى" };
  id = String(id || "").trim().toLowerCase().replace(/[^a-z0-9-]/g, "").slice(0, 30);
  name = str_(name, 80).trim();
  if (C[id]) return { id: id, name: C[id] };
  if (!id) id = name ? "c-" + sha_(name).slice(0, 6) : "other";
  return { id: id, name: name || id };
}
/** ينادى من نافذة «إضافة أخصائي» — بيرجّع كود الربط (يظهر مرة واحدة) */
function createPairing(form) {
  form = form || {};
  var url = execUrl_();
  if (!url) throw new Error("لسه مفيش رابط الويب آب. انشر السكربت (Deploy ← Web app) وحط الرابط في «الإعدادات».");
  var spec = str_(form.specialist, 80).trim(); if (!spec) throw new Error("اكتب اسم الأخصائي.");
  var c = centerOf_(form.centerId, form.centerName);
  var token = rand_(40), id = "P-" + rand_(6).toUpperCase(), now = fmt_();
  var rec = { id: id, specialist: spec, centerId: c.id, centerName: c.name, createdAt: now, active: true };
  props_().setProperty("PAIR_" + sha_(token).slice(0, 48), JSON.stringify(rec));
  var owner = ""; try { owner = Session.getEffectiveUser().getEmail() || ""; } catch (e) { }
  var payload = { u: url, t: token, c: { id: c.id, n: c.name }, s: spec, sh: ss_().getName(), o: owner, p: id };
  var code = "AR1." + Utilities.base64EncodeWebSafe(JSON.stringify(payload), Utilities.Charset.UTF_8).replace(/=+$/, "");
  var app2 = settings_().app2Url, link = /^https:\/\//.test(app2) ? app2.replace(/#.*$/, "") + "#/pair/" + code : "";
  return { code: code, link: link, id: id, specialist: spec, center: c.name };
}
function pairings_() {
  var all = props_().getProperties(), out = [];
  Object.keys(all).forEach(function (k) { if (k.indexOf("PAIR_") === 0) { try { var r = JSON.parse(all[k]); r._k = k; out.push(r); } catch (e) { } } });
  return out.sort(function (a, b) { return String(b.createdAt).localeCompare(a.createdAt); });
}
function listPairings() {
  return pairings_().map(function (r) { return { id: r.id, specialist: r.specialist, center: r.centerName, createdAt: r.createdAt, lastSeen: r.lastSeen || "", active: !!r.active, revokedAt: r.revokedAt || "" }; });
}
function revokePairing(id) {
  var r = pairings_().filter(function (x) { return x.id === id; })[0]; if (!r) throw new Error("الكود مش موجود.");
  var k = r._k; delete r._k; r.active = false; r.revokedAt = fmt_(); props_().setProperty(k, JSON.stringify(r));
  return listPairings();
}
function showPairings() {
  var t = HtmlService.createTemplateFromFile("Pair"); t.mode = "list"; t.app2Url = ""; t.execOk = !!execUrl_();
  SpreadsheetApp.getUi().showModalDialog(t.evaluate().setWidth(620).setHeight(560), "الأخصائيون المرتبطون");
}
function auth_(token) {
  token = String(token || ""); if (token.length < 20 || token.length > 200) return null;
  var k = "PAIR_" + sha_(token).slice(0, 48), v = props_().getProperty(k); if (!v) return null;
  try { var r = JSON.parse(v); if (!r.active) return null; r._k = k; return r; } catch (e) { return null; }
}
function touchPairing_(p) {
  try { var now = fmt_(); if (p.lastSeen && now.slice(0, 15) === String(p.lastSeen).slice(0, 15)) return; /* مرة كل 10 دقايق تقريباً */
    var k = p._k, r = JSON.parse(props_().getProperty(k)); r.lastSeen = now; props_().setProperty(k, JSON.stringify(r)); } catch (e) { }
}

/* =====================================================================================
   doPost — استقبال الجلسات من AR Session Tracker
   الطلب: نص JSON (Content-Type: text/plain علشان المتصفح ما يعملش preflight)
   {format:"ar.session-sync", v:1, kind:"sessions"|"ping", token, device:{id,label,specialist,center}, app:{version}, stats:{…}, sessions:[…]}
   ===================================================================================== */
function doPost(e) {
  var t0 = Date.now(), body;
  try { body = JSON.parse((e && e.postData && e.postData.contents) || ""); } catch (err) { return json_({ ok: false, error: "BAD_JSON", message: "الطلب مش JSON صالح." }); }
  if (!body || body.format !== ARLS.format) return json_({ ok: false, error: "BAD_FORMAT", message: "صيغة غير معروفة." });
  var p = auth_(body.token);
  if (!p) { safeLog_({ device: str_(body.device && body.device.id, 40), specialist: "", kind: "auth", count: 0, result: "رفض: كود ربط غير صالح أو ملغي", ms: Date.now() - t0 }); return json_({ ok: false, error: "AUTH", message: "كود الربط غير صالح أو اتلغى. اطلب كود جديد من المشرف." }); }
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(25000)) return json_({ ok: false, error: "BUSY", retryAfter: 20, message: "الخادم مشغول — هيتعاد الإرسال تلقائياً." });
  try {
    // Stable spreadsheet identity across redeploys. Never expose its raw ID.
    var book = ss_(), destination = sha_(typeof book.getId === "function" ? book.getId() : book.getUrl());
    if (body.requireDestination && body.requireDestination !== destination)
      return json_({ ok: false, error: "DESTINATION" });
    var res = ingest_(body, p);
    safeLog_({ device: res.device, specialist: p.specialist, kind: body.kind === "ping" ? "ping" : "sessions", count: res.acks.length, result: res.summary, ms: Date.now() - t0 });
    var out = { ok: true, acks: res.acks, alerts: res.alerts, serverTime: new Date().toISOString(),
      pairing: { id: p.id, specialist: p.specialist, center: p.centerName }, sheet: ss_().getName(), app: { name: ARLS.name, version: ARLS.version },
      sync: { api: ARLS.syncApi } };
    out.destination = destination; out.cas = 1;
    if (typeof body.challenge === "string" && body.challenge.length <= 64) out.challenge = body.challenge;
    if (res.checks) out.checks = res.checks;
    return json_(out);
  } catch (err) {
    safeLog_({ device: str_(body.device && body.device.id, 40), specialist: p.specialist, kind: "error", count: 0, result: "خطأ: " + str_(err && err.message || err, 180), ms: Date.now() - t0 });
    return json_({ ok: false, error: "SERVER", message: "خطأ في الخادم: " + str_(err && err.message || err, 160) });
  } finally { try { lock.releaseLock(); } catch (e2) { } }
}

/* تطبيع جلسة واردة — أي قيمة غريبة بتتقص أو بتترفض (الجهاز مش مصدر موثوق 100%) */
function normSession_(s, p, dev) {
  if (!s || typeof s !== "object") return null;
  var id = str_(s.id, 160); if (!/^[\w:~.\-@]{3,160}$/.test(id)) return null;
  var rev = int_(s.rev, 1, 1, 1000000);
  var date = /^\d{4}-\d{2}-\d{2}$/.test(String(s.date || "")) ? String(s.date) : "";
  var time = /^\d{2}:\d{2}$/.test(String(s.time || "")) ? String(s.time) : "";
  var att = { present: "حضر", absent: "غاب", excused: "اعتذر" }[s.attendance] || "حضر";
  var acts = Array.isArray(s.activities) ? s.activities.slice(0, 40) : [];
  var lv = [0, 0, 0, 0], none = 0, sum = 0, n = 0, max = int_(s.scaleMax, 3, 1, 10);
  var A = acts.map(function (a, i) {
    var r = a && (a.response === 0 || a.response) ? int_(a.response, null, 0, max) : null;
    if (r === null || isNaN(r)) none++; else { if (r >= 0 && r <= 3) lv[r]++; sum += r; n++; }
    return { n: i + 1, ref: str_(a && a.ref, 20), title: str_(a && a.title, 300), response: r, respLabel: str_(a && a.respLabel, 40), respSym: str_(a && a.respSym, 4),
      score: r === null ? "" : Math.round(r / max * 100), assist: str_(a && a.assistLabel, 40), note: str_(a && a.note, 300) };
  });
  var c = centerOf_(s.centerId || p.centerId, s.centerName || p.centerName);
  var del = s.del ? 1 : 0;
  return {
    id: id, rev: rev, del: del, status: del ? "محذوفة" : "نشطة", center: c.name, centerId: c.id,
    specialist: str_(s.specialist || p.specialist, 80), childId: str_(s.childId, 160), childCode: str_(s.childCode, 20), childName: str_(s.childName || s.childCode, 120),
    date: date, time: time, duration: s.durationMin === "" || s.durationMin == null ? "" : int_(s.durationMin, "", 0, 600), attendance: att, attendanceCode: s.attendance || "present",
    phase: str_(s.phase, 120), nActs: A.length, r3: lv[3], r2: lv[2], r1: lv[1], r0: lv[0], rNone: none,
    avg: att === "حضر" && n ? Math.round(sum / n / max * 100) : "", flag: s.flag ? "🚩 نعم" : "", flagOn: !!s.flag,
    notes: str_(s.notes, 2000), acts: A.map(function (a) { return (a.ref ? "#" + a.ref + " " : "") + a.title.slice(0, 50) + " " + (a.respSym || (a.response === null ? "—" : a.response)); }).join(" · ").slice(0, 4000),
    behavior: str_(s.behavior, 1000), difficulties: str_(s.difficulties, 1000), next: str_(s.next, 1000),
    source: s.legacy ? "قديمة (التطبيق 1)" : "التطبيق", legacy: !!s.legacy, updatedAt: str_(s.updatedAt, 40).replace("T", " ").slice(0, 19),
    arrivedAt: fmt_(), device: str_(dev, 40), appVersion: str_(s.appVersion || "", 20), perWeek: s.perWeek ? int_(s.perWeek, "", 1, 7) : "",
    domain: str_(s.domainLabel || s.domain, 40), activities: A
  };
}

// Only issue a reconciliation receipt for an unchanged tombstone. This is
// integrity metadata, not authentication. Never infer deletion from timestamps.
function deletionSeal_(o) {
  return sha_(JSON.stringify(COLS[SH.SESS].filter(function (d) {
    return d[0] !== "deleteSeal" && d[0] !== "version";
  }).map(function (d) {
    var v = o[d[0]];
    return v == null ? "" : String(v);
  })));
}
// CAS version binds both the session row and its live activity rows.
COLS["تاريخ المراجعات"] = COLS[SH.SESS];
function activityKeys_() {
  var k=keyMap_(SH.ACT), map=Object.create(null);
  readAll_(k).forEach(function(row){
    var o=obj_(k,row);
    if(o.current!=="نعم")return;
    (map[o.sid]||(map[o.sid]=[])).push(COLS[SH.ACT].map(function(d){return String(o[d[0]]==null?"":o[d[0]]);}));
  });
  return map;
}
function versionOf_(o,acts){
  return sha_(JSON.stringify([deletionSeal_(o),o.deleteSeal||"",acts[o.id]||[]]));
}
function contentKey_(s,raw){
  var legacy=s.legacy && !s.del && /^[a-f0-9]{64}$/.test(raw.legacyKey||"");
  if(legacy)return sha_(JSON.stringify(["legacy",s.id,s.childId,raw.legacyKey]));
  return sha_(JSON.stringify([s.id,s.childId,s.del,s.date,s.time,s.duration,s.attendance,s.activities,
    s.notes,s.flag,s.behavior,s.difficulties,s.next,s.deleteDigest,s.legacy,raw.sourceKey||"",raw.updatedAt||""]));
}
function ingest_(body, p) {
  var dev = body.device || {}, devId = str_(dev.id, 40) || "?", S = settings_(), now = fmt_(), today = today_();
  var list = Array.isArray(body.sessions) ? body.sessions.slice(0, 50) : [];
  var acks = [], seen = Object.create(null), incoming = [], repeated=Object.create(null);
  list.forEach(function (raw) {
    var s = normSession_(raw, p, devId);
    if (!s) { if (raw && raw.id) acks.push({ id: str_(raw.id, 160), rev: int_(raw.rev, 1, 1), status: "rejected" }); return; }
    s.appVersion = str_(body.app && body.app.version, 20) || s.appVersion;
    s.deleteDigest = s.del && /^[a-f0-9]{64}$/.test(raw.deleteDigest) ? String(raw.deleteDigest) : "";
    s.base=raw.base; s.version="";
    s.contentKey=contentKey_(s,raw);
    if(seen[s.id])repeated[s.id]=true;
    s.deleteSeal = s.deleteDigest ? deletionSeal_(s) : "";
    if (seen[s.id] && seen[s.id].rev >= s.rev) return; seen[s.id] = s;
  });
  Object.keys(seen).forEach(function (k) { incoming.push(seen[k]); });

  var KS = keyMap_(SH.SESS), rows = readAll_(KS), idx = Object.create(null), cId = KS.km.id, cRev = KS.km.rev;
  var duplicates = Object.create(null);
  rows.forEach(function (r, i) {
    var id = String(r[cId - 1]);
    if (Object.prototype.hasOwnProperty.call(idx, id)) duplicates[id] = true;
    idx[id] = i;
  });
  /* (C3) النسخة المحفوظة: رقمها وبصمة وقتها (obj_ بيحوّل أي قيمة تاريخ لنفس شكل النص) */
  var actKeys=activityKeys_();
  var stored_ = function (i) { var o = obj_(KS, rows[i]);
    var safe=o.version && versionOf_(o,actKeys)===o.version;
    return { version:safe?o.version:"", deleted: o.status === "محذوفة",
    deleteDigest: safe && o.status === "محذوفة" && o.deleteDigest && o.deleteSeal === deletionSeal_(o) ? o.deleteDigest : "",
    rev: int_(o.rev, 0), upd: str_(o.updatedAt, 40), at: str_(o.arrivedAt, 40), mine: str_(o.device, 40) === devId }; };
  var changed = [], toAppend = [];
  incoming.forEach(function (s) {
    if (repeated[s.id] || duplicates[s.id]) { acks.push({ id: s.id, rev: s.rev, status: "rejected" }); return; }
    var i = idx[s.id];
    if (i === undefined && (s.base || s.del)) {
      acks.push({id:s.id,rev:s.rev,status:"conflict",match:false,reason:"missing"});return;
    }
    if (i === undefined) { var row = rowOf_(KS, s); toAppend.push(row); rows.push(row); idx[s.id] = rows.length - 1; changed.push({ s: s, isNew: true }); acks.push({ id: s.id, rev: s.rev, status: "inserted", match: true, stored: { rev: s.rev, upd: s.updatedAt, at: s.arrivedAt, mine: true } }); return; }
    var have = int_(rows[i][cRev - 1], 0);
    var prior=obj_(KS,rows[i]), proof=stored_(i);
    if(s.rev>have){
      if(!proof.version||s.base!==proof.version||!body.requireDestination||proof.deleted||
          s.childId!==prior.childId||s.del&&!s.deleteDigest){
        acks.push({id:s.id,rev:s.rev,status:"conflict",serverRev:have,match:false,stored:proof});return;
      }
      // Append before replacing. Earlier activity rows are retained with their revision.
      var history=keyMap_("تاريخ المراجعات");
      appendRows_("تاريخ المراجعات",history,[rowOf_(history,prior)]);
    }
    if (s.rev > have) { var old = obj_(KS, rows[i]); var nr = rowOf_(KS, s, rows[i]); rows[i] = nr; writeRows_(SH.SESS, KS, i + 2, [nr]); changed.push({ s: s, isNew: false, old: old }); acks.push({ id: s.id, rev: s.rev, status: "updated", match: true, stored: { rev: s.rev, upd: s.updatedAt, at: s.arrivedAt, mine: true } }); }
    else { var sc = stored_(i); /* (C3) نفس الرقم: هل هي نفس النسخة؟ أقدم: الشيت عنده نسخة تانية أحدث */
      acks.push({ id: s.id, rev: s.rev, status: s.rev === have ? "same" : "older", serverRev: have, match: s.rev !== have ? false : !sc.version ? (s.base===undefined?sameStamp_(sc.upd,s.updatedAt):false) :
        (!s.updatedAt||!sc.upd)&&s.base===undefined?null:prior.contentKey===s.contentKey, version:sc.version, stored: sc }); }
  });
  appendRows_(SH.SESS, KS, toAppend);

  /* الأنشطة: الإصدار الجديد للجلسة ← صفوفه القديمة بتتعلم «لا» (ما بتتمسحش) وتتضاف الجديدة */
  if (changed.length) {
    var KA = keyMap_(SH.ACT), ar = KA.sh.getLastRow() >= 2 ? KA.sh.getRange(2, KA.km.sid, KA.sh.getLastRow() - 1, 1).getValues() : [];
    var upd = {}; changed.forEach(function (x) { if (!x.isNew) upd[x.s.id] = 1; });
    var marks = []; ar.forEach(function (r, i) { if (upd[String(r[0])]) marks.push(i + 2); });
    if (marks.length) { var cc = KA.km.current; marks.forEach(function (rn) { KA.sh.getRange(rn, cc).setValue("لا"); }); }
    var arows = [];
    changed.forEach(function (x) { var s = x.s; if (s.del) return;
      s.activities.forEach(function (a) { arows.push(rowOf_(KA, { sid: s.id, rev: s.rev, current: "نعم", center: s.center, specialist: s.specialist, childCode: s.childCode, childName: s.childName, date: s.date, phase: s.phase, n: a.n, ref: a.ref, title: a.title, response: (a.respSym ? a.respSym + " " : "") + (a.respLabel || (a.response === null ? "بدون تقييم" : a.response)), score: a.score, assist: a.assist, note: a.note })); }); });
    appendRows_(SH.ACT, KA, arows);
  }

  // A partial write has no valid version. Refuse subsequent mutations until inspected.
  if(changed.length){
    if(SpreadsheetApp.flush)SpreadsheetApp.flush();
    actKeys=activityKeys_();
    var live=readAll_(KS);
    changed.forEach(function(x){
      var i=idx[x.s.id],o=obj_(KS,live[i]);
      if(deletionSeal_(o)!==deletionSeal_(x.s)||(actKeys[o.id]||[]).length!==(x.s.del?0:x.s.activities.length))throw Error("CAS_READBACK");
      var ver=versionOf_(o,actKeys);
      KS.sh.getRange(i+2,KS.km.version).setValue(ver);
      rows[i][KS.km.version-1]=ver;
      acks.forEach(function(a){if(a.id===x.s.id){a.version=ver;a.stored=stored_(i);}});
    });
    if(SpreadsheetApp.flush)SpreadsheetApp.flush();
  }

  /* ملخص الأطفال المتأثرين + التنبيهات */
  var all = rows.map(function (r) { return obj_(KS, r); });
  var kids = {}; changed.forEach(function (x) { if (x.s.childId) kids[x.s.childId] = 1; if (x.old && x.old.childId) kids[x.old.childId] = 1; });
  if (Object.keys(kids).length) updateKids_(all, kids);
  var alerts = changed.length ? evalAlerts_(changed, all, S, today) : [];

  /* (C3) فحص للقراية بس: الجهاز بيسأل عن جلسات اتسلّمت قبل كده — هل الشيت لسه عنده نفس النسخة؟ (مفيش كتابة) */
  var checks = null;
  if (Array.isArray(body.verify)) { checks = [];
    body.verify.slice(0, 50).forEach(function (v) {
      if (!v || typeof v !== "object") return; var id = str_(v.id, 160); if (!/^[\w:~.\-@]{3,160}$/.test(id)) return;
      var rev = int_(v.rev, 0, 0, 1000000), upd = str_(v.upd, 40).replace("T", " ").slice(0, 19), i = idx[id];
      if (duplicates[id] || i === undefined) { checks.push({ id: id, have: 0, match: false, stored: null }); return; }
      var sc = stored_(i); checks.push({ id: id, have: sc.rev, match: sc.rev === rev ? (v.version ? v.version===sc.version : sameStamp_(sc.upd, upd)) : false, stored: sc });
    }); }

  /* الجهاز */
  heartbeat_(dev, p, body.stats || {}, body.app || {});
  touchPairing_(p);
  if (changed.length) refreshToday_(false);
  var by = {}; acks.forEach(function (a) { var k = a.status === "same" && a.match === false ? "samex" : a.status; by[k] = (by[k] || 0) + 1; });
  return { acks: acks, alerts: alerts.length, device: devId, checks: checks,
    summary: body.kind === "ping" ? "اتصال ✓" + (checks ? " · فحص " + checks.length : "") : Object.keys(by).map(function (k) { return { inserted: "جديدة", updated: "محدّثة", same: "مكررة", samex: "نفس الإصدار بنسخة مختلفة", older: "أقدم", conflict:"تعارض في المراجعة", rejected: "مرفوضة" }[k] + " " + by[k]; }).join(" · ") + (alerts.length ? " · تنبيهات " + alerts.length : "") };
}

/* (C3) نفس النسخة؟ true / false — ولو أي بصمة فاضية: null (مش عارف) */
function sameStamp_(a, b) { a = String(a == null ? "" : a).trim(); b = String(b == null ? "" : b).trim(); if (!a || !b) return null; return a === b; }

function heartbeat_(dev, p, st, app) {
  var K = keyMap_(SH.DEV), rows = readAll_(K), id = str_(dev.id, 40) || "?", i = -1;
  rows.forEach(function (r, j) { if (String(r[K.km.device - 1]) === id) i = j; });
  var o = { device: id, specialist: str_(dev.specialist || p.specialist, 80), center: str_(dev.centerName || p.centerName, 80), lastSeen: fmt_(), appVersion: str_(app.version, 20),
    today: int_(st.sessionsToday, "", 0, 999), pending: int_(st.pending, "", 0, 99999), lastBackup: str_(st.lastExternalAt, 40).replace("T", " ").slice(0, 16),
    children: int_(st.children, "", 0, 99999), installed: st.standalone ? "نعم" : "لا", persisted: st.persisted === true ? "نعم" : st.persisted === false ? "لا" : "؟", pairing: p.id };
  if (i < 0) appendRows_(SH.DEV, K, [rowOf_(K, o)]); else writeRows_(SH.DEV, K, i + 2, [rowOf_(K, o, rows[i])]);
}

function sortKey_(o) { return String(o.date) + " " + String(o.time || "00:00") + " " + String(o.updatedAt || ""); }
function updateKids_(all, which) {
  var K = keyMap_(SH.KIDS), rows = readAll_(K), idx = {}, today = today_(), wk = dayShift_(today, -6), out = [], app = [];
  rows.forEach(function (r, i) { idx[String(r[K.km.childId - 1])] = i; });
  Object.keys(which).forEach(function (cid) {
    var ss = all.filter(function (o) { return String(o.childId) === cid && o.status !== "محذوفة"; }).sort(function (a, b) { return sortKey_(a).localeCompare(sortKey_(b)); });
    if (!ss.length) return;
    var last = ss[ss.length - 1], pres = ss.filter(function (o) { return o.attendance === "حضر"; }), av = pres.filter(function (o) { return o.avg !== "" && o.avg != null; }).map(function (o) { return +o.avg; });
    var l5 = av.slice(-5), p5 = av.slice(-10, -5), m = function (a) { return a.length ? Math.round(a.reduce(function (x, y) { return x + y; }, 0) / a.length) : ""; };
    var t = l5.length && p5.length ? m(l5) - m(p5) : null;
    var o = { childId: cid, childCode: last.childCode, childName: last.childName, center: last.center, specialist: last.specialist, phase: last.phase, perWeek: last.perWeek,
      total: ss.length, present: pres.length, absent: ss.length - pres.length, last: last.date, lastAvg: av.length ? av[av.length - 1] : "", avg5: m(l5),
      trend: t === null ? "—" : t > 7 ? "▲ تحسن" : t < -7 ? "▼ تراجع" : "● ثابت", week: ss.filter(function (o) { return o.date >= wk && o.date <= today; }).length, updated: fmt_() };
    var i = idx[cid]; if (i === undefined) app.push(rowOf_(K, o)); else writeRows_(SH.KIDS, K, i + 2, [rowOf_(K, o, rows[i])]);
  });
  appendRows_(SH.KIDS, K, app);
}

/* ---------------------------------------------------------------- التنبيهات */
function evalAlerts_(changed, all, S, today) {
  var KA = keyMap_(SH.ALERTS), keys = {}, lr = KA.sh.getLastRow();
  if (lr >= 2) KA.sh.getRange(2, KA.km.key, lr - 1, 1).getValues().forEach(function (r) { keys[String(r[0])] = 1; });
  var minDate = dayShift_(today, -2), out = [];
  var add = function (key, type, s, details) { if (keys[key]) return; keys[key] = 1;
    out.push({ at: fmt_(), type: type, center: s.center, specialist: s.specialist, child: s.childName + (s.childCode ? " (" + s.childCode + ")" : ""), details: details, sid: s.id, mail: "", state: "جديد", key: key, childId: s.childId, _s: s }); };
  changed.forEach(function (x) {
    var s = x.s; if (s.del || s.legacy || !s.date || s.date < minDate || s.date > dayShift_(today, 1)) return; /* القديم والمحذوف ما بيعملوش تنبيه */
    if (S.alertAbsence && s.attendance !== "حضر") add("abs:" + s.id, s.attendance === "غاب" ? "🔴 غياب" : "🟠 اعتذار", s, (s.attendance === "غاب" ? "غياب" : "اعتذار") + " عن جلسة " + s.date + (s.time ? " " + s.time : "") + (s.notes ? " — " + s.notes.slice(0, 160) : ""));
    if (S.alertFlag && s.flagOn) add("flag:" + s.id, "🚩 طلب رأي المشرف", s, (s.notes ? s.notes.slice(0, 220) : "الأخصائي طلب رأيك في الجلسة.") + (s.avg !== "" ? " · متوسط الاستجابة " + s.avg + "%" : ""));
    if (S.alertWeak && s.attendance === "حضر") {
      var ss = all.filter(function (o) { return String(o.childId) === String(s.childId) && o.status !== "محذوفة" && o.attendance === "حضر"; }).sort(function (a, b) { return sortKey_(b).localeCompare(sortKey_(a)); });
      var lastK = ss.slice(0, S.weakCount);
      if (lastK.length === S.weakCount && lastK[0].id === s.id && lastK.every(function (o) { return o.avg !== "" && o.avg != null && +o.avg < S.weakPct; }))
        add("weak:" + s.childId + ":" + s.id, "📉 ضعف استجابة متكرر", s, S.weakCount + " جلسات متتالية متوسطها أقل من " + S.weakPct + "%: " + lastK.map(function (o) { return o.date + " (" + o.avg + "%)"; }).reverse().join(" ← "));
    }
  });
  if (!out.length) return out;
  var mailed = S.mailOn && S.emails.length ? sendAlerts_(out, S) : false;
  out.forEach(function (a) { a.mail = !S.mailOn ? "معطّل" : !S.emails.length ? "مفيش بريد" : mailed ? "أُرسل" : "تعذّر"; });
  appendRows_(SH.ALERTS, KA, out.map(function (a) { return rowOf_(KA, a); }));
  return out;
}
function dashLink_() { var u = execUrl_(), k = props_().getProperty("VIEW_KEY"); return u && k ? u + "?view=live&k=" + k : ""; }
function sendAlerts_(list, S) {
  try {
    if (MailApp.getRemainingDailyQuota() < 1) return false;
    var link = dashLink_(), centers = {}; list.forEach(function (a) { centers[a.center] = 1; });
    var subj = "🔔 AR | " + (list.length === 1 ? list[0].type.replace(/^\S+\s/, "") + " — " + list[0]._s.childName : list.length + " تنبيهات جديدة") + " — " + Object.keys(centers).join(" · ");
    var html = '<div dir="rtl" style="font-family:Tahoma,Arial,sans-serif;font-size:14px;color:#1d2939;max-width:620px">'
      + '<div style="background:#0B2D6B;color:#fff;padding:10px 14px;border-radius:10px 10px 0 0;border-bottom:3px solid #00A99D"><b>AR — المتابعة اللحظية</b> · تنبيهات الجلسات</div>'
      + list.map(function (a) { var s = a._s; return '<div style="border:1px solid #d5dfeb;border-top:0;padding:10px 14px"><div style="font-size:15px"><b>' + esc_(a.type) + '</b> — ' + esc_(s.childName) + (s.childCode ? ' <span style="color:#5b6b80">(' + esc_(s.childCode) + ')</span>' : '') + '</div>'
        + '<div style="color:#5b6b80;font-size:12.5px">' + esc_(s.center) + ' · الأخصائي: ' + esc_(s.specialist) + ' · ' + esc_(s.date) + (s.time ? ' ' + esc_(s.time) : '') + (s.phase ? ' · ' + esc_(s.phase) : '') + '</div>'
        + '<div style="margin-top:6px">' + esc_(a.details) + '</div>'
        + (s.attendance === "حضر" && s.nActs ? '<div style="margin-top:6px;font-size:13px">✓ ' + s.r3 + ' · ○ ' + s.r2 + ' · ✗ ' + s.r1 + (s.r0 ? ' · ⊘ ' + s.r0 : '') + (s.avg !== "" ? ' · المتوسط ' + s.avg + '%' : '') + '</div>' : '') + '</div>'; }).join("")
      + (link ? '<div style="padding:12px 14px"><a href="' + esc_(link) + '" style="background:#00A99D;color:#fff;padding:8px 14px;border-radius:8px;text-decoration:none">فتح لوحة المتابعة</a></div>' : '')
      + '<div style="color:#98a2b3;font-size:11px;padding:6px 14px;direction:ltr;text-align:left">' + esc_(ARLS.sig + " · " + ARLS.ip + " · " + ARLS.name + " v" + ARLS.version) + '</div></div>';
    MailApp.sendEmail({ to: S.emails.join(","), subject: subj, htmlBody: html, name: "AR — المتابعة اللحظية" });
    return true;
  } catch (e) { console.warn("sendAlerts_", e); return false; }
}

/* ---------------------------------------------------------------- السجل */
function safeLog_(o) {
  try {
    var K = keyMap_(SH.LOG); o.at = fmt_(); appendRows_(SH.LOG, K, [rowOf_(K, o)]);
    var lr = K.sh.getLastRow(); if (lr > 1200) K.sh.deleteRows(2, lr - 1000); /* آخر 1000 حدث بس */
  } catch (e) { console.warn("log", e); }
}

/* =====================================================================================
   ملخصات: «لوحة اليوم» في الشيت + الملخص اليومي بالبريد
   ===================================================================================== */
function hourly() { refreshToday_(true); }
function rebuildSummaries() {
  var KS = keyMap_(SH.SESS), all = readAll_(KS).map(function (r) { return obj_(KS, r); }), ids = {};
  all.forEach(function (o) { if (o.childId) ids[o.childId] = 1; });
  updateKids_(all, ids); refreshToday_(true);
  try { SpreadsheetApp.getUi().alert("✓ اتحدّث ملخص " + Object.keys(ids).length + " طفل و«لوحة اليوم»."); } catch (e) { }
}
function todayStats_(all, today) {
  var by = {}, tot = { center: "الإجمالي", sessions: 0, present: 0, absent: 0, flag: 0, avgs: [], kids: {}, specs: {} };
  all.forEach(function (o) {
    if (o.status === "محذوفة" || o.date !== today) return;
    var b = by[o.center] || (by[o.center] = { center: o.center, centerId: o.centerId, sessions: 0, present: 0, absent: 0, flag: 0, avgs: [], kids: {}, specs: {} });
    [b, tot].forEach(function (x) { x.sessions++; if (o.attendance === "حضر") x.present++; else x.absent++; if (o.flag) x.flag++; if (o.avg !== "" && o.avg != null) x.avgs.push(+o.avg); x.kids[o.childId] = 1; x.specs[o.specialist] = 1; });
  });
  var fin = function (x) { return { center: x.center, centerId: x.centerId || "", sessions: x.sessions, present: x.present, absent: x.absent, flag: x.flag,
    avg: x.avgs.length ? Math.round(x.avgs.reduce(function (a, b) { return a + b; }, 0) / x.avgs.length) : null, kids: Object.keys(x.kids).length, specialists: Object.keys(x.specs).length }; };
  return { centers: Object.keys(by).sort().map(function (k) { return fin(by[k]); }), total: fin(tot) };
}
function refreshToday_(force) {
  try {
    var cache = CacheService.getScriptCache();
    if (!force && cache.get("today_refresh")) return; cache.put("today_refresh", "1", 60);
    var KS = keyMap_(SH.SESS), all = readAll_(KS).map(function (r) { return obj_(KS, r); }), today = today_(), T = todayStats_(all, today);
    var sh = ss_().getSheetByName(SH.TODAY) || ss_().insertSheet(SH.TODAY, 0);
    sh.clear(); sh.setRightToLeft(true);
    var rows = [["لوحة اليوم — " + today, "", "", "", "", "", "", ""], ["آخر تحديث: " + fmt_(), "", "", "", "", "", "", ""], ["", "", "", "", "", "", "", ""],
      ["المركز", "جلسات اليوم", "حضور", "غياب/اعتذار", "طلب رأي المشرف", "متوسط الاستجابة ٪", "أطفال", "أخصائيون"]];
    T.centers.concat([T.total]).forEach(function (c) { rows.push([c.center, c.sessions, c.present, c.absent, c.flag, c.avg == null ? "—" : c.avg, c.kids, c.specialists]); });
    rows.push(["", "", "", "", "", "", "", ""]);
    var link = dashLink_(); rows.push([link ? "لوحة المتابعة المباشرة: " + link : "لوحة المتابعة: انشر السكربت وحط رابط الويب آب في «الإعدادات»", "", "", "", "", "", "", ""]);
    sh.getRange(1, 1, rows.length, 1).setNumberFormat("@");
    sh.getRange(1, 1, rows.length, 8).setValues(rows.map(function (r) { return r.map(safeText_); }));
    sh.getRange(1, 1).setFontSize(15).setFontWeight("bold").setFontColor("#0B2D6B");
    sh.getRange(4, 1, 1, 8).setFontWeight("bold").setBackground("#0B2D6B").setFontColor("#FFFFFF");
    sh.getRange(4 + T.centers.length + 1, 1, 1, 8).setFontWeight("bold").setBackground("#E6EEF6");
    sh.setColumnWidth(1, 220);
  } catch (e) { console.warn("refreshToday_", e); }
}
function dailyDigest() {
  var S = settings_(); if (!S.emails.length) return false;
  var KS = keyMap_(SH.SESS), all = readAll_(KS).map(function (r) { return obj_(KS, r); }), today = today_(), T = todayStats_(all, today);
  var KD = keyMap_(SH.DEV), devs = readAll_(KD).map(function (r) { return obj_(KD, r); });
  var KA = keyMap_(SH.ALERTS), als = readAll_(KA).map(function (r) { return obj_(KA, r); }).filter(function (a) { return String(a.at).slice(0, 10) === today; });
  var low = lowFrequency_(all, today).slice(0, 15);
  var td = function (v, b) { return '<td style="border:1px solid #d5dfeb;padding:4px 8px;' + (b ? 'font-weight:bold;' : '') + '">' + esc_(v) + '</td>'; };
  var th = function (v) { return '<th style="border:1px solid #0B2D6B;padding:4px 8px;background:#0B2D6B;color:#fff">' + esc_(v) + '</th>'; };
  var html = '<div dir="rtl" style="font-family:Tahoma,Arial,sans-serif;font-size:14px;color:#1d2939;max-width:680px">'
    + '<h2 style="color:#0B2D6B;margin:0 0 6px">ملخص يوم ' + esc_(today) + '</h2>'
    + '<table style="border-collapse:collapse;width:100%"><tr>' + ["المركز", "جلسات", "حضور", "غياب/اعتذار", "🚩", "المتوسط"].map(th).join("") + '</tr>'
    + T.centers.concat([T.total]).map(function (c, i, a) { var L = i === a.length - 1; return '<tr>' + td(c.center, L) + td(c.sessions, L) + td(c.present, L) + td(c.absent, L) + td(c.flag, L) + td(c.avg == null ? "—" : c.avg + "%", L) + '</tr>'; }).join("") + '</table>'
    + '<h3 style="color:#0B2D6B">📱 الأجهزة</h3><table style="border-collapse:collapse;width:100%"><tr>' + ["الأخصائي", "المركز", "آخر اتصال", "تنتظر الإرسال", "آخر نسخة خارجية"].map(th).join("") + '</tr>'
    + devs.map(function (d) { var stale = String(d.lastSeen).slice(0, 10) !== today; return '<tr>' + td(d.specialist) + td(d.center) + td((stale ? "⚠️ " : "") + d.lastSeen) + td(d.pending === "" ? "—" : d.pending) + td(d.lastBackup || "—") + '</tr>'; }).join("") + '</table>'
    + (als.length ? '<h3 style="color:#0B2D6B">🔔 تنبيهات اليوم (' + als.length + ')</h3><ul>' + als.map(function (a) { return '<li>' + esc_(a.type) + ' — ' + esc_(a.child) + ' · ' + esc_(a.specialist) + '</li>'; }).join("") + '</ul>' : '')
    + (low.length ? '<h3 style="color:#0B2D6B">📉 أقل من الجلسات المخططة (آخر 7 أيام)</h3><ul>' + low.map(function (k) { return '<li>' + esc_(k.childName) + ' (' + esc_(k.center) + '): ' + k.week + ' من ' + k.perWeek + '</li>'; }).join("") + '</ul>' : '')
    + (dashLink_() ? '<p><a href="' + esc_(dashLink_()) + '">فتح لوحة المتابعة</a></p>' : '')
    + '<p style="color:#98a2b3;font-size:11px;direction:ltr;text-align:left">' + esc_(ARLS.sig + " · " + ARLS.ip) + '</p></div>';
  MailApp.sendEmail({ to: S.emails.join(","), subject: "📋 AR | ملخص يوم " + today + " — الجلسات: " + T.total.sessions, htmlBody: html, name: "AR — المتابعة اللحظية" });
  refreshToday_(true);
  return true;
}
function lowFrequency_(all, today) {
  var wk = dayShift_(today, -6), by = {};
  all.forEach(function (o) { if (o.status === "محذوفة" || !o.childId) return;
    var k = by[o.childId] || (by[o.childId] = { childId: o.childId, childName: o.childName, childCode: o.childCode, center: o.center, specialist: o.specialist, perWeek: "", week: 0, last: "" });
    if (o.perWeek) k.perWeek = +o.perWeek; if (o.date > k.last) { k.last = o.date; k.childName = o.childName; k.specialist = o.specialist; }
    if (o.date >= wk && o.date <= today && o.attendance === "حضر") k.week++; });
  return Object.keys(by).map(function (k) { return by[k]; }).filter(function (k) { return k.perWeek && k.week < k.perWeek && k.last >= dayShift_(today, -45); })
    .sort(function (a, b) { return (a.week / a.perWeek) - (b.week / b.perWeek); });
}

/* =====================================================================================
   doGet — لوحة المتابعة (?view=live&k=…) وبيانات JSON (?view=json&k=…)
   ===================================================================================== */
function doGet(e) {
  var q = (e && e.parameter) || {}, view = String(q.view || ""), k = String(q.k || "");
  if (view === "live" || view === "json") {
    if (!viewOk_(k)) return HtmlService.createHtmlOutput('<div dir="rtl" style="font-family:Tahoma,Arial;padding:24px"><h2>🔒 مفتاح اللوحة غير صحيح</h2><p>افتح الرابط من القائمة: «AR — المتابعة اللحظية» ← «رابط لوحة المتابعة».</p></div>').setTitle("AR — لوحة المتابعة");
    if (view === "json") return json_(liveData(k));
    var t = HtmlService.createTemplateFromFile("Dashboard"); t.k = k; t.ver = ARLS.version;
    return t.evaluate().setTitle("لوحة المتابعة اللحظية — AR").addMetaTag("viewport", "width=device-width, initial-scale=1, viewport-fit=cover").setXFrameOptionsMode(HtmlService.XFrameOptionsMode.DEFAULT);
  }
  return HtmlService.createHtmlOutput('<div dir="rtl" style="font-family:Tahoma,Arial;padding:24px;color:#0B2D6B"><h2>AR Live Sync ✓</h2><p>الخدمة شغالة (الإصدار ' + esc_(ARLS.version) + '). الأجهزة بتبعت الجلسات هنا تلقائياً.</p><p style="color:#5b6b80;font-size:12px;direction:ltr;text-align:left">' + esc_(ARLS.sig + " · " + ARLS.ip) + '</p></div>').setTitle("AR Live Sync");
}
function viewOk_(k) { var v = props_().getProperty("VIEW_KEY"); return !!(v && k && String(k) === v); }

/** بيانات اللوحة — بتتنادى من Dashboard.html كل 15 ثانية */
function liveData(k) {
  if (!viewOk_(k)) return { ok: false, error: "KEY" };
  var KS = keyMap_(SH.SESS), all = readAll_(KS).map(function (r) { return obj_(KS, r); }), today = today_(), T = todayStats_(all, today);
  var feed = all.filter(function (o) { return o.id; }).sort(function (a, b) { return String(b.arrivedAt).localeCompare(String(a.arrivedAt)) || sortKey_(b).localeCompare(sortKey_(a)); }).slice(0, 120)
    .map(function (o) { return { id: o.id, rev: o.rev, status: o.status, center: o.center, centerId: o.centerId, specialist: o.specialist, childId: o.childId, childCode: o.childCode, childName: o.childName,
      date: o.date, time: o.time, attendance: o.attendance, phase: o.phase, nActs: o.nActs, r3: o.r3, r2: o.r2, r1: o.r1, r0: o.r0, rNone: o.rNone, avg: o.avg === "" ? null : o.avg, flag: !!o.flag,
      notes: String(o.notes || "").slice(0, 280), acts: String(o.acts || "").slice(0, 600), arrivedAt: o.arrivedAt, source: o.source }; });
  var KA = keyMap_(SH.ALERTS), alerts = readAll_(KA).map(function (r, i) { var a = obj_(KA, r); a.row = i + 2; return a; }).reverse().slice(0, 60);
  var KD = keyMap_(SH.DEV), devices = readAll_(KD).map(function (r) { return obj_(KD, r); });
  var centers = {}; all.forEach(function (o) { if (o.centerId) centers[o.centerId] = o.center; });
  return { ok: true, now: fmt_(), today: today, app: { name: ARLS.name, version: ARLS.version }, sheet: ss_().getName(),
    centers: Object.keys(centers).sort().map(function (id) { return { id: id, name: centers[id] }; }), kpis: T, feed: feed,
    alerts: alerts.map(function (a) { return { at: a.at, type: a.type, center: a.center, specialist: a.specialist, child: a.child, childId: a.childId, details: String(a.details || "").slice(0, 400), sid: a.sid, state: a.state, key: a.key, mail: a.mail }; }),
    devices: devices.map(function (d) { return { device: d.device, specialist: d.specialist, center: d.center, lastSeen: d.lastSeen, appVersion: d.appVersion, today: d.today, pending: d.pending, lastBackup: d.lastBackup, installed: d.installed, persisted: d.persisted }; }),
    low: lowFrequency_(all, today).slice(0, 30), totalSessions: all.length };
}
/** تفاصيل طفل: آخر جلساته + أنشطة كل جلسة (الإصدار الحالي) */
function childData(k, childId) {
  if (!viewOk_(k)) return { ok: false, error: "KEY" };
  childId = String(childId || "");
  var KS = keyMap_(SH.SESS), ss = readAll_(KS).map(function (r) { return obj_(KS, r); }).filter(function (o) { return String(o.childId) === childId; })
    .sort(function (a, b) { return sortKey_(b).localeCompare(sortKey_(a)); }).slice(0, 40);
  var ids = {}; ss.slice(0, 15).forEach(function (o) { ids[o.id] = []; });
  var KA = keyMap_(SH.ACT); readAll_(KA).forEach(function (r) { var a = obj_(KA, r); if (ids[a.sid] && a.current === "نعم") ids[a.sid].push({ n: a.n, ref: a.ref, title: a.title, response: a.response, score: a.score === "" ? null : a.score, assist: a.assist, note: a.note }); });
  var KK = keyMap_(SH.KIDS), kid = null; readAll_(KK).forEach(function (r) { var o = obj_(KK, r); if (String(o.childId) === childId) kid = o; });
  return { ok: true, child: kid, sessions: ss.map(function (o) { return { id: o.id, date: o.date, time: o.time, attendance: o.attendance, status: o.status, specialist: o.specialist, phase: o.phase,
    avg: o.avg === "" ? null : o.avg, r3: o.r3, r2: o.r2, r1: o.r1, r0: o.r0, flag: !!o.flag, notes: o.notes, behavior: o.behavior, difficulties: o.difficulties, next: o.next, acts: ids[o.id] || null }; }) };
}
function resolveAlert(k, key) {
  if (!viewOk_(k)) return { ok: false, error: "KEY" };
  var lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    var KA = keyMap_(SH.ALERTS), lr = KA.sh.getLastRow(); if (lr < 2) return { ok: false };
    var keys = KA.sh.getRange(2, KA.km.key, lr - 1, 1).getValues();
    for (var i = 0; i < keys.length; i++) if (String(keys[i][0]) === String(key)) { KA.sh.getRange(i + 2, KA.km.state).setValue("تمت المراجعة " + fmt_("", "dd/MM HH:mm")); return { ok: true }; }
    return { ok: false };
  } finally { lock.releaseLock(); }
}

/* =====================================================================================
   نوافذ صغيرة من القائمة
   ===================================================================================== */
function showDashboardLink() {
  var link = dashLink_(), ui = SpreadsheetApp.getUi();
  if (!link) { ui.alert("لسه مفيش رابط", "انشر السكربت كـ Web app، وحط الرابط (/exec) في «الإعدادات» ← «رابط الويب آب (/exec)»، وبعدين جرّب تاني.", ui.ButtonSet.OK); return; }
  var html = '<div dir="rtl" style="font-family:Tahoma,Arial;font-size:14px"><p>افتح الرابط ده على موبايلك أو الكمبيوتر، وضيفه للشاشة الرئيسية. اللوحة بتتحدث لوحدها كل 15 ثانية.</p>'
    + '<textarea id="l" readonly style="width:100%;height:84px;direction:ltr;font-size:12px">' + esc_(link) + '</textarea>'
    + '<p><button onclick="var t=document.getElementById(\'l\');t.select();document.execCommand(\'copy\');this.textContent=\'✓ اتنسخ\'">نسخ الرابط</button> '
    + '<a href="' + esc_(link) + '" target="_blank">فتح اللوحة ↗</a></p><p style="color:#b42318;font-size:12px">🔒 الرابط فيه مفتاح اللوحة — ما تبعتهوش لحد غير المسؤولين. لو اتسرب: «تغيير مفتاح لوحة المتابعة».</p></div>';
  ui.showModalDialog(HtmlService.createHtmlOutput(html).setWidth(520).setHeight(300), "📊 رابط لوحة المتابعة");
}
function rotateViewKey() {
  var ui = SpreadsheetApp.getUi();
  if (ui.alert("تغيير مفتاح اللوحة", "الرابط القديم هيبطل يشتغل. متابعة؟", ui.ButtonSet.YES_NO) !== ui.Button.YES) return;
  props_().setProperty("VIEW_KEY", rand_(32)); refreshToday_(true); showDashboardLink();
}
function testEmail() {
  var S = settings_(), ui = SpreadsheetApp.getUi();
  if (!S.emails.length) { ui.alert("اكتب البريد في «الإعدادات» ← «بريد التنبيهات» الأول."); return; }
  MailApp.sendEmail({ to: S.emails.join(","), subject: "✅ AR | تجربة تنبيه", htmlBody: '<div dir="rtl" style="font-family:Tahoma,Arial">✓ التنبيهات شغالة. أي غياب أو طلب رأي أو ضعف استجابة متكرر هيوصلك هنا فوراً.</div>', name: "AR — المتابعة اللحظية" });
  ui.alert("✓ اتبعت بريد تجربة إلى: " + S.emails.join(", "));
}
function showAbout() {
  SpreadsheetApp.getUi().alert(ARLS.name + " v" + ARLS.version, "استقبال جلسات AR Session Tracker لحظياً + لوحة متابعة وتنبيهات.\n\n" + ARLS.sig + "\n" + ARLS.ip, SpreadsheetApp.getUi().ButtonSet.OK);
}
