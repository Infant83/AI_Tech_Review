'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const api=require('../scripts/search_query_http_preview.cjs');
const query=require('../scripts/search_query_contract.cjs');
const requestWire=require('../scripts/search_query_request_transport.cjs');
const pageWire=require('../scripts/search_query_page_transport.cjs');
const fixture=require('./helpers/search_query_contract_fixtures.cjs');
const MiniSearch=require('../scripts/public_assets/minisearch.js');
const core=require('../scripts/public_assets/site-search-core.js');
const wire=require('../scripts/public_assets/site-search-wire-v3.js');
const ORIGIN='https://example.test',TARGET=ORIGIN+'/api/search/query-preview',ID='a'.repeat(64);
async function setup({rows=fixture.fixtureRows(),fault=false,timeout=1000}={}){
  const calls=[];
  const watched={...core,createAsync:async(...args)=>{
    const engine=await core.createAsync(...args);
    return {search(q,s){calls.push({q,s});if(fault)throw Error('private query or stack must not escape');return engine.search(q,s);}};
  }};
  const snapshot=await query.bindQuerySnapshot(fixture.input(fixture.rawWire(rows)),{MiniSearch,core:watched,wire,yieldTask:async()=>{},now:()=>0});
  return {snapshot,calls,handle:api.createReadOnlyQueryHandler({snapshot,origin:ORIGIN,bodyReadTimeoutMs:timeout})};
}
const encode=(snapshot,options={rawQuery:'needle',scope:'all',offset:0,count:10},id=ID)=>requestWire.encodeQueryRequest(options,snapshot.identity,id);
function req(body,{url=TARGET,method='POST',headers={},signal}={}){
  return new Request(url,{method,headers:{Origin:ORIGIN,'Content-Type':'application/json',[api.REQUEST_ID_HEADER]:ID,...headers},
    ...(method==='GET'||method==='HEAD'?{}:{body,duplex:'half'}),...(signal?{signal}:{})});
}
function safe(response){
  assert.equal(response.headers.get('cache-control'),'no-store');assert.equal(response.headers.get('x-content-type-options'),'nosniff');
  assert.equal(response.headers.get('referrer-policy'),'no-referrer');assert.equal(response.headers.get('cross-origin-resource-policy'),'same-origin');
  assert.equal(response.headers.has('access-control-allow-origin'),false);assert.equal(response.headers.has('access-control-allow-credentials'),false);
}
async function fixed(response,status,text){safe(response);assert.equal(response.status,status);assert.equal(await response.text(),text+'\n');}

test('Fetch preview preserves independent Core full13/global rows, score/order, request bytes and warm source identity',async()=>{
  const {snapshot,calls,handle}=await setup(),oracle=core.create(MiniSearch,fixture.fixtureRows());
  for(const [rawQuery,scope,offset,count]of [['needle','all',0,3],['','all',0,30],['2026-12','all',2,4],['needle',' UNKNOWN ',-0,3],['x'.repeat(181)+'\ud800😀','all',0,7]]){
    const input=encode(snapshot,{rawQuery,scope,offset,count}),before=input.slice(),beforeCalls=calls.length,response=await handle(req(input));safe(response);assert.equal(response.status,200);
    assert.equal(calls.length,beforeCalls+1);assert.deepEqual(calls[beforeCalls],{q:rawQuery,s:scope});
    assert.deepEqual(input,before);
    const raw=new Uint8Array(await response.arrayBuffer()),page=pageWire.decodeQueryPage(raw,snapshot.identity,ID),expected=oracle.search(rawQuery,scope);
    assert.deepEqual(page.rows,expected.slice(offset,offset+count));assert.equal(page.total,expected.length);assert.ok(Object.is(page.offset,offset));
    const nativeResult=query.evaluateQuery(snapshot,rawQuery,scope);
    assert.deepEqual(raw,pageWire.encodeQueryPage(nativeResult,{offset,count},snapshot.identity,ID));
    assert.deepEqual(calls.at(-1),{q:rawQuery,s:scope});
  }
  // Each HTTP success invokes search once; the separate native-byte oracle
  // above deliberately adds one additional explicit comparison call per case.
  assert.equal(calls.length,10);
});

