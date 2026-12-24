'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const api=require('../scripts/search_query_contract.cjs');
const fixture=require('./helpers/search_query_contract_fixtures.cjs');
const sourceRoot=process.env.ATRL_QUERY_CONTRACT_SOURCE_ROOT?path.resolve(process.env.ATRL_QUERY_CONTRACT_SOURCE_ROOT):path.resolve(__dirname,'..');
const assets=path.join(sourceRoot,'scripts/public_assets');
const MiniSearch=require(path.join(assets,'minisearch.js')),core=require(path.join(assets,'site-search-core.js')),wire=require(path.join(assets,'site-search-wire-v3.js'));
const sourcePins={
  'minisearch.js':'3cee816dcedc69b2921e018d44b628dd99e21f4c5ed0072b49d5c75d8b44e8d9',
  'site-search-core.js':'36c0ac32ff50ee4326a13f9e0dcbec893be0d81324008fff02b23e8b436d2870',
  'site-search-wire-v3.js':'4f7d6badb2ca897ab5a3455fa14709d52119fa9a343fff5c539e147ca05967f2',
  'minisearch-provenance.json':'f39f41ac251cefa34f19b49946710bd86d2509ac20af641882ed3c026a213a60'
};
const sha=raw=>createHash('sha256').update(raw).digest('hex');
const dependencies=(overrides={})=>({MiniSearch,core,wire,yieldTask:async()=>{},now:()=>0,...overrides});
const bind=(source=fixture.input(),overrides={})=>api.bindQuerySnapshot(source,dependencies(overrides));
const full=(result,options={})=>api.pageQuery(result,{count:Number.MAX_SAFE_INTEGER,...options});
const code=expected=>error=>error?.code===expected;
function sameRows(actual,expected){
  assert.equal(actual.length,expected.length);
  for(let i=0;i<expected.length;i++){
    assert.deepEqual(Object.keys(actual[i]),Object.keys(expected[i]));
    for(const key of Object.keys(expected[i])){
      if(typeof expected[i][key]==='string')assert.deepEqual(fixture.utf16(actual[i][key]),fixture.utf16(expected[i][key]));
      else assert.ok(Object.is(actual[i][key],expected[i][key]),'Exact '+key+' differs at row'+i);
    }
  }
}

test('verification boundary pins actual vendor7.2/core/wire sources; DI is not authentication',()=>{
  for(const [file,pin]of Object.entries(sourcePins))assert.equal(sha(fs.readFileSync(path.join(assets,file))),pin,file);
  const provenance=JSON.parse(fs.readFileSync(path.join(assets,'minisearch-provenance.json'),'utf8'));
  assert.deepEqual(provenance.library,{name:'MiniSearch',version:'7.2.0',license:'MIT'});
  assert.equal(wire.version,3);
  assert.deepEqual(Object.keys(api),['bindQuerySnapshot','evaluateQuery','pageQuery']);
});

test('verified opaque snapshot retains independent full13 fields/order/UTF16 and original score shape',async()=>{
  const records=fixture.fixtureRows(),snapshot=await bind();
  assert.equal(snapshot.recordCount,records.length);assert.ok(Object.isFrozen(snapshot));assert.ok(Object.isFrozen(snapshot.identity));
  assert.deepEqual(Object.keys(snapshot),['identity','coverage','recordCount']);
  assert.equal(snapshot.identity.revision,fixture.REVISION);
  assert.deepEqual(fixture.utf16(snapshot.coverage),fixture.utf16(fixture.wireValue().coverage));
  const oracle=core.create(MiniSearch,records);
  for(const query of ['needle','','2026-12','2026-12-10','2026-11']){
    const expected=oracle.search(query,'all'),result=api.evaluateQuery(snapshot,query,'all'),page=full(result);
    sameRows(page.rows,expected);assert.equal(page.total,expected.length);
    for(const row of page.rows)assert.deepEqual(Object.keys(row),query==='needle'?[...fixture.FIELDS,'score']:fixture.FIELDS);
  }
  const unicode=full(api.evaluateQuery(snapshot,'','all')).rows.find(row=>row.id==='unicode');
  for(const field of fixture.FIELDS)assert.deepEqual(fixture.utf16(unicode[field]),fixture.utf16(records.find(row=>row.id==='unicode')[field]));
});

