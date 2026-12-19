/* C3 sheet unit tests (U1–U11 in tests/expectations/c3.md). Runs Code.gs in the Apps Script emulator (gas_mock.js), fake data only.
   Usage: node test_gas_c3.js <dir of Code.gs> <out.json>
   On the 1.0.0 script the C3 rows are expected to fail (no match/stored/checks) — that run is recorded as the "before" evidence. */
"use strict";
const vm = require("vm"), fs = require("fs"), path = require("path");
const { makeContext, sheetDump, fmtDate } = require(path.join(__dirname, "..", "lab", "harness", "gas_mock.js"));
const DIR = process.argv[2], OUT = process.argv[3] || "/tmp/test-gas-c3.json";
const R = { dir: DIR, started: new Date().toISOString(), tests: [] };
function ok(name, cond, detail) { R.tests.push({ name, pass: !!cond, detail: detail === undefined ? null : detail }); console.log((cond ? "  ✓ " : "  ✗ ") + name + (cond ? "" : "  " + JSON.stringify(detail).slice(0, 400))); }
function fresh() {
  const ctx = makeContext(DIR, { execUrl: "https://script.google.com/macros/s/AKfycbTEST_DEPLOYMENT_ID_0123456789/exec" }); ctx.setup();
  const pr = ctx.createPairing({ specialist: "أ/ اختبار C3 (وهمي)", centerId: "nextstep" });
  const tok = JSON.parse(Buffer.from(pr.code.slice(4).replace(/-/g, "+").replace(/_/g, "/"), "base64").toString("utf8")).t;
  const post = (dev, sessions, extra) => JSON.parse(ctx.doPost({ postData: { contents: JSON.stringify(Object.assign({ format: "ar.session-sync", v: 1, kind: "sessions", token: tok, device: { id: dev }, app: { version: "test" }, sessions }, extra || {})) } }).getContent());
  const sess = () => JSON.stringify(sheetDump(ctx)["الجلسات"]);
  return { ctx, post, sess };
}
const S = (id, rev, upd, notes) => ({ id, rev, date: "2026-12-10", time: "10:00", attendance: "present", updatedAt: upd, notes: notes || "ملاحظة (وهمي)", childId: "ar:c3:k1", childCode: "NS-K1", childName: "طفل اختبار (وهمي)", activities: [{ ref: "1", title: "نشاط (وهمي)", response: 2 }] });
const T1 = "2026-12-10T10:00:00.120Z", T2 = "2026-12-10T10:00:07.450Z";

// U1 insert
{ const { post } = fresh(); const r = post("dev-A", [S("s-u1", 2, T1)]); const a = r.acks[0];
  ok("U1 insert: inserted, match true, stored.rev, stored.mine, sync.api 2", a.status === "inserted" && a.match === true && a.stored && a.stored.rev === 2 && a.stored.mine === true && a.stored.upd === "2026-12-10 10:00:00" && r.sync && r.sync.api === 2, r); }
// U2 resend same stamp
{ const { post, sess } = fresh(); post("dev-A", [S("s-u2", 2, T1)]); const before = sess(); const r = post("dev-A", [S("s-u2", 2, T1)]); const a = r.acks[0];
  ok("U2 resend same stamp: same, match true, sessions sheet unchanged", a.status === "same" && a.match === true && sess() === before, a); }
// U3 same rev, other stamp, other device
{ const { post, sess } = fresh(); post("dev-A", [S("s-u3", 2, T1, "نسخة A (وهمي)")]); const before = sess(); const r = post("dev-B", [S("s-u3", 2, T2, "نسخة B (وهمي)")]); const a = r.acks[0];
  ok("U3 same rev other stamp: same, match false, stored = A's stamp, mine false, nothing written", a.status === "same" && a.match === false && a.stored.upd === "2026-12-10 10:00:00" && a.stored.mine === false && a.serverRev === 2 && sess() === before, a); }
// U4 older
{ const { post } = fresh(); post("dev-A", [S("s-u4", 3, T2)]); const a = post("dev-B", [S("s-u4", 2, T1)]).acks[0];
  ok("U4 older: older, match false, stored.rev 3", a.status === "older" && a.match === false && a.stored.rev === 3 && a.serverRev === 3, a); }
// U5 empty stamps
{ const { post } = fresh(); post("dev-A", [S("s-u5a", 1, "")]); const a = post("dev-A", [S("s-u5a", 1, T1)]).acks[0];
  post("dev-A", [S("s-u5b", 1, T1)]); const b = post("dev-A", [S("s-u5b", 1, "")]).acks[0];
  ok("U5 empty stamp stored or incoming: match null", a.status === "same" && a.match === null && b.status === "same" && b.match === null, { a, b }); }
