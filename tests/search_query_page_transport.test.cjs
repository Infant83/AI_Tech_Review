'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const query=require('../scripts/search_query_contract.cjs');
const transport=require('../scripts/search_query_page_transport.cjs');
const MiniSearch=require('../scripts/public_assets/minisearch.js');
const core=require('../scripts/public_assets/site-search-core.js');
const wire=require('../scripts/public_assets/site-search-wire-v3.js');
const FIELDS=['id','scope','title','title_en','url','url_en','date','titles','topics','summary','summary_en','text','headings'];
const REQUEST='c'.repeat(64),REVISION='d'.repeat(40);
const code=wanted=>error=>error?.code===wanted;
const units=value=>Array.from({length:value.length},(_,i)=>value.charCodeAt(i));
const row=(id,date,extra={})=>({id,scope:'reviews',title:'표제 '+id,title_en:'Title '+id,url:'reviews/'+id+'/',url_en:'reviews/'+id+'/en/',date,titles:'copper',topics:'',summary:'A\ud800😀\udfff\u0000\n\\"',summary_en:'e\u0301\u2028\u2029',text:'copper',headings:'',...extra});
async function result(text='copper',rows=[row('page-a','2026-12-01'),row('page-b','2026-12-02'),row('page-c','2026-12-03')],options={}){
  const raw=Buffer.from(JSON.stringify({version:3,coverage:'page transport fixture',fields:FIELDS,columns:FIELDS.map(field=>rows.map(value=>value[field]))})+'\n');
  const snapshot=await query.bindQuerySnapshot({revision:REVISION,rawV3:raw,rawV3Sha256:createHash('sha256').update(raw).digest('hex')},
    {MiniSearch,core:options.core||core,wire,yieldTask:async()=>{},now:()=>0});
  return {bound:query.evaluateQuery(snapshot,text,'all',options.control),identity:snapshot.identity};
}
const encode=(value,options={},cap=transport.MAX_PAGE_BYTES)=>transport.encodeQueryPage(value.bound,options,value.identity,REQUEST,cap);
const decode=(value,bytes,cap=transport.MAX_PAGE_BYTES)=>transport.decodeQueryPage(bytes,value.identity,REQUEST,cap);
const canonical=value=>Buffer.from(JSON.stringify(value)+'\n');
function equalRows(actual,expected){
  assert.equal(actual.length,expected.length);
  for(let i=0;i<actual.length;i++){
    assert.deepEqual(Object.keys(actual[i]),Object.keys(expected[i]));
    for(const key of Object.keys(expected[i])){
      if(typeof expected[i][key]==='string')assert.deepEqual(units(actual[i][key]),units(expected[i][key]));
      else assert.ok(Object.is(actual[i][key],expected[i][key]));
    }
  }
}

test('new page boundary preserves actual oracle pages, normal score/date/empty/no-match and more/end',async()=>{
  for(const term of ['copper','2026-12','','not-in-fixture']){
    const value=await result(term),all=[];
    for(let offset=0;offset<4;offset+=2){
      const original=query.pageQuery(value.bound,{offset,count:2}),received=decode(value,encode(value,{offset,count:2}));
      assert.deepEqual(Object.keys(received),['version','source','request','total','offset','nextOffset','rows']);
      assert.deepEqual(received.source,value.identity);assert.equal(received.request,REQUEST);
      assert.equal(received.total,original.total);assert.equal(received.offset,original.offset);assert.equal(received.nextOffset,original.nextOffset);
      equalRows(received.rows,original.rows);all.push(...received.rows);
      for(const r of received.rows)assert.deepEqual(Object.keys(r),term==='copper'?[...FIELDS,'score']:FIELDS);
    }
    equalRows(all,query.pageQuery(value.bound,{count:99}).rows);
    const beyond=decode(value,encode(value,{offset:Number.MAX_SAFE_INTEGER}));
    assert.equal(beyond.offset,Number.MAX_SAFE_INTEGER);assert.deepEqual(beyond.rows,[]);assert.equal(beyond.nextOffset,null);
  }
});

test('JSON escapes preserve exact UTF16 including lone surrogates; byte cap includes punctuation and LF',async()=>{
  const value=await result(''),bytes=encode(value,{count:1}),original=query.pageQuery(value.bound,{count:1});
  assert.equal(new TextDecoder().decode(bytes),JSON.stringify({version:1,source:value.identity,request:REQUEST,total:original.total,offset:0,nextOffset:1,rows:original.rows})+'\n');
  equalRows(decode(value,bytes).rows,original.rows);
  assert.deepEqual(encode(value,{count:1},bytes.length),bytes);
  assert.throws(()=>encode(value,{count:1},bytes.length-1),code('page_transport_limit'));
  assert.throws(()=>decode(value,bytes,bytes.length-1),code('page_transport_limit'));
  const big=await result('',[row('large','2026-12-01',{summary:'\ud800'.repeat(20000)})]);
  assert.throws(()=>encode(big,{count:1}),code('page_transport_limit'));
  assert.equal(query.pageQuery(big.bound).rows[0].summary.length,20000);
});

test('source/request identity and existing opaque handle cannot be forged or silently reselected',async()=>{
  const value=await result(),bytes=encode(value),other={...value.identity,revision:'e'.repeat(40)};
  assert.throws(()=>transport.encodeQueryPage(value.bound,{},other,REQUEST),code('snapshot_identity_mismatch'));
  assert.throws(()=>transport.decodeQueryPage(bytes,other,REQUEST),code('page_source_mismatch'));
  assert.throws(()=>transport.decodeQueryPage(bytes,value.identity,'f'.repeat(64)),code('page_request_mismatch'));
  assert.throws(()=>transport.encodeQueryPage({identity:value.identity,total:0},{},value.identity,REQUEST),code('invalid_result_handle'));
  assert.throws(()=>transport.encodeQueryPage(value.bound,undefined,value.identity,REQUEST),code('invalid_page_options'));
  assert.throws(()=>transport.decodeQueryPage(bytes,{...value.identity,extra:true},REQUEST),code('invalid_page_source'));
  assert.throws(()=>transport.decodeQueryPage(bytes,value.identity,'query text'),code('invalid_page_request'));
});

