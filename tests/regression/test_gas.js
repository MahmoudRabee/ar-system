/* Unit tests for AR Live Sync (Code.gs) running in the Apps Script mock.
   Usage: node test_gas.js [dirOfCode.gs]  → prints ✓/✗ lines and writes results JSON next to it. */
"use strict";
const { makeContext, sheetDump, formulaHits, fmtDate } = require("./gas_mock");
const DIR = process.argv[2] || "/home/claude/work/sys/live-sync";
const OUT = process.argv[3] || "/home/claude/work/out/test-results-livesync.json";
const R = {}; let pass = 0, fail = 0;
function ok(name, cond, info) { R[name] = { pass: !!cond, info: info === undefined ? null : info }; cond ? pass++ : fail++; console.log((cond ? "  ✓ " : "  ✗ ") + name + (info === undefined ? "" : "  → " + JSON.stringify(info).slice(0, 260))); }
const today = fmtDate(new Date(), "Africa/Cairo", "yyyy-MM-dd");
const shift = k => { const d = new Date(today + "T12:00:00Z"); d.setUTCDate(d.getUTCDate() + k); return d.toISOString().slice(0, 10); };
function post(ctx, body) { const out = ctx.doPost({ postData: { contents: typeof body === "string" ? body : JSON.stringify(body) } }); return JSON.parse(out.getContent()); }
function tokenOf(code) { return JSON.parse(Buffer.from(code.slice(4).replace(/-/g, "+").replace(/_/g, "/"), "base64").toString("utf8")); }
let seq = 0;
function sess(o) {
  seq++;
  return Object.assign({ id: "s-test-" + seq, rev: 1, del: 0, childId: "ar:nextstep:kid1", childCode: "NS-KID1", childName: "سليم", centerId: "nextstep", centerName: "NextStep",
    specialist: "أ/ سارة", date: today, time: "09:" + String(10 + seq % 40).padStart(2, "0"), durationMin: 45, attendance: "present", phase: "1 · المعالجة العامة", perWeek: 3,
    domain: "sensory-integration", domainLabel: "التكامل الحسي", scaleMax: 3,
    activities: [{ ref: "1", title: "كرة القماش", response: 3, respLabel: "جيدة", respSym: "✓", assistLabel: "مستقل", note: "" },
                 { ref: "8", title: "مرجيحة الأستك", response: 2, respLabel: "متوسطة", respSym: "○", assistLabel: "", note: "" },
                 { ref: "12", title: "المشي على الخط", response: 1, respLabel: "ضعيفة", respSym: "✗", assistLabel: "", note: "" }],
    notes: "", behavior: "", difficulties: "", next: "", flag: false, legacy: false, createdAt: new Date().toISOString(), updatedAt: new Date().toISOString(), appVersion: "1.2.0" }, o || {});
}
function body(token, sessions, extra) { return Object.assign({ format: "ar.session-sync", v: 1, kind: sessions ? "sessions" : "ping", token, app: { name: "AR Session Tracker", version: "1.2.0" },
  device: { id: "dev-test01", specialist: "أ/ سارة", centerId: "nextstep", centerName: "NextStep" }, sentAt: new Date().toISOString(),
  stats: { pending: 0, sessionsToday: 2, lastExternalAt: new Date().toISOString(), children: 9, standalone: true, persisted: true }, sessions: sessions || [] }, extra || {}); }
const rowsOf = (ctx, name) => { const d = sheetDump(ctx)[name] || []; return { head: d[0] || [], rows: d.slice(1) }; };
const col = (t, h) => t.head.indexOf(h);