test('caller byte-view offsets and ArrayBuffer inputs bind only the owned copied bytes',async()=>{
  const raw=fixture.rawWire(),surrounded=Buffer.concat([Buffer.from('prefix'),raw,Buffer.from('suffix')]);
  const view=surrounded.subarray(6,6+raw.length),source=fixture.input(view),pending=bind(source);
  view.fill(0);surrounded.fill(1,0,6);source.revision=fixture.SECOND_REVISION;source.rawV3Sha256='0'.repeat(64);
  const snapshot=await pending;assert.equal(snapshot.identity.revision,fixture.REVISION);assert.equal(snapshot.identity.rawV3Sha256,sha(raw));
  sameRows(full(api.evaluateQuery(snapshot,'','all')).rows,core.create(MiniSearch,fixture.fixtureRows()).search('','all'));
  const ab=raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength);
  const other=await bind(fixture.input(new Uint8Array(ab)));new Uint8Array(ab).fill(0);
  assert.equal(other.recordCount,fixture.fixtureRows().length);
  const direct=raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength);
  assert.equal((await bind(fixture.input(direct))).recordCount,fixture.fixtureRows().length);
});

test('bind rejects false byte identity/revision/shape and forged handles rather than empty results',async()=>{
  await assert.rejects(bind({...fixture.input(),rawV3Sha256:'0'.repeat(64)}),code('snapshot_hash_mismatch'));
  await assert.rejects(bind({...fixture.input(),revision:'not-a-revision'}),code('invalid_revision'));
  await assert.rejects(bind({...fixture.input(),rawV3Sha256:'xyz'}),code('invalid_raw_v3_sha256'));
  await assert.rejects(bind({...fixture.input(),rawV3:'not-bytes'}),code('invalid_raw_v3_bytes'));
  await assert.rejects(bind(fixture.input(Buffer.from([0xff]))),TypeError);
  await assert.rejects(bind(fixture.input(Buffer.from('not-json'))),SyntaxError);
  assert.throws(()=>api.evaluateQuery({identity:fixture.input()},'needle'),code('invalid_snapshot_handle'));
  assert.throws(()=>api.pageQuery({identity:{revision:fixture.REVISION},total:0}),code('invalid_result_handle'));
});

test('raw boundary keeps JS receiver spelling/last-key semantics and8MiB rather than ALONE2MiB',async()=>{
  const value=fixture.wireValue(),json=JSON.stringify(value);
  const variants=[Buffer.from(' \t\n'+json+'\n \n'),Buffer.from(json.replace('"version":3','"version":2,"version":3')+'\n')];
  const expected=core.create(MiniSearch,fixture.fixtureRows()).search('needle','all');
  for(const raw of variants)sameRows(full(api.evaluateQuery(await bind(fixture.input(raw)),'needle')).rows,expected);
  // One padded tiny-wire case proves the boundary is not narrowed to Binary7's
  // ALONE raw2MiB. It is not a regenerated production corpus or size benchmark.
  const padded=Buffer.concat([Buffer.alloc(2*1024*1024+1,32),Buffer.from(json+'\n')]);
  assert.ok(padded.length>2*1024*1024&&padded.length<8*1024*1024);
  sameRows(full(api.evaluateQuery(await bind(fixture.input(padded)),'needle')).rows,expected);
  const tooLarge=new Uint8Array(8*1024*1024+1);
  await assert.rejects(bind(fixture.input(tooLarge)),code('raw_v3_limit'));
});

test('real injected wire/Core keep existing malformed grammar and duplicate-ID refusals',async()=>{
  const malformed=fixture.wireValue();malformed.columns[4][0]=['literal-with-no-reference'];
  await assert.rejects(bind(fixture.input(Buffer.from(JSON.stringify(malformed)+'\n'))),/Invalid search wire/);
  const rows=fixture.fixtureRows();rows.push({...rows[0]});
  await assert.rejects(bind(fixture.input(fixture.rawWire(rows))),/Duplicate search ID/);
});

test('trusted DI functions/hooks and source metadata are captured before async caller mutation',async()=>{
  const source=fixture.input(),raw=source.rawV3,wireObject={...wire},coreObject={...core};let yields=0;
  const options=dependencies({wire:wireObject,core:coreObject,yieldTask:async()=>{
    if(++yields===1){raw.fill(0);source.revision=fixture.SECOND_REVISION;source.rawV3Sha256='0'.repeat(64);
      wireObject.decodeAsync=async()=>{throw Error('mutated wire must not run');};coreObject.createAsync=async()=>{throw Error('mutated core must not run');};
      options.wire={version:0};options.core={};options.MiniSearch=null;options.yieldTask=async()=>{throw Error('mutated yield must not run');};options.now=()=>{throw Error('mutated now must not run');};}
  }});
  const snapshot=await api.bindQuerySnapshot(source,options);assert.ok(yields>=2);assert.equal(snapshot.identity.revision,fixture.REVISION);
  sameRows(full(api.evaluateQuery(snapshot,'needle')).rows,core.create(MiniSearch,fixture.fixtureRows()).search('needle'));
});