// U6 stored stamp held as a Date value (real Sheets can return a Date if the column format was changed by hand)
{ const { ctx, post } = fresh(); post("dev-A", [S("s-u6", 2, T1)]);
  const sh = ctx.__state.ss.getSheetByName("الجلسات"), head = sh.dump()[0], c = head.indexOf("آخر تعديل (الجهاز)") + 1, r = 2;
  const inst = Date.UTC(2026, 11, 10, 8, 30, 15); sh.cells.set(r + ":" + c, vm.runInContext("new Date(" + inst + ")", ctx));
  const tz = ctx.__state.ss.getSpreadsheetTimeZone(), txt = fmtDate(new Date(inst), tz, "yyyy-MM-dd HH:mm:ss");
  const same = post("dev-A", [S("s-u6", 2, txt.replace(" ", "T") + ".000Z")]).acks[0], other = post("dev-A", [S("s-u6", 2, txt.slice(0, 17) + "59")]).acks[0];
  ok("U6 Date-valued stamp compared as yyyy-MM-dd HH:mm:ss in the sheet time zone", same.match === true && other.match === false, { tz, txt, same, other }); }
// U7 verify (read-only)
{ const { post, sess } = fresh(); post("dev-A", [S("s-u7a", 2, T1), S("s-u7b", 3, T1), S("s-u7c", 1, T1)]); const before = sess();
  const r = post("dev-A", [], { kind: "ping", verify: [{ id: "s-u7a", rev: 2, upd: T1 }, { id: "s-u7b", rev: 2, upd: T1 }, { id: "s-u7c", rev: 2, upd: T2 }, { id: "s-u7a", rev: 2, upd: T2 }, { id: "s-missing-1", rev: 1, upd: T1 }, { id: "x" }, null, "bad"] });
  const c = r.checks || [];
  ok("U7 verify: same copy / newer on sheet / device newer / other copy / missing; malformed skipped; sessions sheet unchanged",
    c.length === 5 && c[0].have === 2 && c[0].match === true && c[1].have === 3 && c[1].match === false && c[2].have === 1 && c[2].match === false && c[3].match === false && c[4].have === 0 && c[4].stored === null && sess() === before, c); }
// Duplicate rows must never yield a successful proof even if the last matches.
{ const {ctx,post}=fresh(); post("dev-A",[S("s-double",1,T1)]);
  const sh=ctx.__state.ss.getSheetByName("الجلسات");
  const row=sh.dump()[1]; sh.getRange(3,1,1,row.length).setValues([row]);
  const q=post("dev-A",[],{kind:"ping",verify:[{id:"s-double",rev:1,upd:T1}]}).checks[0];
  ok("D1 duplicate remote id cannot authorize purge", q.match===false && !q.stored,q); }
// U8 verify cap
{ const { post } = fresh(); const v = []; for (let i = 0; i < 60; i++) v.push({ id: "s-cap-" + i, rev: 1, upd: T1 }); const r = post("dev-A", [], { kind: "ping", verify: v });
  ok("U8 verify capped at 50", (r.checks || []).length === 50, (r.checks || []).length); }
// U9 mixed batch
{ const { post } = fresh(); post("dev-A", [S("s-u9m", 2, T1), S("s-u9x", 2, T1)]);
  const r = post("dev-B", [S("s-u9n", 1, T1), S("s-u9m", 2, T1), S("s-u9x", 2, T2), S("bad id!", 1, T1)]); const by = {}; r.acks.forEach(a => by[a.id] = a);
  ok("U9 mixed batch: inserted / same+match / same+mismatch / rejected (rejected unchanged {id,rev,status})",
    by["s-u9n"].status === "inserted" && by["s-u9m"].status === "same" && by["s-u9m"].match === true && by["s-u9x"].match === false && by["bad id!"].status === "rejected" && Object.keys(by["bad id!"]).sort().join() === "id,rev,status", r.acks); }
// U10 log row
{ const { ctx, post } = fresh(); post("dev-A", [S("s-u10", 2, T1)]); post("dev-B", [S("s-u10", 2, T2)]);
  const log = sheetDump(ctx)["السجل"] || [], last = log[log.length - 1] || [];
  ok("U10 log row counts «نفس الإصدار بنسخة مختلفة»", last.some(v => String(v).includes("نفس الإصدار بنسخة مختلفة")), last); }
// U11 response keys
{ const { post } = fresh(); const r = post("dev-A", [S("s-u11", 1, T1)]); const need = ["ok", "acks", "alerts", "serverTime", "pairing", "sheet", "app"];
  ok("U11 every 1.0.0 response key still present", need.every(k => k in r), Object.keys(r)); }

R.finished = new Date().toISOString(); R.passed = R.tests.filter(t => t.pass).length; R.total = R.tests.length;
fs.writeFileSync(OUT, JSON.stringify(R, null, 1)); console.log("C3 sheet unit tests: " + R.passed + "/" + R.total);
