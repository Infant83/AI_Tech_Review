"use strict";
const {test} = require("node:test"), assert = require("node:assert/strict");
const {build} = require("../scripts/public_assets/site-search-index.js");
const meter = require("../scripts/search_index_request_meter.cjs");
const rows = count => Array.from({length:count}, (_,i) => ({id:"meter-"+String(i).padStart(3,"0"),
  scope:"reviews",title:"Fixture "+i,title_en:"",url:"item-"+i,url_en:"",date:"2027-01-01",
  titles:"",topics:"",summary:"meter",summary_en:"",text:"sample alpha beta",headings:""}));

test("independent literal event ledger accounts partitions and completion owners", () => {
  const e = [
    {type:"start",attempt:1,key:"A"},{type:"chunk",attempt:1,bytes:7},{type:"complete",attempt:1,completionClass:"stale-only"},
    {type:"start",attempt:2,key:"A"},{type:"chunk",attempt:2,bytes:7},{type:"complete",attempt:2,completionClass:"shared-current"},
    {type:"start",attempt:3,key:"B"},{type:"chunk",attempt:3,bytes:3},{type:"abort",attempt:3},{type:"error",attempt:3},
    {type:"start",attempt:4,key:"B"},{type:"chunk",attempt:4,bytes:9},{type:"complete",attempt:4},
    {type:"scheduler",active:4,waiting:12},{type:"reader-cancel",attempt:3}
  ];
  assert.deepEqual(meter.reduce(e), {requests:4,bodyCompletions:3,streamErrors:1,aborts:1,readerCancels:1,
    bodyBytes:26,firstCompleteBodyBytes:16,repeatCompleteBodyBytes:7,retryAfterStreamErrorCompleteBytes:9,
    failedStreamPartialBytes:3,staleOnlyCompleteBodyBytes:7,sharedWithCurrentCompleteBodyBytes:7,maxInflight:1,maxSchedulerWaiting:12});
  assert.throws(() => meter.reduce([{type:"start",attempt:1,key:"A"}]));
});

test("shipping pending promises share10 bodies and queue6, independent of two consumers", async () => {
  const files = build(rows(20)), workload = [["alpha","all"],["beta","all"],["2027-01","all"]];
  const result = await meter.scenario(files,workload,"pending-share");
  assert.equal(result.metrics.requests,11); assert.equal(result.metrics.maxInflight,4);
  assert.equal(result.metrics.maxSchedulerWaiting,6); assert.equal(result.result_IDs[0].length,10);
  assert.deepEqual(result.result_IDs[0],result.result_IDs[1]);
  const rawTen = result.request_keys.slice(1).reduce((n,key)=>n+Buffer.byteLength(files[key]),0);
  assert.equal(result.metrics.sharedWithCurrentCompleteBodyBytes,rawTen);
  assert.equal(result.metrics.staleOnlyCompleteBodyBytes,0); assert.equal(result.metrics.aborts,0);
});

test("128-object LRU supplies a positive repeat-complete-body byte control after160 rows", async () => {
  const files=build(rows(160)), h=meter.harness(files), engine=await h.open();h.current("scan");
  const found=await h.call("scan",()=>engine.search("2027-01","all"));
  for(let start=0;start<160;start+=10)await h.call("scan",()=>engine.page(found,start,10));
  assert.equal(h.starts.length,161);
  const first=await h.call("scan",()=>engine.page(found,0,10));
  assert.equal(h.starts.length,171);assert.equal(first.length,10);
  const summary=meter.reduce(h.events), repeated=h.starts.slice(-10).reduce((n,key)=>n+Buffer.byteLength(files[key]),0);
  assert.equal(summary.repeatCompleteBodyBytes,repeated);assert.ok(repeated>0);
  assert.equal(summary.retryAfterStreamErrorCompleteBytes,0);assert.equal(summary.streamErrors,0);
});

