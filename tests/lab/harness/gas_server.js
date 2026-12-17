/* Local stand-in for the deployed AR Live Sync web app (runs the real Code.gs in the Apps Script mock).
   Mirrors Google's flow: POST /macros/s/<id>/exec → 302 → GET script.googleusercontent.com/macros/echo → JSON (+ CORS *).
   Test-only extras: /dash (dashboard with a google.script.run shim), /__rpc, /__admin.
   Usage: node gas_server.js <port> <dirOfCode.gs> */
"use strict";
const http = require("http"), url = require("url");
const { makeContext, sheetDump, formulaHits } = require("./gas_mock");
const PORT = +process.argv[2] || 8790, DIR = process.argv[3] || "/home/claude/work/sys/live-sync";
let ctx = null, mode = "ok", echoes = new Map(), seq = 0, posts = [];
function reset(opts) { ctx = makeContext(DIR, Object.assign({ execUrl: "https://script.google.com/macros/s/AKfycbTEST_DEPLOYMENT_ID_0123456789/exec" }, opts || {})); ctx.setup(); echoes.clear(); posts = []; mode = "ok"; }
reset();
const CORS = { "Access-Control-Allow-Origin": "*" };
const SHIM = `<script>/* test-only shim for google.script.run (HtmlService) */
window.google={script:{host:{close(){}},run:(function(){function mk(s,f){return new Proxy({},{get(t,n){
 if(n==="withSuccessHandler")return h=>mk(h,f);if(n==="withFailureHandler")return h=>mk(s,h);
 return(...a)=>{fetch("/__rpc",{method:"POST",body:JSON.stringify({fn:n,args:a})}).then(r=>r.json()).then(j=>{if(j.error){f&&f(new Error(j.error))}else s&&s(j.result)}).catch(e=>f&&f(e))}}})}return mk(null,null)})()}};</script>`;
function body(req) { return new Promise(r => { let b = ""; req.on("data", c => b += c); req.on("end", () => r(b)); }); }
function send(res, code, obj, headers, type) { res.writeHead(code, Object.assign({ "Content-Type": type || "application/json; charset=utf-8" }, headers || {})); res.end(typeof obj === "string" ? obj : JSON.stringify(obj)); }
http.createServer(async (req, res) => {
  const u = url.parse(req.url, true);
  try {
    if (req.method === "OPTIONS") { send(res, 405, "preflight not supported (like Apps Script)", CORS, "text/plain"); return; }
    if (/^\/macros\/s\/[\w-]+\/exec$/.test(u.pathname)) {
      if (req.method === "POST") {
        const b = await body(req); posts.push({ at: Date.now(), len: b.length, ct: req.headers["content-type"] || "" });
        if (mode === "down") { send(res, 503, "<html><body>Service unavailable</body></html>", CORS, "text/html"); return; }
        if (mode === "html") { send(res, 200, "<!DOCTYPE html><html><body>Sign in – Google Accounts</body></html>", CORS, "text/html"); return; }
        if (mode === "slow") await new Promise(r => setTimeout(r, 40000));
        /* (C3) slow1: this one request waits longer than the client timeout (later requests are served at once) — a request that lands after the client gave up */
        if (mode === "slow1") { mode = "ok"; await new Promise(r => setTimeout(r, 40000)); }
        let out = ctx.doPost({ postData: { contents: b, type: req.headers["content-type"] } }).getContent();
        /* (C3) storeerr: the sheet stored the request, then this one reply is an error (Apps Script failing after the write) */
        if (mode === "storeerr") { mode = "ok"; out = JSON.stringify({ ok: false, error: "SERVER", message: "خطأ في الخادم (محاكاة بعد الحفظ)" }); }
        const k = "k" + (++seq); echoes.set(k, out);
        send(res, 302, "", Object.assign({ Location: "https://script.googleusercontent.com/macros/echo?user_content_key=" + k + "&lib=MOCK" }, CORS), "text/html"); return;
      }
      const out = ctx.doGet({ parameter: u.query });
      send(res, 200, out.getContent(), CORS, "text/html; charset=utf-8"); return;
    }
    if (u.pathname === "/macros/echo") { const v = echoes.get(u.query.user_content_key); if (!v) { send(res, 404, "{}", CORS); return; } send(res, 200, v, CORS); return; }
    if (u.pathname === "/dash") { let h = ctx.doGet({ parameter: { view: "live", k: u.query.k || "" } }).getContent(); h = h.replace("<head>", "<head>" + SHIM); send(res, 200, h, {}, "text/html; charset=utf-8"); return; }
    if (u.pathname === "/__rpc") { const j = JSON.parse(await body(req)); try { send(res, 200, { result: ctx[j.fn].apply(null, j.args || []) }); } catch (e) { send(res, 200, { error: e.message }); } return; }
    if (u.pathname === "/__admin") {
      const j = JSON.parse(await body(req) || "{}");
      if (j.op === "reset") { reset(j.opts); send(res, 200, { ok: true }); return; }
      if (j.op === "mode") { mode = j.mode; send(res, 200, { ok: true, mode }); return; }
      /* (C3) swap the script under the same spreadsheet state (in-place upgrade / rollback of the deployed script) */
      if (j.op === "swapcode") { ctx = makeContext(j.dir || DIR, Object.assign({ execUrl: "https://script.google.com/macros/s/AKfycbTEST_DEPLOYMENT_ID_0123456789/exec" }, j.opts || {}), ctx.__state); send(res, 200, { ok: true, version: ctx.ARLS && ctx.ARLS.version }); return; }
      if (j.op === "pair") { send(res, 200, ctx.createPairing(j.form || { specialist: "أ/ سارة", centerId: "nextstep" })); return; }
      if (j.op === "call") { send(res, 200, { result: ctx[j.fn].apply(null, j.args || []) }); return; }
      if (j.op === "state") { send(res, 200, { sheets: sheetDump(ctx), mails: ctx.__state.mails.map(m => ({ to: m.to, subject: m.subject })), formulaHits: formulaHits(ctx), viewKey: ctx.__state.props.get("VIEW_KEY"), posts }); return; }
      send(res, 400, { error: "op?" }); return;
    }
    send(res, 404, { error: "not found" });
  } catch (e) { send(res, 500, { error: String(e && e.stack || e) }); }
}).listen(PORT, "127.0.0.1", () => console.log("gas mock server on", PORT));
