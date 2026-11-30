import test from 'node:test';
import assert from 'node:assert/strict';
import {randomUUID} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {dirname,join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {Miniflare,Log,LogLevel} from 'miniflare';
import {PRESENCE_LIMITS,presenceSummary,recordPresence,prunePresence} from '../src/presence.js';

const ROOT=dirname(dirname(fileURLToPath(import.meta.url)));
const NOW=Date.parse('2026-11-30T09:15:00.000Z');
const DAY=86_400_000;
const SALT='isolated-presence-fixture-salt-with-at-least-32-characters';
const ORIGIN='https://infant83.io';
const BASE='https://api.infant83.io/v1/presence';
const uuid=()=>randomUUID();

function pulse(visitorId=uuid(),headers={},suffix='') {
  return new Request(BASE+suffix,{method:'POST',headers:{
    Origin:ORIGIN,'Content-Type':'application/json','CF-Connecting-IP':'198.51.100.25',
    'User-Agent':'NormalReader/1',...headers,
  },body:JSON.stringify({visitorId})});
}

async function fixture(t) {
  const mf=new Miniflare({modules:true,script:'export default {fetch(){return new Response("isolated");}}',
    compatibilityDate:'2026-08-06',d1Databases:['DB'],log:new Log(LogLevel.ERROR)});
  t.after(()=>mf.dispose());
  const db=await mf.getD1Database('DB');
  await db.batch([
    db.prepare('CREATE TABLE rate_limits(key TEXT PRIMARY KEY,hits INTEGER NOT NULL,expires_at INTEGER NOT NULL)'),
    db.prepare('CREATE INDEX rate_limits_expiry ON rate_limits(expires_at)'),
    db.prepare('CREATE TABLE metrics_state(id INTEGER PRIMARY KEY,visitors INTEGER,opens INTEGER)'),
    db.prepare('INSERT INTO metrics_state VALUES(1,17,29)'),
    db.prepare('CREATE TABLE likes(article_id TEXT,device_id TEXT)'),
    db.prepare("INSERT INTO likes VALUES('canary-article','canary-device')"),
  ]);
  const source=await readFile(join(ROOT,'migrations/0007_presence.sql'),'utf8');
  const sql=source.split('\n').map(line=>line.replace(/--.*$/,'')).join('\n');
  await db.batch(sql.split(';').map(value=>value.trim()).filter(Boolean).map(value=>db.prepare(value)));
  return {db,env:{DB:db,RATE_LIMIT_SALT:SALT}};
}

async function rows(db,table) { return (await db.prepare(`SELECT * FROM ${table}`).all()).results; }
async function globalBudget(db) { return (await db.prepare("SELECT * FROM rate_limits WHERE key LIKE 'presence-day:%'").all()).results; }
async function canaries(db) { return {metrics:await rows(db,'metrics_state'),likes:await rows(db,'likes')}; }
const rejects=(promise,status=400)=>assert.rejects(promise,error=>error.status===status);

test('presence starts empty and exposes only the public bounded projection',async t=>{
  const f=await fixture(t),before=await canaries(f.db);
  assert.deepEqual(await presenceSummary(f.env,NOW),{
    ok:true,activeBrowsers:0,windowSeconds:180,generatedAt:'2026-11-30T09:15:00.000Z',limited:false,
  });
  const visitorId=uuid(),result=await recordPresence(pulse(visitorId),f.env,NOW);
  assert.deepEqual(result,{ok:true,activeBrowsers:1,windowSeconds:180,generatedAt:'2026-11-30T09:15:00.000Z',limited:false});
  assert.doesNotMatch(JSON.stringify(result),new RegExp(`${visitorId}|198\\.51\\.100\\.25|visitor_hash|device|account|article|${SALT}`));
  const stored=await rows(f.db,'metrics_presence');
  assert.equal(stored.length,1);assert.match(stored[0].visitor_hash,/^[a-f0-9]{64}$/);
  assert.equal(stored[0].seen_at,NOW);assert.equal(stored[0].expires_at,NOW+180_000);
  assert.doesNotMatch(JSON.stringify(await rows(f.db,'rate_limits')),new RegExp(`${visitorId}|198\\.51\\.100\\.25`));
  assert.deepEqual(await canaries(f.db),before,'presence must not create a visit, open, or like');
});

test('strict JSON, request fields, byte limit, UUID and query validation precede DB access',async()=>{
  const env={DB:{prepare(){assert.fail('invalid input must not access the database');}},RATE_LIMIT_SALT:SALT};
  for (const value of ['',null,7,'a'.repeat(36),'00000000-0000-0000-0000-000000000000']) await rejects(recordPresence(pulse(value),env,NOW));
  for (const body of [[],{visitorId:uuid(),extra:true},{},null]) {
    await rejects(recordPresence(new Request(BASE,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}),env,NOW));
  }
  await rejects(recordPresence(pulse(uuid(),{},'?ignored=1'),env,NOW));
  await rejects(recordPresence(pulse(uuid(),{'Content-Type':'text/plain'}),env,NOW),415);
  await rejects(recordPresence(new Request(BASE,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({visitorId:'x'.repeat(600)})}),env,NOW),413);
  await rejects(recordPresence(new Request(BASE,{method:'POST',headers:{'Content-Type':'application/json'},body:'{"visitorId":'}),env,NOW));
});