console.log("[GAS] setup & pairing");
const ctx = makeContext(DIR);
ctx.setup();
const names = ctx.__state.ss.sheets.map(s => s.name);
ok("G1 setup creates all sheets", ["الجلسات", "الأنشطة", "الأطفال", "التنبيهات", "الأجهزة", "لوحة اليوم", "الإعدادات", "السجل"].every(n => names.includes(n)), names);
ok("G2 timezone Cairo + view key + 2 triggers", ctx.__state.ss.tz === "Africa/Cairo" && /^[0-9a-f]{32}$/.test(ctx.__state.props.get("VIEW_KEY")) && ctx.__state.triggers.map(t => t.fn).sort().join() === "dailyDigest,hourly",
  { tz: ctx.__state.ss.tz, triggers: ctx.__state.triggers.map(t => [t.fn, t.spec]) });
const set = rowsOf(ctx, "الإعدادات");
ok("G3 settings defaulted (owner email as alert recipient)", set.rows.some(r => r[0] === "بريد التنبيهات" && r[1] === "supervisor@example.org") && set.rows.length === 10, set.rows.map(r => r[0]));
ctx.setup(); /* idempotent */
ok("G4 setup is idempotent (no duplicate settings / sheets)", rowsOf(ctx, "الإعدادات").rows.length === 10 && ctx.__state.ss.sheets.length === names.length && ctx.__state.triggers.length === 2);
const pr = ctx.createPairing({ specialist: "أ/ سارة", centerId: "nextstep", centerName: "" });
const P = tokenOf(pr.code);
ok("G5 pairing code: AR1.<base64url JSON> with exec url, token, center, specialist, owner", pr.code.startsWith("AR1.") && P.u === "https://script.google.com/macros/s/TEST_DEPLOYMENT/exec" && P.t.length === 40 && P.c.id === "nextstep" && P.c.n === "NextStep" && P.s === "أ/ سارة" && P.o === "supervisor@example.org",
  { len: pr.code.length, c: P.c, s: P.s });
ok("G6 only a SHA-256 fingerprint of the token is stored", [...ctx.__state.props.keys()].some(k => k.startsWith("PAIR_")) && ![...ctx.__state.props.entries()].some(([k, v]) => k.includes(P.t) || v.includes(P.t)));
const T = P.t;

console.log("[GAS] ingest");
let r = post(ctx, body(T));
ok("G7 ping with valid token → ok + pairing echo + device row", r.ok && r.pairing.specialist === "أ/ سارة" && rowsOf(ctx, "الأجهزة").rows.length === 1, r);
r = post(ctx, body("x".repeat(40)));
ok("G8 invalid token → AUTH (nothing written)", !r.ok && r.error === "AUTH" && rowsOf(ctx, "الجلسات").rows.length === 0, r);
ok("G9 malformed JSON / wrong format rejected", post(ctx, "{oops").error === "BAD_JSON" && post(ctx, { format: "x" }).error === "BAD_FORMAT");
const s1 = sess(), s2 = sess({ childId: "ar:mustafa:kid2", childCode: "MU-KID2", childName: "ليلى", centerId: "mustafa", centerName: "مركز المصطفى" });
r = post(ctx, body(T, [s1, s2]));
let S = rowsOf(ctx, "الجلسات");
ok("G10 two new sessions → 2 rows, acks inserted", r.ok && r.acks.length === 2 && r.acks.every(a => a.status === "inserted") && S.rows.length === 2, r.acks);
const iAvg = col(S, "المتوسط ٪"), iId = col(S, "معرف الجلسة"), iRev = col(S, "الإصدار"), iSt = col(S, "الحالة"), iDate = col(S, "التاريخ");
ok("G11 server-side scoring: ✓1 ○1 ✗1 of 3 → 67%", S.rows[0][iAvg] === 67 && S.rows[0][col(S, "✓")] === 1 && S.rows[0][col(S, "○")] === 1 && S.rows[0][col(S, "✗")] === 1, S.rows[0][iAvg]);
ok("G12 date kept as literal text (no auto date conversion)", S.rows[0][iDate] === today && typeof S.rows[0][iDate] === "string");
ok("G13 activities sheet: 3 rows per session, current=نعم", rowsOf(ctx, "الأنشطة").rows.length === 6 && rowsOf(ctx, "الأنشطة").rows.every(x => x[2] === "نعم"));
r = post(ctx, body(T, [s1, s2]));
ok("G14 resend same sessions (retry) → no duplicate rows, acks 'same'", rowsOf(ctx, "الجلسات").rows.length === 2 && r.acks.every(a => a.status === "same") && rowsOf(ctx, "الأنشطة").rows.length === 6, r.acks.map(a => a.status));
const s1b = Object.assign({}, s1, { rev: 2, notes: "عدّلت الملاحظة", activities: s1.activities.slice(0, 2) });
r = post(ctx, body(T, [s1b]));
S = rowsOf(ctx, "الجلسات"); const A = rowsOf(ctx, "الأنشطة");
const row1 = S.rows.find(x => x[iId] === s1.id);
ok("G15 edited session (rev 2) updates the same row in place", r.acks[0].status === "updated" && S.rows.length === 2 && row1[iRev] === 2 && row1[col(S, "ملاحظة الجلسة")] === "عدّلت الملاحظة", r.acks);
ok("G16 old activity rows kept but marked حالي=لا; new rev rows added", A.rows.filter(x => x[0] === s1.id && x[2] === "لا").length === 3 && A.rows.filter(x => x[0] === s1.id && x[2] === "نعم").length === 2);
r = post(ctx, body(T, [s1]));
ok("G17 older rev arriving late is ignored (acked as older)", r.acks[0].status === "older" && rowsOf(ctx, "الجلسات").rows.find(x => x[iId] === s1.id)[iRev] === 2, r.acks);
r = post(ctx, body(T, [Object.assign({}, s2, { rev: 2, del: 1 })]));
ok("G18 delete → row marked محذوفة (not removed)", rowsOf(ctx, "الجلسات").rows.find(x => x[iId] === s2.id)[iSt] === "محذوفة" && rowsOf(ctx, "الجلسات").rows.length === 2);