test("failed partial reader and same-hash retry are not mistaken for complete-body refetch", async () => {
  const files=build(rows(1)), key=JSON.parse(files['catalog.json']).rows[0][3]+'.json';
  const h=meter.harness(files,{failOnce:key}), engine=await h.open();h.current("retry");
  const found=await h.call("retry",()=>engine.search("2027-01","all"));
  await assert.rejects(h.call("retry",()=>engine.page(found,0,1)),/interrupted/);
  assert.equal((await h.call("retry",()=>engine.page(found,0,1))).length,1);
  const s=meter.reduce(h.events);assert.equal(s.requests,3);assert.equal(s.streamErrors,1);
  assert.ok(s.failedStreamPartialBytes>0);assert.equal(s.retryAfterStreamErrorCompleteBytes,Buffer.byteLength(files[key]));
  assert.equal(s.repeatCompleteBodyBytes,0);assert.equal(s.aborts,0);
});

test("abort spy observes a real signal separately from synthetic owner supersession", async () => {
  const files=build(rows(1)), h=meter.harness(files), controller=new AbortController();h.hold();
  const response=await h.context.fetch(new URL('assets/search-index/catalog.json',meter.root),
    {credentials:'omit',mode:'same-origin',redirect:'error',referrerPolicy:'no-referrer',signal:controller.signal});
  controller.abort();h.release();const reader=response.body.getReader();await assert.rejects(reader.read());reader.releaseLock();
  const s=meter.reduce(h.events);assert.equal(s.aborts,1);assert.equal(s.streamErrors,1);assert.equal(s.bodyCompletions,0);
});

test("hash-bound in-memory hooks fail closed when shipping anchors change", () => {
  assert.throws(()=>meter.instrument("unrelated source"),/anchor changed/);
});

test("snapshot script keys are exact and both trusted source bindings are mandatory", () => {
  const fs=require('node:fs'),path=require('node:path'),{createHash}=require('node:crypto');
  const sha=x=>createHash('sha256').update(x).digest('hex'), parts=build(rows(1));
  const files=Object.fromEntries(Object.entries(parts).map(([k,v])=>['assets/search-index/'+k,v]));
  const scripts={};for(const name of ['site-search-index.js','site-search-runtime-v7-local.js']){
    const text=fs.readFileSync(path.join(__dirname,'../scripts/public_assets',name),'utf8');files['assets/'+name]=text;scripts[name]=sha(text);
  }
  const input={files,binding:{revision:'a'.repeat(40),catalog_sha256:sha(parts['catalog.json']),scripts},workload:[['alpha','all'],['beta','all'],['2027-01','briefings']]};
  assert.ok(meter.validateInput(input));
  const bad=structuredClone(input);bad.files['../bad/site-search-index.js']=bad.files['assets/site-search-index.js'];delete bad.files['assets/site-search-index.js'];assert.throws(()=>meter.validateInput(bad));
  const missing=structuredClone(input);delete missing.files['assets/site-search-runtime-v7-local.js'];assert.throws(()=>meter.validateInput(missing));
});

test("body EOF followed by hash rejection stays distinct from verified cache admission", async () => {
  const files=build(rows(1)), key=JSON.parse(files['catalog.json']).rows[0][3]+'.json',good=files[key];
  const h=meter.harness(files),engine=await h.open();h.current('retry');const found=await h.call('retry',()=>engine.search('2027-01','all'));
  files[key]=good+' ';await assert.rejects(h.call('retry',()=>engine.page(found,0,1)),/Invalid search index/);
  assert.equal(meter.reduce(h.events).bodyCompletions,2);assert.equal(meter.reduce(h.events).streamErrors,0);
  files[key]=good;await h.call('retry',()=>engine.page(found,0,1));const report=meter.reduce(h.events);
  assert.equal(report.bodyCompletions,3);assert.equal(report.repeatCompleteBodyBytes,Buffer.byteLength(good));
  assert.equal(report.retryAfterStreamErrorCompleteBytes,0);
});