test('privacy, internal, prefetch and recognized automation exclusions do not touch the DB',async()=>{
  const env={DB:{prepare(){assert.fail('excluded pulses must not read or write the database');}}};
  for (const headers of [{DNT:'1'},{'Sec-GPC':'1'},{'X-ATRL-Internal':'1'},
    {'Sec-Purpose':'prefetch;prerender'},{Purpose:'prefetch'},
    {'User-Agent':'Googlebot/2.1'},{'User-Agent':'HeadlessChrome/123'},{'User-Agent':'Lighthouse/1'}]) {
    assert.deepEqual(await recordPresence(pulse(uuid(),headers),env,NOW),{
      ok:true,activeBrowsers:null,windowSeconds:180,generatedAt:'2026-11-30T09:15:00.000Z',limited:false,excluded:true,
    });
  }
});

test('shared browser IDs deduplicate tabs and cooldown pulses do not consume write admissions',async t=>{
  const f=await fixture(t),id=uuid();
  await recordPresence(pulse(id),f.env,NOW);
  const before=await rows(f.db,'rate_limits');
  assert.equal((await recordPresence(pulse(id.toUpperCase()),f.env,NOW+49_999)).activeBrowsers,1);
  assert.deepEqual(await rows(f.db,'rate_limits'),before);
  assert.equal((await rows(f.db,'metrics_presence'))[0].seen_at,NOW);
  const responses=await Promise.all([recordPresence(pulse(id),f.env,NOW+60_000),recordPresence(pulse(id),f.env,NOW+60_000)]);
  assert.ok(responses.every(row=>row.activeBrowsers===1));
  assert.equal((await rows(f.db,'metrics_presence')).length,1);
  assert.equal((await rows(f.db,'metrics_presence'))[0].seen_at,NOW+60_000);
  const budgets=await globalBudget(f.db);
  assert.equal(budgets.length,1);assert.ok(budgets[0].hits>=2 && budgets[0].hits<=3,'a concurrent admitted race may consume an extra bounded admission');
});

test('independent browser IDs count once each and expire exactly at the activity-window boundary',async t=>{
  const f=await fixture(t),before=await canaries(f.db);
  await recordPresence(pulse(),f.env,NOW);await recordPresence(pulse(),f.env,NOW+1);
  assert.equal((await presenceSummary(f.env,NOW+179_999)).activeBrowsers,2);
  assert.equal((await presenceSummary(f.env,NOW+180_000)).activeBrowsers,1);
  assert.equal((await presenceSummary(f.env,NOW+180_001)).activeBrowsers,0);
  assert.equal((await rows(f.db,'metrics_presence')).length,2,'expiry is a query condition, not a claim that the cleanup already ran');
  await prunePresence(f.env,NOW+180_000);assert.equal((await rows(f.db,'metrics_presence')).length,1);
  await prunePresence(f.env,NOW+180_001);assert.deepEqual(await rows(f.db,'metrics_presence'),[]);
  assert.deepEqual(await canaries(f.db),before);
});

test('UTC daily rotation moves a live browser without double-counting a late prior-day pulse',async t=>{
  const f=await fixture(t),id=uuid(),before=Date.parse('2026-11-30T23:59:40.000Z'),after=Date.parse('2026-12-01T00:00:01.000Z');
  assert.equal((await recordPresence(pulse(id),f.env,before)).activeBrowsers,1);
  const old=(await rows(f.db,'metrics_presence'))[0].visitor_hash;
  assert.equal((await recordPresence(pulse(id),f.env,after)).activeBrowsers,1);
  const current=await rows(f.db,'metrics_presence');assert.equal(current.length,1);assert.notEqual(current[0].visitor_hash,old);
  // Model a handler that captured its server timestamp just before midnight,
  // but reaches its transaction after the new day's pulse has committed.
  assert.equal((await recordPresence(pulse(id),f.env,before+1)).activeBrowsers,1);
  assert.deepEqual(await rows(f.db,'metrics_presence'),current);
  assert.equal((await presenceSummary(f.env,after+1)).activeBrowsers,1);
  assert.equal((await globalBudget(f.db)).length,2,'daily admission and hash rotation both use UTC, not KST');
});