console.log("[GAS] safety");
const evil = sess({ childName: "=IMPORTXML(\"http://x\",\"//a\")", notes: "+cmd|' /C calc'!A0", behavior: "-2+3", difficulties: "@SUM(A1)", activities: [{ ref: "1", title: "=HYPERLINK(\"http://evil\",\"x\")", response: 0, respLabel: "رفض", respSym: "⊘", note: "=1+1" }] });
r = post(ctx, body(T, [evil]));
const hits = formulaHits(ctx);
ok("G19 formula injection: no device string ever stored as a formula", r.ok && hits.length === 0, hits.slice(0, 3));
const evRow = rowsOf(ctx, "الجلسات").rows.find(x => x[iId] === evil.id);
ok("G20 …and the text is kept literally", evRow && evRow[col(S, "اسم الطفل")].startsWith("=IMPORTXML") && evRow[col(S, "ملاحظة الجلسة")].startsWith("+cmd"));
const huge = sess({ notes: "ن".repeat(50000), id: "s-huge-1" });
r = post(ctx, body(T, [huge, { id: "bad id with spaces", rev: 1 }, { id: "<script>", rev: 1 }]));
ok("G21 oversized text clipped; invalid ids rejected without breaking the batch", r.ok && r.acks.find(a => a.id === "s-huge-1").status === "inserted" && rowsOf(ctx, "الجلسات").rows.find(x => x[iId] === "s-huge-1")[col(S, "ملاحظة الجلسة")].length === 2000 && r.acks.filter(a => a.status === "rejected").length === 2, r.acks.map(a => a.status));
const big = []; for (let i = 0; i < 60; i++) big.push(sess({ id: "s-bulk-" + i, date: shift(-30), childId: "ar:nextstep:bulk" + (i % 5), childName: "طفل " + (i % 5), legacy: true }));
r = post(ctx, body(T, big));
ok("G22 batch capped at 50 per request (client sends the rest next round)", r.acks.length === 50, r.acks.length);