test('global scores precede scope filtering and aliases/prefix/date/ties match unchanged Core exactly',async()=>{
  const records=fixture.fixtureRows(),snapshot=await bind(),oracle=core.create(MiniSearch,records);
  for(const query of ['needle','need','QML','양자 머신 러닝','QEC','MLFF','한영','2026-12-10','']){
    for(const scope of ['all','reviews','lectures','briefings','books',null,'unknown',false,0])sameRows(full(api.evaluateQuery(snapshot,query,scope)).rows,oracle.search(query,scope));
  }
  const all=full(api.evaluateQuery(snapshot,'needle','all')).rows,review=full(api.evaluateQuery(snapshot,'needle','reviews')).rows;
  for(const row of review)assert.ok(Object.is(row.score,all.find(item=>item.id===row.id).score));
  const filteredEngine=core.create(MiniSearch,records.filter(row=>row.scope==='reviews')).search('needle','reviews');
  assert.ok(review.some(row=>!Object.is(row.score,filteredEngine.find(item=>item.id===row.id).score)),'Independent fixture must expose scope-first BM25 drift');
  assert.ok(all.findIndex(row=>row.id==='r-a')<all.findIndex(row=>row.id==='r-b'),'Same-score/date IDs retain ascending tie order');
  assert.ok(Object.is(all.find(row=>row.id==='r-a').score,all.find(row=>row.id==='r-b').score));
  assert.deepEqual(oracle.search('QML').map(row=>row.id).sort(),['qml-en','qml-ko']);
});

test('raw query coercion/domain and null/unknown scope pass through; pages never requery mutable objects',async()=>{
  const snapshot=await bind(),oracle=core.create(MiniSearch,fixture.fixtureRows());
  const objectScope={toString(){throw Error('Scope must not be coerced');}};
  for(const query of [undefined,null,0,false,12,NaN,1n,Symbol('needle')]){
    for(const scope of [undefined,null,'unknown',0,false,objectScope])sameRows(full(api.evaluateQuery(snapshot,query,scope)).rows,oracle.search(query,scope));
  }
  let value='needle',calls=0;const query={toString(){calls++;return value;}};
  let oracleCalls=0;const oracleQuery={toString(){oracleCalls++;return 'needle';}};
  const expected=oracle.search(oracleQuery,'all'),result=api.evaluateQuery(snapshot,query,'all');
  assert.equal(calls,oracleCalls);assert.equal(calls,2);value='omega';
  sameRows(full(result).rows,expected);sameRows(api.pageQuery(result,{offset:1,count:3}).rows,expected.slice(1,4));assert.equal(calls,oracleCalls);
  const sentinel=Error('original coercion failure');assert.throws(()=>api.evaluateQuery(snapshot,{toString(){throw sentinel;}}),error=>error===sentinel);
});

test('180-unit URL/UI boundary remains outside raw Core and before NFKC',async()=>{
  const snapshot=await bind(),raw=' '.repeat(180)+'omega';
  assert.deepEqual(full(api.evaluateQuery(snapshot,raw)).rows.map(row=>row.id),['omega']);
  assert.equal(fixture.uiUrlValue(raw),' '.repeat(180));
  const astral='x'.repeat(179)+'😀omega',cropped=fixture.uiUrlValue(astral);
  assert.equal(cropped.length,180);assert.equal(cropped.charCodeAt(179),0xd83d);
  const expands='㍿'.repeat(180);assert.equal(fixture.uiUrlValue(expands).length,180);assert.ok(core.normalize(fixture.uiUrlValue(expands)).length>180);
  const oracle=core.create(MiniSearch,fixture.fixtureRows());
  sameRows(full(api.evaluateQuery(snapshot,expands)).rows,oracle.search(expands));
  assert.deepEqual(full(api.evaluateQuery(snapshot,expands)).rows.map(row=>row.id),['f-4']);
  assert.deepEqual(full(api.evaluateQuery(snapshot,'ＯＭＥＧＡ')).rows.map(row=>row.id),['omega']);
});

test('page joins preserve full result order/count and terminate without gaps or duplicates',async()=>{
  const snapshot=await bind(),result=api.evaluateQuery(snapshot,'','all'),oracle=core.create(MiniSearch,fixture.fixtureRows()).search('','all');
  const first=api.pageQuery(result),second=api.pageQuery(result,{offset:first.nextOffset});
  assert.equal(first.rows.length,10);assert.equal(first.nextOffset,10);assert.equal(first.total,18);assert.equal(second.nextOffset,null);
  sameRows([...first.rows,...second.rows],oracle);assert.equal(new Set([...first.rows,...second.rows].map(row=>row.id)).size,18);
  const beyond=api.pageQuery(result,{offset:1000,count:Number.MAX_SAFE_INTEGER});assert.equal(beyond.offset,1000);assert.equal(beyond.total,18);assert.deepEqual(beyond.rows,[]);assert.equal(beyond.nextOffset,null);
  for(const options of [{offset:-1},{offset:1.5},{count:0},{count:NaN},{count:'10'}])assert.throws(()=>api.pageQuery(result,options),code('invalid_page_range'));
});

