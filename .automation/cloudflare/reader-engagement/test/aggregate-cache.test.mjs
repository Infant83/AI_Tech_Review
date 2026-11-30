import test from 'node:test';
import assert from 'node:assert/strict';
import {cachedAggregate,invalidateDiscovery} from '../src/aggregate-cache.js';
import worker from '../src/worker.js';

const clone=value=>JSON.parse(JSON.stringify(value));
const PRESENCE={ok:true,activeBrowsers:3,windowSeconds:180,
  generatedAt:'2026-11-30T09:00:00.000Z',limited:false};

function selected(period='7d',to='2026-11-30') {
  const days=Number(period.slice(0,-1));
  return {period,from:new Date(Date.parse(to+'T00:00:00.000Z')-(days-1)*86_400_000).toISOString().slice(0,10),to};
}
function discovery(period='7d',to='2026-11-30') {
  return {ok:true,since:'2026-10-25T05:42:25.151Z',activitySince:'2026-10-26',
    range:selected(period,to),articles:[{id:'review-a',opens:7,likes:2,shares:1,copies:0,periodOpens:4,periodLikes:2}]};
}
function insights(period='7d',to='2026-11-30') {
  return {ok:true,since:'2026-10-25T05:42:25.151Z',activitySince:'2026-10-26',
    generatedAt:to+'T03:00:00.000Z',range:selected(period,to),
    coverage:{timezone:'Asia/Seoul',collectionStartedOn:'2026-10-25',activityRecordedFrom:'2026-10-26',
      firstDayMayBePartial:true,todayPartial:true,outageHistoryAvailable:false},
    articles:[{id:'review-a',periodOpens:4}],daily:[{day:to,articleId:'review-a',opens:4}],
    limits:{maxArticles:500,maxDays:90,maxRows:10000,maxBytes:750000}};
}

function fakeCache() {
  let now=0;
  const entries=new Map(),matches=[],puts=[];
  return {
    entries,matches,puts,advance(milliseconds){now+=milliseconds;},
    async match(request) {
      matches.push(request);
      const saved=entries.get(request.url);
      if (!saved || saved.expires<=now) return undefined;
      return saved.response.clone();
    },
    async put(request,response) {
      const header=response.headers.get('Cache-Control') || '';
      const seconds=Number(header.match(/(?:^|,)\s*max-age=(\d+)/)?.[1] || 0);
      puts.push({request,response:response.clone()});
      entries.set(request.url,{response:response.clone(),expires:now+seconds*1000});
    },
    poison(key,value,{status=200,headers={}}={}) {
      const body=typeof value==='string'?value:JSON.stringify(value);
      entries.set('https://api.infant83.io/_aggregate_cache/v1/'+key,
        {response:new Response(body,{status,headers}),expires:Infinity});
    },
  };
}

test('a public body is read once on a miss and served from an unexpired 30-second cache',async()=>{
  const cache=fakeCache();let reads=0;
  const read=async()=>{reads++;return clone(PRESENCE);};
  assert.deepEqual(await cachedAggregate('presence',read,cache),PRESENCE);
  cache.advance(29_999);
  assert.deepEqual(await cachedAggregate('presence',read,cache),PRESENCE);
  assert.equal(reads,1);assert.equal(cache.puts.length,1);
  assert.equal(cache.puts[0].response.headers.get('Cache-Control'),'public,max-age=30');
  cache.advance(1);
  await cachedAggregate('presence',read,cache);
  assert.equal(reads,2);assert.equal(cache.puts.length,2);
});

test('periods, KST calendar-day scopes and API projections have distinct bounded keys',async()=>{
  const cache=fakeCache();let reads=0;
  for (const api of ['insights','discovery']) {
    for (const period of ['7d','30d','90d']) {
      for (const day of ['2026-11-30','2026-12-01']) {
        const expected=api==='insights'?insights(period,day):discovery(period,day);
        const key=`${api}/${period}/${day}`;
        const first=await cachedAggregate(key,async()=>{reads++;return expected;},cache);
        assert.deepEqual(first,expected);
        const hit=await cachedAggregate(key,()=>assert.fail('distinct scope must hit only its own stored body'),cache);
        assert.deepEqual(hit,expected);
      }
    }
  }
  assert.equal(reads,12);assert.equal(cache.entries.size,12);
  assert.equal(new Set(cache.puts.map(row=>row.request.url)).size,12);
});

test('only fixed aggregate keys are accepted before cache access or source reads',async()=>{
  const cache={match(){assert.fail('invalid key must not touch cache');},put(){assert.fail('invalid key must not be stored');}};
  for (const key of ['',null,'metrics','config','devices','study/me','presence?visitorId=private','presence/2026-11-30',
    'insights/all/2026-11-30','discovery/custom/2026-11-30','insights/91d/2026-11-30',
    'insights/7d/2026-11-30?token=private','insights/7d/2026-11-30/','insights//7d/2026-11-30',
    'insights/7d/../2026-11-30','discovery/7d/%2F2026-11-30','presence\nprivate','presence\n']) {
    await assert.rejects(cachedAggregate(key,()=>assert.fail('invalid key must not read DB'),cache));
  }
});