console.log("[GAS] alerts");
ctx.__state.mails.length = 0;
const abs = sess({ attendance: "absent", activities: [], notes: "سفر" });
post(ctx, body(T, [abs]));
let AL = rowsOf(ctx, "التنبيهات");
ok("G23 absence today → alert row + one email", AL.rows.some(x => x[1].includes("غياب") && x[6] === abs.id) && ctx.__state.mails.length === 1 && /غياب/.test(ctx.__state.mails[0].subject), ctx.__state.mails.map(m => m.subject));
post(ctx, body(T, [Object.assign({}, abs, { rev: 2, notes: "سفر — تعديل" })]));
ok("G24 editing the absent session does not re-alert", rowsOf(ctx, "التنبيهات").rows.filter(x => x[6] === abs.id).length === 1 && ctx.__state.mails.length === 1);
post(ctx, body(T, [sess({ attendance: "absent", date: shift(-20), activities: [] })]));
ok("G25 old sessions (restore / late sync) never alert", rowsOf(ctx, "التنبيهات").rows.length === AL.rows.length);
const fl = sess({ flag: true, notes: "الطفل رفض كل الأنشطة النهارده" });
post(ctx, body(T, [fl]));
AL = rowsOf(ctx, "التنبيهات");
ok("G26 «أحتاج رأي المشرف» flag → alert with the note", AL.rows.some(x => x[6] === fl.id && x[1].includes("رأي المشرف") && x[5].includes("رفض كل الأنشطة")));
const weak = n => sess({ childId: "ar:nextstep:weak", childCode: "NS-WEAK", childName: "عمر", time: "1" + n + ":00", activities: [{ ref: "3", title: "لف بالملاءة", response: 1, respLabel: "ضعيفة", respSym: "✗" }, { ref: "4", title: "بحر الكور", response: 0, respLabel: "رفض", respSym: "⊘" }] });
post(ctx, body(T, [weak(0)])); post(ctx, body(T, [weak(1)]));
const nW0 = rowsOf(ctx, "التنبيهات").rows.filter(x => x[1].includes("ضعف")).length;
const w3 = weak(2); post(ctx, body(T, [w3]));
const W = rowsOf(ctx, "التنبيهات").rows.filter(x => x[1].includes("ضعف"));
ok("G27 3 consecutive weak sessions → exactly one weak-response alert (not before the 3rd)", nW0 === 0 && W.length === 1 && W[0][6] === w3.id, W.map(x => x[5]));
const KI = rowsOf(ctx, "الأطفال"), kw = KI.rows.find(x => x[0] === "ar:nextstep:weak");
ok("G28 children summary updated (count, last avg, phase)", kw && kw[col(KI, "عدد الجلسات")] === 3 && kw[col(KI, "آخر متوسط ٪")] === 17, kw);
ctx.__state.quota = 0; const fl2 = sess({ flag: true });
r = post(ctx, body(T, [fl2]));
ok("G29 mail quota exhausted → session still saved, alert row marked تعذّر", r.ok && rowsOf(ctx, "التنبيهات").rows.find(x => x[6] === fl2.id)[7] === "تعذّر");
ctx.__state.quota = 100;

console.log("[GAS] pairing management");
const pr2 = ctx.createPairing({ specialist: "أ/ منى", centerId: "", centerName: "مركز النور" });
ok("G30 custom center gets a stable id", tokenOf(pr2.code).c.n === "مركز النور" && /^c-[0-9a-f]{6}$/.test(tokenOf(pr2.code).c.id), tokenOf(pr2.code).c);
const L = ctx.listPairings();
ok("G31 list pairings (no tokens exposed)", L.length === 2 && L.every(x => !JSON.stringify(x).includes(P.t)) && L.find(x => x.specialist === "أ/ سارة").lastSeen, L);
ctx.revokePairing(L.find(x => x.specialist === "أ/ سارة").id);
r = post(ctx, body(T, [sess()]));
ok("G32 revoked code → AUTH immediately", !r.ok && r.error === "AUTH");
const T2 = tokenOf(pr2.code).t;
ok("G33 other specialist still works", post(ctx, body(T2, [sess({ centerId: "", centerName: "" })])).ok);
const noUrl = makeContext(DIR, { execUrl: "https://script.google.com/macros/s/X/dev" }); noUrl.setup();
let threw = ""; try { noUrl.createPairing({ specialist: "x", centerId: "nextstep" }); } catch (e) { threw = e.message; }
ok("G34 no /exec url yet → clear Arabic error instead of a broken code", /رابط الويب آب/.test(threw), threw);

