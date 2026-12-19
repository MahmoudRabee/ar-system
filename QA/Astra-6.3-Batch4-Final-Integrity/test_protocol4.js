// Run from repository root. Both the spreadsheet and the pairing are ephemeral.
"use strict";
const {makeContext,sheetDump}=require(process.cwd()+"/tests/lab/harness/gas_mock.js");
const fs=require("fs"),crypto=require("crypto");
const dir="App3/apps-script-c3",ctx=makeContext(dir,{execUrl:"https://script.google.com/macros/s/MOCK_TEST_123456789/exec"});
ctx.setup();
let current="synthetic-A";
const book=ctx.__state.ss;
book.getId=()=>current;
const pair=ctx.createPairing({specialist:"synthetic",centerId:"nextstep"});
const token=JSON.parse(Buffer.from(pair.code.slice(4),"base64url").toString()).t;
const post=(sessions,extra={})=>JSON.parse(ctx.doPost({postData:{contents:JSON.stringify({
  format:"ar.session-sync",v:1,kind:sessions.length?"sessions":"ping",token,device:{id:"simulator"},
  app:{version:"test"},sessions,...extra})}}).getContent());
const row={id:"synthetic-1",childId:"fake-001",childName:"synthetic",date:"2026-12-10",rev:1,
  updatedAt:"2026-12-10T10:00:00.000Z",activities:[],notes:"initial"};
const initial=post([row],{challenge:"one"});
const original=initial.destination;
const snapshot=()=>JSON.stringify(sheetDump(ctx)["الجلسات"]);
const before=snapshot();
const deletion={...row,base:initial.acks[0].version,del:1,rev:2,deleteDigest:"a".repeat(64),updatedAt:"2026-12-10T11:00:00.000Z"};
const deliver=()=>post([deletion],{requireDestination:original});
current="synthetic-B";
const other=post([],{challenge:"two"});
const denied=deliver();
const checks={
  setup:initial.acks[0].status==="inserted"&&initial.challenge==="one",
  different:other.destination!==original&&other.challenge==="two",
  unchanged:denied.ok===false&&denied.error==="DESTINATION"&&snapshot()===before
};
current="synthetic-A";
const unsafe=post([{...deletion,base:undefined}],{requireDestination:original});
checks.noBlindWrite=unsafe.acks[0].status==="conflict"&&snapshot()===before;
const accepted=deliver(),after=snapshot(),again=deliver();
checks.retry=accepted.acks[0].status==="updated"&&after!==before&&again.acks[0].status==="same"&&snapshot()===after;
const read=()=>post([],{challenge:"fresh",verify:[{id:row.id,rev:2,upd:deletion.updatedAt}]});
checks.bound=read().checks[0].stored.deleteDigest===deletion.deleteDigest;
const sh=book.getSheetByName("الجلسات"),header=sh.dump()[0];
const col=header.indexOf("ملاحظة الجلسة")+1;
if(!col)throw Error("missing column");
sh.cells.set("2:"+col,"modified after receipt");
checks.tamper=read().checks[0].stored.deleteDigest==="";
const duplicate=sh.dump()[1];
sh.getRange(3,1,1,duplicate.length).setValues([duplicate]);
const both=snapshot();
checks.duplicate=deliver().acks[0].status==="rejected"&&both===snapshot()&&!read().checks[0].stored;
console.log(JSON.stringify({gas:crypto.createHash("sha256").update(fs.readFileSync(dir+"/Code.gs")).digest("hex"),checks}));
if(!Object.values(checks).every(Boolean))process.exit(1);