test('atomic global daily admission closes the estimate instead of showing zero or overspending the cap',async t=>{
  const f=await fixture(t);await recordPresence(pulse(),f.env,NOW);
  const [budget]=await globalBudget(f.db);
  await f.db.prepare('UPDATE rate_limits SET hits=? WHERE key=?').bind(PRESENCE_LIMITS.globalDaily-1,budget.key).run();
  const responses=await Promise.all([recordPresence(pulse(),f.env,NOW+60_000),recordPresence(pulse(),f.env,NOW+60_000)]);
  assert.ok(responses.every(row=>row.activeBrowsers===null && row.limited===true));
  assert.equal((await globalBudget(f.db))[0].hits,PRESENCE_LIMITS.globalDaily);
  assert.equal((await rows(f.db,'metrics_presence')).length,2,'only one contender can pass the final global admission');
  const before=await rows(f.db,'rate_limits');
  assert.equal((await recordPresence(pulse(),f.env,NOW+60_001)).limited,true);
  assert.deepEqual(await rows(f.db,'rate_limits'),before,'closed budget must not increment IP or global ledgers');
  const get=await presenceSummary(f.env,NOW+60_001);assert.equal(get.activeBrowsers,null);assert.equal(get.limited,true);
  const nextDay=(Math.floor(NOW/DAY)+1)*DAY;
  assert.equal((await presenceSummary(f.env,nextDay)).limited,false,'the next UTC day has a new admission budget');
});

test('per-IP hourly admission bounds pulses while preserving the cumulative counter canaries',async t=>{
  const f=await fixture(t);await recordPresence(pulse(),f.env,NOW);
  const ip=(await rows(f.db,'rate_limits')).find(row=>row.key.startsWith('presence-ip:'));
  assert.ok(ip);assert.equal(PRESENCE_LIMITS.ipHourly,600);
  await f.db.prepare('UPDATE rate_limits SET hits=? WHERE key=?').bind(PRESENCE_LIMITS.ipHourly,ip.key).run();
  const before=await canaries(f.db),result=await recordPresence(pulse(),f.env,NOW+60_000);
  assert.equal(result.limited,true);assert.equal(result.activeBrowsers,null);
  assert.equal((await rows(f.db,'metrics_presence')).length,1);
  assert.deepEqual(await canaries(f.db),before);
  const newHour=(Math.floor(NOW/3_600_000)+1)*3_600_000;
  assert.equal((await recordPresence(pulse(),f.env,newHour)).limited,false);
});

test('the fixed active guard refuses unbounded precision and resumes after entries expire',async t=>{
  const f=await fixture(t);
  await f.db.prepare(`WITH RECURSIVE seq(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM seq WHERE n<1000)
    INSERT INTO metrics_presence(visitor_hash,seen_at,expires_at) SELECT printf('%064d',n),?,? FROM seq`).bind(NOW,NOW+180_000).run();
  const full=await presenceSummary(f.env,NOW);assert.equal(full.activeBrowsers,null);assert.equal(full.limited,true);
  assert.equal((await recordPresence(pulse(),f.env,NOW+1)).limited,true);
  assert.equal((await rows(f.db,'metrics_presence')).length,1000);
  await f.db.prepare('UPDATE metrics_presence SET expires_at=? WHERE visitor_hash=?').bind(NOW+1,'1'.padStart(64,'0')).run();
  const recovered=await presenceSummary(f.env,NOW+2);assert.equal(recovered.activeBrowsers,999);assert.equal(recovered.limited,false);
  const after=await recordPresence(pulse(),f.env,NOW+3);assert.equal(after.activeBrowsers,null);assert.equal(after.limited,true);
  assert.equal((await rows(f.db,'metrics_presence')).length,1001,'expired rows await the existing cleanup cron and do not consume the active guard');
});

test('a transaction failure preserves the previous-day live row and returns a closed public error',async t=>{
  const f=await fixture(t),id=uuid(),before=Date.parse('2026-11-30T23:59:40.000Z'),after=Date.parse('2026-12-01T00:00:01.000Z');
  await recordPresence(pulse(id),f.env,before);const prior=await rows(f.db,'metrics_presence');
  await f.db.prepare("CREATE TRIGGER presence_abort BEFORE INSERT ON metrics_presence BEGIN SELECT RAISE(ABORT,'private SQL fixture'); END;").run();
  await assert.rejects(recordPresence(pulse(id),f.env,after),error=>error.status===503 && error.code==='presence_unavailable' && !error.message.includes('private SQL'));
  assert.deepEqual(await rows(f.db,'metrics_presence'),prior,'previous-hash deletion and replacement are one transaction');
});

test('missing configuration, invalid clock and failed or malformed DB reads never become plausible zero counts',async()=>{
  const blocked={DB:{prepare(){assert.fail('invalid configuration/time must not access DB');}}};
  await rejects(recordPresence(pulse(),blocked,NOW),503);
  for (const now of [NaN,Infinity,-1,0.1,Number.MAX_SAFE_INTEGER]) await rejects(presenceSummary(blocked,now),503);
  const statement={bind(){return this;}};
  for (const results of [[],[{success:true,results:[]}],
    [{success:true,results:[]},{success:true,results:[{active:-1}]}],
    [{success:true,results:[{hits:0.5}]},{success:true,results:[{active:0}]}],
    [{success:false,results:[]},{success:true,results:[{active:0}]}]]) {
    await rejects(presenceSummary({DB:{prepare(){return statement;},async batch(){return results;}}},NOW),503);
  }
  await rejects(presenceSummary({DB:{prepare(){throw Error('private database detail');}}},NOW),503);
});