test('bad URL, origin, method, content or framing is refused before any engine call and cancels unread bodies',async()=>{
  const {snapshot,calls,handle}=await setup();
  const cases=[
    [{url:TARGET+'?q=never-reflect'},404,'not_found'],[{url:'https://foreign.test/api/search/query-preview'},404,'not_found'],
    [{url:ORIGIN+'/wrong'},404,'not_found'],[{headers:{Origin:''}},403,'origin_rejected'],[{headers:{Origin:'null'}},403,'origin_rejected'],
    [{headers:{Origin:'https://foreign.test'}},403,'origin_rejected'],[{method:'GET'},405,'method_rejected'],[{method:'OPTIONS'},405,'method_rejected'],
    [{headers:{'Content-Type':'text/plain'}},415,'media_type_rejected'],[{headers:{'Content-Type':'application/json; charset=latin1'}},415,'media_type_rejected'],
    [{headers:{'Content-Encoding':'gzip'}},415,'media_type_rejected'],[{headers:{'Transfer-Encoding':'chunked'}},400,'invalid_body'],
    [{headers:{[api.REQUEST_ID_HEADER]:'bad'}},400,'invalid_request_identity'],[{headers:{'Content-Length':'-1'}},400,'invalid_body_length'],
    [{headers:{'Content-Length':'1, 1'}},400,'invalid_body_length'],[{headers:{'Content-Length':'04096'}},400,'invalid_body_length'],
    [{headers:{'Content-Length':'4097'}},413,'request_limit']
  ];
  for(const [options,status,code]of cases){
    let cancelled=0;const stream=new ReadableStream({start(c){c.enqueue(encode(snapshot));},cancel(){cancelled++;return Promise.reject(Error('ignored producer error'));}});
    const request=req(stream,options);await fixed(await handle(request),status,code);
    if(!['GET','HEAD'].includes(options.method))assert.equal(cancelled,1);
  }
  assert.equal(calls.length,0);
});

test('missing Origin and missing request identity cannot borrow defaults from the trusted handler',async()=>{
  const {snapshot,calls,handle}=await setup();
  for(const [key,status,code]of [['Origin',403,'origin_rejected'],[api.REQUEST_ID_HEADER,400,'invalid_request_identity']]){
    const request=req(encode(snapshot));request.headers.delete(key);await fixed(await handle(request),status,code);
  }
  assert.equal(calls.length,0);
});

test('existing wire refuses source/request mismatch, noncanonical, malformed UTF8 and JSON without search',async()=>{
  const {snapshot,calls,handle}=await setup(),bytes=encode(snapshot);
  const otherSource=requestWire.encodeQueryRequest({rawQuery:'needle',scope:'all',offset:0,count:10},{...snapshot.identity,revision:'0'.repeat(40)},ID);
  await fixed(await handle(req(otherSource)),409,'source_mismatch');
  for(const b of [encode(snapshot,undefined,'b'.repeat(64)),Buffer.concat([Buffer.from(' '),bytes]),Uint8Array.of(0xff),Buffer.from('{bad')]){
    await fixed(await handle(req(b)),400,'invalid_request');
  }
  assert.equal(calls.length,0);
});

test('streamed request and complete canonical envelope preserve exact4096 boundary;4097 is rejected and unlocked',async()=>{
  const {snapshot,calls,handle}=await setup();let atLimit;
  for(let n=1;n<4096;n++){
    try{const b=encode(snapshot,{rawQuery:'x'.repeat(n),scope:'all',offset:0,count:1});if(b.length===4096){atLimit=b;break;}}catch{break;}
  }
  assert.equal(atLimit?.length,4096);
  const request=req(new ReadableStream({start(c){c.enqueue(atLimit.subarray(0,2000));c.enqueue(atLimit.subarray(2000));c.close();}}));
  assert.equal((await handle(request)).status,200);assert.equal(request.body.locked,false);assert.equal(calls.length,1);
  let cancelled=0;const over=req(new ReadableStream({start(c){c.enqueue(new Uint8Array(4096));c.enqueue(Uint8Array.of(32));},cancel(){cancelled++;return new Promise(()=>{});}}));
  await fixed(await handle(over),413,'request_limit');assert.equal(over.body.locked,false);assert.equal(cancelled,1);assert.equal(calls.length,1);
});

