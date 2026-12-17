/* Minimal, behaviour-faithful mock of the Apps Script services used by AR Live Sync (Code.gs).
   Purpose: run the real Code.gs in Node (vm) for unit tests and as a local HTTP stand-in for the deployed web app.
   Faithful points that matter for correctness:
     - getRange outside the grid throws (like Sheets) → catches missing insertRows/insertColumns.
     - setValues on a cell NOT formatted "@" with a string starting = + - @ is recorded as a FORMULA (injection detector).
       A leading apostrophe is stripped (Sheets "force text" semantics).
     - Script lock is a real mutex across concurrent requests in the server. */
"use strict";
const vm = require("vm"), fs = require("fs"), path = require("path"), crypto = require("crypto");

function fmtDate(date, tz, f) {
  const d = date instanceof Date ? date : new Date(date);
  const parts = Object.fromEntries(new Intl.DateTimeFormat("en-GB", { timeZone: tz || "Africa/Cairo", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" })
    .formatToParts(d).map(p => [p.type, p.value]));
  return f.replace(/yyyy|MM|dd|HH|mm|ss/g, t => ({ yyyy: parts.year, MM: parts.month, dd: parts.day, HH: parts.hour, mm: parts.minute, ss: parts.second }[t]));
}
const A1 = c => { let s = ""; while (c > 0) { const m = (c - 1) % 26; s = String.fromCharCode(65 + m) + s; c = Math.floor((c - 1) / 26); } return s; };

class Range {
  constructor(sh, r, c, nr, nc) {
    if (r < 1 || c < 1 || nr < 1 || nc < 1 || r + nr - 1 > sh.maxRows || c + nc - 1 > sh.maxCols)
      throw new Error(`The coordinates of the range are outside the dimensions of the sheet. (${sh.name} r${r} c${c} ${nr}x${nc} grid ${sh.maxRows}x${sh.maxCols})`);
    Object.assign(this, { sh, r, c, nr, nc });
  }
  getValues() { const o = []; for (let i = 0; i < this.nr; i++) { const row = []; for (let j = 0; j < this.nc; j++) { const v = this.sh.cells.get((this.r + i) + ":" + (this.c + j)); row.push(v === undefined ? "" : (v && v.formula ? v.formula : v)); } o.push(row); } return o; }
  getValue() { return this.getValues()[0][0]; }
  setValues(vals) {
    if (!Array.isArray(vals) || vals.length !== this.nr || vals.some(r => !Array.isArray(r) || r.length !== this.nc)) throw new Error(`setValues: dimensions ${vals.length}x${(vals[0] || []).length} != ${this.nr}x${this.nc}`);
    vals.forEach((row, i) => row.forEach((v, j) => this.sh._put(this.r + i, this.c + j, v)));
    return this;
  }
  setValue(v) { for (let i = 0; i < this.nr; i++) for (let j = 0; j < this.nc; j++) this.sh._put(this.r + i, this.c + j, v); return this; }
  setNumberFormat(f) { for (let i = 0; i < this.nr; i++) for (let j = 0; j < this.nc; j++) this.sh.fmts.set((this.r + i) + ":" + (this.c + j), f); return this; }
  setNumberFormats(fs2) { fs2.forEach((row, i) => row.forEach((f, j) => this.sh.fmts.set((this.r + i) + ":" + (this.c + j), f))); return this; }
  getA1Notation() { return A1(this.c) + this.r + (this.nr > 1 || this.nc > 1 ? ":" + A1(this.c + this.nc - 1) + (this.r + this.nr - 1) : ""); }
}
["setFontWeight", "setBackground", "setFontColor", "setHorizontalAlignment", "setWrap", "setFontSize", "setVerticalAlignment", "setBorder"].forEach(m => { Range.prototype[m] = function () { return this; }; });

class Sheet {
  constructor(name) { this.name = name; this.cells = new Map(); this.fmts = new Map(); this.maxRows = 1000; this.maxCols = 26; this.formulaHits = []; }
  _put(r, c, v) {
    const k = r + ":" + c, f = this.fmts.get(k) || this.colFmt(c, r);
    if (v === null || v === undefined) v = "";
    if (typeof v === "string") {
      if (f === "@") { /* نص عادي — حرفي */ }
      else if (v.startsWith("'")) v = v.slice(1);
      else if (/^[=+\-@]/.test(v) && v.length > 1) { this.formulaHits.push({ r, c, v }); v = { formula: v }; }
    }
    if (v === "") this.cells.delete(k); else this.cells.set(k, v);
  }
  colFmt(c, r) { return this.fmts.get("col:" + c); }
  getName() { return this.name; }
  getLastRow() { let m = 0; for (const k of this.cells.keys()) { const r = +k.split(":")[0]; if (r > m) m = r; } return m; }
  getLastColumn() { let m = 0; for (const k of this.cells.keys()) { const c = +k.split(":")[1]; if (c > m) m = c; } return m; }
  getMaxRows() { return this.maxRows; } getMaxColumns() { return this.maxCols; }
  insertRowsAfter(after, n) { this.maxRows += n; return this; }
  insertColumnsAfter(after, n) { this.maxCols += n; return this; }
  getRange(r, c, nr, nc) { if (typeof r === "string") throw new Error("A1 ranges not used by Code.gs"); return new Range(this, r, c, nr || 1, nc || 1); }
  getDataRange() { return new Range(this, 1, 1, Math.max(1, this.getLastRow()), Math.max(1, this.getLastColumn())); }
  deleteRows(start, n) {
    const nc = new Map(), nf = new Map();
    for (const [k, v] of this.cells) { const [r, c] = k.split(":").map(Number); if (r < start) nc.set(k, v); else if (r >= start + n) nc.set((r - n) + ":" + c, v); }
    for (const [k, v] of this.fmts) { if (k.startsWith("col:")) { nf.set(k, v); continue; } const [r, c] = k.split(":").map(Number); if (r < start) nf.set(k, v); else if (r >= start + n) nf.set((r - n) + ":" + c, v); }
    this.cells = nc; this.fmts = nf; this.maxRows -= n; return this;
  }
  clear() { this.cells.clear(); this.fmts.clear(); return this; }
  clearContents() { this.cells.clear(); return this; }
  dump() { const lr = this.getLastRow(), lc = this.getLastColumn(); return lr && lc ? new Range(this, 1, 1, lr, lc).getValues() : []; }
}
["setRightToLeft", "setFrozenRows", "setColumnWidth", "setTabColor", "autoResizeColumns", "setConditionalFormatRules", "hideSheet", "activate"].forEach(m => { Sheet.prototype[m] = function () { return this; }; });

class Spreadsheet {
  constructor(name) { this.name = name; this.sheets = []; this.tz = "UTC"; const s = new Sheet("Sheet1"); this.sheets.push(s); }
  getSheetByName(n) { return this.sheets.find(s => s.name === n) || null; }
  insertSheet(n, idx) { if (this.getSheetByName(n)) throw new Error("sheet exists: " + n); const s = new Sheet(n); if (idx === 0) this.sheets.unshift(s); else this.sheets.push(s); return s; }
  getSheets() { return this.sheets.slice(); }
  deleteSheet(sh) { if (this.sheets.length < 2) throw new Error("last sheet"); this.sheets = this.sheets.filter(x => x !== sh); }
  getName() { return this.name; }
  getUrl() { return "https://docs.google.com/spreadsheets/d/MOCK/edit"; }
  setSpreadsheetTimeZone(t) { this.tz = t; } getSpreadsheetTimeZone() { return this.tz; }
  toast() { }
}

function compileTemplate(src) {
  const parts = src.split(/(<\?!?=?[\s\S]*?\?>)/);
  let code = "var __o='';\n";
  for (const p of parts) {
    if (!p) continue;
    const m = p.match(/^<\?(!=|=)?([\s\S]*?)\?>$/);
    if (!m) { code += "__o+=" + JSON.stringify(p) + ";\n"; continue; }
    if (m[1] === "=") code += "__o+=__esc(" + m[2] + ");\n";
    else if (m[1] === "!=") code += "__o+=String(" + m[2] + ");\n";
    else code += m[2] + "\n";
  }
  code += "return __o;";
  return new Function("__t", "__esc", "with(__t){" + code + "}");
}
const htmlEsc = v => String(v == null ? "" : v).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
class HtmlOutput {
  constructor(c) { this.content = c; this.title = ""; this.meta = []; }
  getContent() { return this.content; } setTitle(t) { this.title = t; return this; } addMetaTag(n, c) { this.meta.push([n, c]); return this; }
  setXFrameOptionsMode() { return this; } setWidth() { return this; } setHeight() { return this; } setSandboxMode() { return this; }
}

function makeContext(dir, opts, keep) {
  opts = opts || {};
  /* (C3) keep = the state of a running context: same spreadsheet, properties and mail log, new script (in-place upgrade/rollback tests) */
  const state = keep || { ss: new Spreadsheet(opts.sheetName || "AR — متابعة الجلسات (تجربة)"), props: new Map(), cache: new Map(), mails: [], dialogs: [], alerts: [], triggers: [], locked: false, lockQueue: [], quota: opts.quota == null ? 100 : opts.quota, execUrl: opts.execUrl || "https://script.google.com/macros/s/TEST_DEPLOYMENT/exec" };
  const ui = { createMenu: () => { const m = { addItem: () => m, addSeparator: () => m, addToUi: () => { } }; return m; },
    alert: (...a) => { state.alerts.push(a); return "YES"; }, ButtonSet: { OK: "OK", YES_NO: "YES_NO" }, Button: { YES: "YES", NO: "NO" },
    showModalDialog: (h, t) => state.dialogs.push({ title: t, html: h.getContent() }), prompt: () => ({ getResponseText: () => "", getSelectedButton: () => "OK" }) };
  const sandbox = {
    console: { log() { }, warn: (...a) => { if (opts.verbose) console.warn(...a); }, error: (...a) => console.error(...a) },
    Session: { getScriptTimeZone: () => "Africa/Cairo", getEffectiveUser: () => ({ getEmail: () => opts.owner || "supervisor@example.org" }), getActiveUser: () => ({ getEmail: () => "" }) },
    Utilities: {
      formatDate: fmtDate, getUuid: () => crypto.randomUUID(), DigestAlgorithm: { SHA_256: "sha256" }, Charset: { UTF_8: "utf8" },
      computeDigest: (alg, s) => Array.from(crypto.createHash("sha256").update(String(s), "utf8").digest()).map(b => b > 127 ? b - 256 : b),
      base64EncodeWebSafe: (s) => Buffer.from(String(s), "utf8").toString("base64").replace(/\+/g, "-").replace(/\//g, "_"),
      sleep: () => { }
    },
    ContentService: { MimeType: { JSON: "application/json" }, createTextOutput: (s) => ({ content: s, mime: "text/plain", setMimeType(m) { this.mime = m; return this; }, getContent() { return this.content; } }) },
    PropertiesService: { getScriptProperties: () => ({
      getProperty: k => state.props.has(k) ? state.props.get(k) : null, setProperty(k, v) { state.props.set(k, String(v)); return this; },
      getProperties: () => Object.fromEntries(state.props), deleteProperty(k) { state.props.delete(k); return this; } }) },
    CacheService: { getScriptCache: () => ({ get: k => { const e = state.cache.get(k); return e && e.exp > Date.now() ? e.v : null; }, put: (k, v, s) => state.cache.set(k, { v, exp: Date.now() + (s || 600) * 1000 }), remove: k => state.cache.delete(k) }) },
    LockService: { getScriptLock: () => ({ held: false,
      tryLock(ms) { if (state.locked) return false; state.locked = true; this.held = true; return true; },
      waitLock(ms) { if (!this.tryLock(ms)) throw new Error("Lock timeout"); },
      releaseLock() { if (this.held) { state.locked = false; this.held = false; } }, hasLock() { return this.held; } }) },
    MailApp: { sendEmail: (o) => { if (state.quota < 1) throw new Error("quota"); state.quota--; state.mails.push(o); }, getRemainingDailyQuota: () => state.quota },
    SpreadsheetApp: { getActiveSpreadsheet: () => state.ss, getActive: () => state.ss, getUi: () => ui },
    ScriptApp: { getService: () => ({ getUrl: () => state.execUrl }), getProjectTriggers: () => state.triggers.slice(),
      deleteTrigger: (t) => { state.triggers = state.triggers.filter(x => x !== t); },
      newTrigger: (fn) => { const t = { fn, getHandlerFunction: () => fn, spec: {} }; const b = { timeBased: () => b, atHour: h => (t.spec.hour = h, b), everyDays: n => (t.spec.days = n, b), everyHours: n => (t.spec.hours = n, b), everyMinutes: n => (t.spec.minutes = n, b), inTimezone: z => (t.spec.tz = z, b), create: () => (state.triggers.push(t), t) }; return b; } },
    HtmlService: {
      XFrameOptionsMode: { DEFAULT: "DEFAULT", ALLOWALL: "ALLOWALL" },
      createHtmlOutput: (s) => new HtmlOutput(String(s || "")),
      createHtmlOutputFromFile: (n) => new HtmlOutput(fs.readFileSync(path.join(dir, n + ".html"), "utf8")),
      createTemplateFromFile: (n) => { const src = fs.readFileSync(path.join(dir, n + ".html"), "utf8"); const fn = compileTemplate(src); const t = {}; t.evaluate = () => new HtmlOutput(fn(t, htmlEsc)); return t; }
    }
  };
  sandbox.globalThis = sandbox;
  const ctx = vm.createContext(sandbox);
  vm.runInContext(fs.readFileSync(path.join(dir, "Code.gs"), "utf8"), ctx, { filename: "Code.gs" });
  ctx.__state = state;
  return ctx;
}
function sheetDump(ctx) { const o = {}; ctx.__state.ss.sheets.forEach(s => { o[s.name] = s.dump(); }); return o; }
function formulaHits(ctx) { return ctx.__state.ss.sheets.flatMap(s => s.formulaHits.map(h => Object.assign({ sheet: s.name }, h))); }
module.exports = { makeContext, sheetDump, formulaHits, fmtDate };