test('receiver refuses duplicate/unknown/reordered keys, wrong field order and altered ranges',async()=>{
  const value=await result(),bytes=encode(value),text=Buffer.from(bytes).toString(),body=JSON.parse(text);
  assert.throws(()=>decode(value,Buffer.from(text.replace('"version":1','"version":1,"version":1'))),code('noncanonical_page_transport'));
  assert.throws(()=>decode(value,canonical({...body,unexpected:true})),code('invalid_page_envelope'));
  assert.throws(()=>decode(value,canonical({source:body.source,version:1,...Object.fromEntries(Object.entries(body).slice(2))})),code('invalid_page_envelope'));
  const reorder=structuredClone(body),first=reorder.rows[0];reorder.rows[0]={scope:first.scope,id:first.id,...Object.fromEntries(Object.entries(first).slice(2))};
  assert.throws(()=>decode(value,canonical(reorder)),code('invalid_page_row'));
  for(const change of [{total:-1},{total:1.5},{offset:'0'},{nextOffset:0},{total:0},{rows:[]}])assert.throws(()=>decode(value,canonical({...body,...change})),code('invalid_page_range'));
  const extra=structuredClone(body);extra.rows[0].query='private';assert.throws(()=>decode(value,canonical(extra)),code('invalid_page_row'));
});

test('receiver rejects malformed UTF8, truncation, BOM, trailing or noncanonical JSON and numeric spelling',async()=>{
  const value=await result(),bytes=encode(value),text=Buffer.from(bytes).toString();
  assert.throws(()=>decode(value,new Uint8Array([0xff])),code('page_transport_utf8'));
  assert.throws(()=>decode(value,bytes.subarray(0,bytes.length-2)),code('page_transport_json'));
  assert.throws(()=>decode(value,Buffer.concat([Buffer.from([0xef,0xbb,0xbf]),bytes])),code('page_transport_json'));
  for(const bad of [text+' ',text.trimEnd(),text.replace('"total":3','"total":3e0'),text.replace('"title"','"\\u0074itle"')])assert.throws(()=>decode(value,Buffer.from(bad)),code('noncanonical_page_transport'));
  assert.throws(()=>decode(value,Buffer.from(text+'{}')),code('page_transport_json'));
  assert.throws(()=>decode(value,Buffer.from(text.replace(/"score":[^,}]+/,'"score":1e309'))),code('invalid_page_score'));
});

test('finite score and offset negative zero retain exact Number values; nonfinite score is a closed error',async()=>{
  const withScore=score=>({createAsync:async(_MiniSearch,records)=>({search:()=>records.map(value=>({...value,score}))})});
  for(const score of [-0,0,0.1,-0.25,Number.MIN_VALUE]){
    const value=await result('copper',[row('number','2026-12-01')],{core:withScore(score)});
    const body=decode(value,encode(value,{offset:-0}));assert.ok(Object.is(body.offset,-0));assert.ok(Object.is(body.rows[0].score,score));
  }
  for(const score of [NaN,Infinity,-Infinity]){
    const value=await result('copper',[row('number','2026-12-01')],{core:withScore(score)});
    assert.throws(()=>encode(value),code('invalid_page_score'));
  }
});

test('existing generation/cancellation refusals propagate before encoding, without query re-evaluation',async()=>{
  const controller=new AbortController();let current=7;
  const value=await result('copper',undefined,{control:{signal:controller.signal,generation:7,isCurrent:g=>g===current}});
  assert.throws(()=>encode(value,{generation:8}),code('stale_generation'));
  current=8;assert.throws(()=>encode(value),code('stale_generation'));
  current=7;controller.abort();assert.throws(()=>encode(value),code('query_cancelled'));
});

test('bounded byte ownership handles view offsets, rejects spoofed length/shared storage, freezes decoded data',async()=>{
  const value=await result(),bytes=encode(value),surrounded=Buffer.concat([Buffer.from('prefix'),bytes,Buffer.from('suffix')]);
  const view=surrounded.subarray(6,6+bytes.length),body=decode(value,view);surrounded.fill(0);
  equalRows(body.rows,query.pageQuery(value.bound).rows);
  assert.ok(Object.isFrozen(body)&&Object.isFrozen(body.source)&&Object.isFrozen(body.rows)&&Object.isFrozen(body.rows[0]));
  assert.throws(()=>{body.rows[0].title='changed';},TypeError);
  const ab=bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);assert.equal(decode(value,ab).total,3);
  const huge=new Uint8Array(100001);Object.defineProperty(huge,'byteLength',{value:1});assert.throws(()=>decode(value,huge),code('page_transport_limit'));
  assert.throws(()=>decode(value,new Uint8Array(new SharedArrayBuffer(10))),code('invalid_page_bytes'));
  const foreignShared=require('node:vm').runInNewContext('new SharedArrayBuffer(10)');
  assert.throws(()=>decode(value,new Uint8Array(foreignShared)),code('invalid_page_bytes'));
  assert.throws(()=>decode(value,'not bytes'),code('invalid_page_bytes'));
  for(const cap of [0,-1,1.2,100001,Infinity,'100'])assert.throws(()=>encode(value,{},cap),code('invalid_page_byte_limit'));
});