test('lying Content-Length and body read failure are fixed errors without a query fallback',async()=>{
  const {snapshot,calls,handle}=await setup(),bytes=encode(snapshot);
  await fixed(await handle(req(bytes,{headers:{'Content-Length':String(bytes.length-1)}})),400,'invalid_body_length');
  const bad=req(new ReadableStream({start(c){c.error(Error('secret producer detail'));}}));
  await fixed(await handle(bad),400,'invalid_body');assert.equal(bad.body.locked,false);assert.equal(calls.length,0);
});

test('empty producer chunks cannot starve the timer or accumulate an unbounded zero-byte queue',async()=>{
  const {calls,handle}=await setup();let pulls=0,cancelled=0;
  const request=req(new ReadableStream({pull(c){pulls++;c.enqueue(new Uint8Array(0));},cancel(){cancelled++;}}));
  await fixed(await handle(request),400,'invalid_body');assert.equal(request.body.locked,false);assert.equal(cancelled,1);
  assert.ok(pulls<=2);assert.equal(calls.length,0);
});

test('intrinsic chunk length, backing brand and copying defeat shadowed length and proxy/shared input',async()=>{
  const {snapshot,calls,handle}=await setup();
  const valid=encode(snapshot);Object.defineProperty(valid,'byteLength',{get(){throw Error('must not read shadow getter');}});
  assert.equal((await handle(req(new ReadableStream({start(c){c.enqueue(valid);c.close();}})))).status,200);
  assert.equal(calls.length,1);
  const over=new Uint8Array(4097);Object.defineProperty(over,'byteLength',{value:1});
  await fixed(await handle(req(new ReadableStream({start(c){c.enqueue(over);c.close();}}))),413,'request_limit');
  for(const chunk of [new Proxy(new Uint8Array(1),{}),new Uint8Array(new SharedArrayBuffer(1))]){
    await fixed(await handle(req(new ReadableStream({start(c){c.enqueue(chunk);c.close();}}))),400,'invalid_body');
  }
  assert.equal(calls.length,1);
});

test('abort and stalled producers terminate body reads, unlock, and do not wait for cancellation',async()=>{
  const {handle,calls}=await setup({timeout:10});
  for(const late of [false,true]){
    const controller=new AbortController();let cancelled=0;
    const request=req(new ReadableStream({cancel(){cancelled++;return new Promise(()=>{});}}),{signal:controller.signal});
    if(!late)controller.abort();const pending=handle(request);if(late)controller.abort();
    await fixed(await pending,499,'cancelled');assert.equal(request.body.locked,false);assert.equal(cancelled,1);
  }
  let cancelled=0;const stalled=req(new ReadableStream({cancel(){cancelled++;return Promise.reject(Error('no details'));}}));
  await fixed(await handle(stalled),408,'body_timeout');assert.equal(stalled.body.locked,false);assert.equal(cancelled,1);assert.equal(calls.length,0);
});

test('page overflow preserves requested count and returns an error without a second search or reduced response',async()=>{
  const rows=fixture.fixtureRows().slice(0,1).map(r=>({...r,summary:'X'.repeat(100001)}));
  const {snapshot,calls,handle}=await setup({rows});
  await fixed(await handle(req(encode(snapshot,{rawQuery:'',scope:'all',offset:0,count:100}))),413,'page_limit');
  assert.equal(calls.length,1);assert.deepEqual(calls[0],{q:'',s:'all'});
});

test('engine faults return only a fixed500 without exception text, stack or query reflection',async()=>{
  const {snapshot,calls,handle}=await setup({fault:true});
  await fixed(await handle(req(encode(snapshot))),500,'query_failed');assert.equal(calls.length,1);
});

test('trusted configuration cannot widen caps or silently choose another origin/snapshot',async()=>{
  const {snapshot}=await setup();
  for(const options of [{origin:'http://example.test'},{origin:ORIGIN+'/'},{pathname:'/api/query?q=x'},{bodyReadTimeoutMs:0},{bodyReadTimeoutMs:5001},{snapshot:null}]){
    assert.throws(()=>api.createReadOnlyQueryHandler({snapshot,origin:ORIGIN,...options}),e=>e.code==='invalid_preview_configuration');
  }
  assert.equal(api.MAX_REQUEST_BYTES,4096);assert.equal(api.MAX_PAGE_BYTES,100000);assert.equal(api.BODY_READ_TIMEOUT_MS,1000);
});