test('cache keys and stored responses contain no cookies, credentials, caller Origin or CORS headers',async()=>{
  const cache=fakeCache();
  await cachedAggregate('presence',async()=>clone(PRESENCE),cache);
  const {request,response}=cache.puts[0];
  assert.equal(request.url,'https://api.infant83.io/_aggregate_cache/v1/presence');
  assert.equal(request.method,'GET');assert.equal(request.body,null);
  assert.deepEqual([...request.headers],[]);
  assert.deepEqual([...response.headers].sort(),[
    ['cache-control','public,max-age=30'],['content-type','application/json'],
  ]);
  for (const name of ['Cookie','Authorization','Origin','X-ATRL-Internal']) assert.equal(request.headers.get(name),null);
  for (const name of ['Set-Cookie','Access-Control-Allow-Origin','Access-Control-Allow-Credentials','Vary']) assert.equal(response.headers.get(name),null);
  assert.deepEqual(await response.json(),PRESENCE);
});

test('non-200, malformed JSON and explicit error cache entries are misses',async()=>{
  for (const poisoned of [
    {body:PRESENCE,status:401},{body:'not JSON',status:200},
    {body:{ok:false,error:'cached_error'},status:200},{body:null,status:200},
  ]) {
    const cache=fakeCache();cache.poison('presence',poisoned.body,{status:poisoned.status});let reads=0;
    const result=await cachedAggregate('presence',async()=>{reads++;return clone(PRESENCE);},cache);
    assert.deepEqual(result,PRESENCE);assert.equal(reads,1);assert.equal(cache.puts.length,1);
  }
});

test('poisoned presence bodies with private or new unreviewed fields are not returned from cache',async()=>{
  for (const extra of [{visitorId:'private-browser'},{token:'private-token'},{account:{id:'private-account'}},{newPublicField:1}]) {
    const cache=fakeCache();cache.poison('presence',{...PRESENCE,...extra});let reads=0;
    const value=await cachedAggregate('presence',async()=>{reads++;return clone(PRESENCE);},cache);
    assert.deepEqual(value,PRESENCE);assert.equal(reads,1);assert.equal(cache.puts.length,1);
    assert.doesNotMatch(JSON.stringify(value),/private-|newPublicField/);
  }
});

test('a hit must match its requested period and KST day instead of reusing another snapshot',async()=>{
  for (const api of ['insights','discovery']) {
    for (const wrong of [{period:'30d',day:'2026-11-30'},{period:'7d',day:'2026-11-29'}]) {
      const make=api==='insights'?insights:discovery,cache=fakeCache();
      cache.poison(`${api}/7d/2026-11-30`,make(wrong.period,wrong.day));let reads=0;
      const expected=make('7d','2026-11-30');
      assert.deepEqual(await cachedAggregate(`${api}/7d/2026-11-30`,async()=>{reads++;return expected;},cache),expected);
      assert.equal(reads,1);
    }
  }
});

test('private fields in aggregate rows never become shared cached responses',async()=>{
  for (const api of ['insights','discovery']) {
    const cache=fakeCache(),expected=api==='insights'?insights():discovery(),poisoned=clone(expected);
    poisoned.articles[0].userId='private-account';
    if (api==='insights') poisoned.daily[0].visitorHash='private-history';
    cache.poison(`${api}/7d/2026-11-30`,poisoned);let reads=0;
    const value=await cachedAggregate(`${api}/7d/2026-11-30`,async()=>{reads++;return expected;},cache);
    assert.deepEqual(value,expected);assert.equal(reads,1);
    assert.doesNotMatch(JSON.stringify(value),/private-account|private-history|userId|visitorHash/);
  }
});

test('a source that adds private or unreviewed fields fails closed without a cache write',async()=>{
  const candidates=[
    {key:'presence',body:{...PRESENCE,token:'private-source-token'}},
    {key:'insights/7d/2026-11-30',body:{...insights(),privateMetadata:{session:'private-source-session'}}},
    {key:'discovery/7d/2026-11-30',body:{...discovery(),newPublicField:true}},
  ];
  const row=discovery();row.articles[0].deviceId='private-device';candidates.push({key:'discovery/7d/2026-11-30',body:row});
  for (const {key,body} of candidates) {
    const cache=fakeCache();let reads=0;
    await assert.rejects(cachedAggregate(key,async()=>{reads++;return body;},cache));
    assert.equal(reads,1);assert.equal(cache.puts.length,0);
  }
});