console.log("[GAS] dashboard & digest");
const K = ctx.__state.props.get("VIEW_KEY");
const D = ctx.liveData(K);
ok("G35 liveData: KPIs per center + feed + alerts + devices", D.ok && D.kpis.total.sessions >= 5 && D.kpis.centers.length >= 2 && D.feed.length > 0 && D.alerts.length >= 3 && D.devices.length === 1, { total: D.kpis.total, centers: D.kpis.centers.map(c => [c.center, c.sessions]) });
ok("G36 wrong key → refused", ctx.liveData("nope").ok === false && ctx.childData("nope", "x").ok === false);
const CD = ctx.childData(K, "ar:nextstep:weak");
ok("G37 childData: sessions newest first with current activities", CD.ok && CD.sessions.length === 3 && CD.sessions[0].acts.length === 2 && CD.child.childName === "عمر");
const key1 = D.alerts.find(a => a.state === "جديد").key;
ok("G38 resolve alert", ctx.resolveAlert(K, key1).ok && ctx.liveData(K).alerts.find(a => a.key === key1).state.startsWith("تمت المراجعة"));
const html = ctx.doGet({ parameter: { view: "live", k: K } }).getContent();
ok("G39 doGet live → dashboard page bound to the key", html.includes('data-k="' + K + '"') && html.includes("لوحة المتابعة اللحظية") && html.includes("google.script.run"));
ok("G40 doGet without key → no data leaked", !ctx.doGet({ parameter: { view: "live", k: "bad" } }).getContent().includes("سليم") && /AR Live Sync/.test(ctx.doGet({ parameter: {} }).getContent()));
ctx.__state.mails.length = 0; ctx.dailyDigest();
const dg = ctx.__state.mails[0] || {};
ok("G41 daily digest email (centers table + devices)", /ملخص يوم/.test(dg.subject || "") && /NextStep/.test(dg.htmlBody || "") && /أ\/ سارة/.test(dg.htmlBody || ""), dg.subject);
const TD = sheetDump(ctx)["لوحة اليوم"];
ok("G42 «لوحة اليوم» sheet written", TD && /لوحة اليوم/.test(TD[0][0]) && TD.some(r => r[0] === "الإجمالي"), TD && TD.slice(0, 6));
ok("G43 log sheet records auth failures and batches", rowsOf(ctx, "السجل").rows.some(x => x[3] === "auth") && rowsOf(ctx, "السجل").rows.some(x => /جديدة/.test(x[5])));
ok("G44 still no formula cells anywhere after everything", formulaHits(ctx).length === 0, formulaHits(ctx).slice(0, 2));
ctx.__state.locked = true; r = post(ctx, body(T2, [sess()])); ctx.__state.locked = false;
ok("G45 busy lock → BUSY with retryAfter (client retries)", !r.ok && r.error === "BUSY" && r.retryAfter > 0);
const dlg = (() => { ctx.showAddSpecialist(); return ctx.__state.dialogs.pop(); })();
ok("G46 pairing dialog renders (template + QR lib)", dlg && /إنشاء كود الربط/.test(dlg.html) && /qrcode/.test(dlg.html) && /data-mode="add"/.test(dlg.html));

console.log(`\nRESULT: ${pass}/${pass + fail} passed`);
require("fs").writeFileSync(OUT, JSON.stringify(R, null, 1));
process.exit(fail ? 1 : 0);