test('immutable result/page records reveal no engine/raw views and do not accept mutation',async()=>{
  const snapshot=await bind(),result=api.evaluateQuery(snapshot,'needle'),page=api.pageQuery(result);
  assert.deepEqual(Object.keys(result),['identity','total']);assert.ok(Object.isFrozen(result)&&Object.isFrozen(page)&&Object.isFrozen(page.rows));
  assert.ok(page.rows.every(Object.isFrozen));assert.throws(()=>{page.rows[0].title='changed';},TypeError);assert.throws(()=>page.rows.push({}),TypeError);
  const before=full(result).rows;assert.throws(()=>{result.identity.revision=fixture.SECOND_REVISION;},TypeError);
  sameRows(full(result).rows,before);
});

test('snapshot identity and original generation guard cannot be overridden by another page control',async()=>{
  const snapshot=await bind();let current=3;
  const result=api.evaluateQuery(snapshot,'needle','all',{generation:3,isCurrent:g=>g===current});
  assert.equal(api.pageQuery(result,{isCurrent:g=>g===3}).total,result.total);
  assert.throws(()=>api.pageQuery(result,{expectedIdentity:{...snapshot.identity,revision:fixture.SECOND_REVISION}}),code('snapshot_identity_mismatch'));
  assert.throws(()=>api.pageQuery(result,{expectedIdentity:{...snapshot.identity,rawV3Sha256:'0'.repeat(64)}}),code('snapshot_identity_mismatch'));
  assert.throws(()=>api.pageQuery(result,{generation:4,isCurrent:()=>true}),code('stale_generation'));
  current=4;assert.throws(()=>api.pageQuery(result,{generation:3,isCurrent:()=>true}),code('stale_generation'));
  assert.throws(()=>api.evaluateQuery(snapshot,'needle','all',{generation:3,isCurrent:g=>g===current}),code('stale_generation'));
});

test('abort before/after synchronous Core work and before page is explicit, not empty results',async()=>{
  const snapshot=await bind(),before=new AbortController();before.abort();
  assert.throws(()=>api.evaluateQuery(snapshot,'needle','all',{signal:before.signal}),code('query_cancelled'));
  const during=new AbortController(),query={toString(){during.abort();return 'needle';}};
  assert.throws(()=>api.evaluateQuery(snapshot,query,'all',{signal:during.signal}),code('query_cancelled'));
  const later=new AbortController(),result=api.evaluateQuery(snapshot,'needle','all',{signal:later.signal});later.abort();
  assert.throws(()=>api.pageQuery(result,{signal:new AbortController().signal}),code('query_cancelled'));
  let current=1;const generationQuery={toString(){current=2;return 'needle';}};
  assert.throws(()=>api.evaluateQuery(snapshot,generationQuery,'all',{generation:1,isCurrent:g=>g===current}),code('stale_generation'));
});

test('binding cancellation at an existing yield never exposes a partial snapshot',async()=>{
  const abort=new AbortController();let yields=0;
  await assert.rejects(bind(fixture.input(),{signal:abort.signal,yieldTask:async()=>{yields++;abort.abort();}}),code('query_cancelled'));
  assert.equal(yields,1);
});

test('unsafe URLs remain original rows/IDs/total; display skip happens after page slicing',async()=>{
  const snapshot=await bind(),result=api.evaluateQuery(snapshot,'','all'),page=api.pageQuery(result),visible=page.rows.filter(row=>fixture.renderable(row));
  assert.equal(page.total,18);assert.equal(page.nextOffset,10);assert.equal(page.rows.length,10);
  assert.equal(page.rows[0].id,'unsafe-http');assert.equal(page.rows[1].id,'unsafe-root');assert.equal(visible.length,8);
  assert.equal(page.rows[0].url,'http://books.example.test/unsafe');assert.equal(page.rows[1].url,'../../outside/');
  sameRows(full(result).rows,core.create(MiniSearch,fixture.fixtureRows()).search('','all'));
  assert.equal(fixture.renderable({...page.rows[1],url:'https://elsewhere.example.test/AI_Tech_Review/x'}),false);
  assert.equal(fixture.renderable({...page.rows[1],url:'reviews/x/',url_en:'reviews/x/en/'},'en'),true);
});