test('a mismatched fresh source is not silently stored under the requested range',async()=>{
  for (const api of ['insights','discovery']) {
    const cache=fakeCache(),make=api==='insights'?insights:discovery;let reads=0;
    await assert.rejects(cachedAggregate(`${api}/7d/2026-11-30`,async()=>{reads++;return make('30d','2026-11-30');},cache));
    assert.equal(reads,1);assert.equal(cache.puts.length,0);
  }
});

test('source errors and unsuccessful responses never populate the cache or become successful empty counts',async()=>{
  const cache=fakeCache(),failure=new Error('isolated source unavailable');let reads=0;
  await assert.rejects(cachedAggregate('presence',async()=>{reads++;throw failure;},cache),error=>error===failure);
  assert.equal(reads,1);assert.equal(cache.puts.length,0);
  for (let i=0;i<2;i++) {
    const result=await cachedAggregate('presence',async()=>{reads++;return {ok:false,error:'unavailable'};},cache).catch(()=>null);
    assert.ok(result===null || result.ok===false);
  }
  assert.equal(reads,3);assert.equal(cache.puts.length,0);
});

test('cache lookup and storage outages fall back to one uncached source read',async()=>{
  let reads=0,puts=0;
  const matchFailure={async match(){throw Error('isolated cache match outage');},async put(){puts++;}};
  assert.deepEqual(await cachedAggregate('presence',async()=>{reads++;return clone(PRESENCE);},matchFailure),PRESENCE);
  assert.equal(reads,1);assert.equal(puts,1);
  const putFailure={async match(){return undefined;},async put(){puts++;throw Error('isolated cache put outage');}};
  assert.deepEqual(await cachedAggregate('presence',async()=>{reads++;return clone(PRESENCE);},putFailure),PRESENCE);
  assert.equal(reads,2);assert.equal(puts,2);
});

test('an unavailable cache binding performs normal source reads without a cache dependency',async()=>{
  let reads=0;
  const read=async()=>{reads++;return clone(PRESENCE);};
  assert.deepEqual(await cachedAggregate('presence',read,null),PRESENCE);
  assert.deepEqual(await cachedAggregate('presence',read,null),PRESENCE);
  assert.equal(reads,2);
});

test('Worker recreates per-request CORS after a public body hit and checks hostile Origins before the cache',async t=>{
  const descriptor=Object.getOwnPropertyDescriptor(globalThis,'caches'),cache=fakeCache();
  Object.defineProperty(globalThis,'caches',{value:{default:cache},configurable:true,writable:true});
  t.after(()=>{if(descriptor)Object.defineProperty(globalThis,'caches',descriptor);else delete globalThis.caches;});
  let reads=0;
  const env={DB:{prepare(sql){return {sql,bind(){return this;}};},async batch(){reads++;return [{success:true,results:[]},{success:true,results:[{active:3}]}];}}};
  const first=await worker.fetch(new Request('https://api.infant83.io/v1/presence',{headers:{Origin:'https://infant83.io',Cookie:'private-cookie',Authorization:'Bearer private-token'}}),env);
  assert.equal(first.status,200);assert.equal(first.headers.get('Access-Control-Allow-Origin'),'https://infant83.io');
  assert.equal((await first.json()).activeBrowsers,3);assert.equal(reads,1);
  const stored=cache.puts[0];assert.ok(stored);
  assert.doesNotMatch(stored.request.url,/private-/);assert.deepEqual([...stored.request.headers],[]);
  assert.equal(stored.response.headers.get('Set-Cookie'),null);assert.equal(stored.response.headers.get('Access-Control-Allow-Origin'),null);
  const second=await worker.fetch(new Request('https://api.infant83.io/v1/presence'),env);
  assert.equal(second.status,200);assert.equal(second.headers.get('Access-Control-Allow-Origin'),null);
  assert.equal((await second.json()).activeBrowsers,3);assert.equal(reads,1);
  const lookups=cache.matches.length;
  const denied=await worker.fetch(new Request('https://api.infant83.io/v1/presence',{headers:{Origin:'https://evil.example'}}),env);
  assert.equal(denied.status,403);assert.equal(denied.headers.get('Access-Control-Allow-Origin'),null);
  assert.equal(cache.matches.length,lookups);assert.equal(reads,1);
  const invalid=await worker.fetch(new Request('https://api.infant83.io/v1/presence?visitorId=private'),env);
  assert.equal(invalid.status,400);assert.equal(cache.matches.length,lookups);assert.equal(reads,1);
});


test('confirmed like changes invalidate the three current-day discovery scopes only',async()=>{
  const removed=[];const cache={async delete(request){removed.push(request.url);}};
  await invalidateDiscovery(Date.parse('2026-11-30T15:00:00.000Z'),cache);
  assert.deepEqual(removed,['7d','30d','90d'].map(period=>`https://api.infant83.io/_aggregate_cache/v1/discovery/${period}/2026-12-01`));
  await assert.doesNotReject(invalidateDiscovery(Date.now(),{delete(){throw Error('synthetic cache outage');}}));
  await assert.doesNotReject(invalidateDiscovery(Date.now(),null));
});
