import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {dirname,join} from 'node:path';
import {createECDH,generateKeyPairSync,randomBytes,randomUUID,verify,createPublicKey} from 'node:crypto';
import {Miniflare,createFetchMock,Log,LogLevel} from 'miniflare';
import ece from 'http_ece';
import worker,{deliver,fanout,recoverOutbox,normalizeFeed} from '../src/worker.js';
import {sha256} from '../src/security.js';
import {webPushRequest} from '../src/web-push.js';
import {kstDay,pruneMetrics} from '../src/metrics.js';
import {discoveryRange,reviewDiscovery} from '../src/discovery.js';

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const ORIGIN = 'https://infant83.io';
const API = 'https://api.infant83.io';
const revision = letter => letter.repeat(40);
const item = (id='2026-10-25_first-review',topic='review') => ({
  id:topic === 'lecture' ? `lecture:${id}` : id,
  path:`/AI_Tech_Review/${topic === 'lecture' ? 'lectures' : 'reviews'}/${id}/`,
  title:`검증용 ${id}`,publishedAt:'2026-10-25',topic,
});

function keys() {
  const pair = generateKeyPairSync('ec',{namedCurve:'prime256v1'});
  const privateKey = pair.privateKey.export({format:'jwk'});
  const publicKey = Buffer.concat([Buffer.from([4]),Buffer.from(privateKey.x,'base64url'),Buffer.from(privateKey.y,'base64url')]);
  return {VAPID_PUBLIC_KEY:publicKey.toString('base64url'),VAPID_PRIVATE_KEY:privateKey.d,VAPID_SUBJECT:'mailto:reader-tests@example.com'};
}

function browserSubscription(label='test-endpoint') {
  const client = createECDH('prime256v1');
  client.generateKeys();
  const auth = randomBytes(16);
  return {client,auth,subscription:{endpoint:`https://web.push.apple.com/${label}`,expirationTime:null,
    keys:{p256dh:client.getPublicKey().toString('base64url'),auth:auth.toString('base64url')}}};
}

async function fixture(t,extraBindings={},beforeMetrics=null,beforeDiscovery=null) {
  const bindings = {...keys(),RATE_LIMIT_SALT:randomBytes(32).toString('hex'),READER_PUBLISH_TOKEN:randomBytes(32).toString('hex'),...extraBindings};
  let feed = {revision:revision('a'),articles:[item()]};
  const mock = createFetchMock();
  mock.disableNetConnect();
  mock.get(ORIGIN).intercept({path:path=>{
    const url=new URL(path,ORIGIN);
    return url.pathname==='/AI_Tech_Review/reader-publications.json' && /^[a-f0-9]{40,64}$/.test(url.searchParams.get('reader_revision')) && /^[a-f0-9-]{36}$/.test(url.searchParams.get('nonce'));
  },method:'GET'})
    .reply(200,() => JSON.stringify(feed),{headers:{'Content-Type':'application/json'}}).persist();
  const mf = new Miniflare({
    modules:true,scriptPath:join(ROOT,'.wrangler/test-worker.mjs'),modulesRules:[{type:'ESModule',include:['**/*.js','**/*.mjs']}],compatibilityDate:'2026-08-06',
    d1Databases:['DB'],queueProducers:{READER_QUEUE:'test-reader-notifications'},bindings,fetchMock:mock,
    log:new Log(LogLevel.ERROR),
  });
  t.after(() => mf.dispose());
  const db = await mf.getD1Database('DB');
  for (const migration of (await readdir(join(ROOT,'migrations'))).filter(name=>name.endsWith('.sql')).sort()) {
    if (migration==='0002_public_metrics.sql' && beforeMetrics) await beforeMetrics(db);
    if (migration==='0003_review_discovery.sql' && beforeDiscovery) await beforeDiscovery(db);
    // These migrations keep complete statements, or a trigger's END;, on line boundaries.
    // D1 exec splits lines, while splitting semicolons corrupts trigger bodies.
    const statements=[];
    let sql='';
    for(const line of (await readFile(join(ROOT,'migrations',migration),'utf8')).split('\n')) {
      const content=line.replace(/--.*$/,'').trim();
      if (!content) continue;
      sql+=`${content}\n`;
      if (/^CREATE TRIGGER\b/i.test(sql) ? /^END;$/i.test(content) : /;$/.test(content)) {
        statements.push(db.prepare(sql));
        sql='';
      }
    }
    assert.equal(sql,'',`incomplete migration ${migration}`);
    await db.batch(statements);
  }
  const queued = [];
  const env = {...bindings,DB:db,READER_QUEUE:{
    async send(body) { queued.push(body); },
    async sendBatch(batch) { queued.push(...batch.map(message => message.body)); },
  }};
  const request = (path,{method='GET',body,cookie,origin=ORIGIN,headers={}}={}) => {
    const combined = {'CF-Connecting-IP':'198.51.100.10',...headers};
    if (origin !== null) combined.Origin=origin;
    if (cookie) combined.Cookie=cookie;
    if (body !== undefined) combined['Content-Type']='application/json';
    return mf.dispatchFetch(`${API}${path}`,{method,headers:combined,...(body !== undefined ? {body:JSON.stringify(body)} : {})});
  };
  const register = async (ip='198.51.100.10') => {
    const response = await request('/v1/devices',{method:'POST',body:{},headers:{'CF-Connecting-IP':ip}});
    assert.equal(response.status,201);
    const body = await response.json();
    assert.equal(body.ok,true);
    return {id:body.deviceId,cookie:response.headers.get('Set-Cookie').split(';')[0],response,body};
  };
  const sync = async (next=feed,extra={}) => {
    feed=next;
    return request('/v1/publications/sync',{method:'POST',body:next,origin:null,headers:{Authorization:`Bearer ${bindings.READER_PUBLISH_TOKEN}`},...extra});
  };
  return {mf,db,env,request,register,sync,queued,setFeed:value => {feed=value;},getFeed:() => feed};
}

test('real Web Push encryption decrypts with independent http_ece and VAPID signature verifies',async () => {
  const browser = browserSubscription();
  const env = keys();
  const payload = {title:'알림 암호화 검증',body:'새 글',url:`${ORIGIN}/AI_Tech_Review/`,tag:'a'.repeat(64)};
  const request = await webPushRequest(browser.subscription,payload,env);
  assert.equal(request.method,'POST');
  assert.equal(request.redirect,'manual');
  assert.equal(request.headers.get('Content-Encoding'),'aes128gcm');
  assert.equal(request.headers.get('Urgency'),'high');
  assert.equal(request.headers.get('TTL'),'86400');
  assert.equal(request.headers.get('Topic'),'a'.repeat(32));
  const decrypted = ece.decrypt(Buffer.from(await request.arrayBuffer()),{version:'aes128gcm',privateKey:browser.client,authSecret:browser.auth});
  assert.deepEqual(JSON.parse(decrypted.toString()),payload);
  const authorization = request.headers.get('Authorization');
  const jwt = /^vapid t=([^,]+), k=/.exec(authorization)[1];
  const [header,claims,signature] = jwt.split('.');
  assert.equal(JSON.parse(Buffer.from(header,'base64url')).alg,'ES256');
  assert.equal(JSON.parse(Buffer.from(claims,'base64url')).aud,'https://web.push.apple.com');
  const raw = Buffer.from(env.VAPID_PUBLIC_KEY,'base64url');
  const key = createPublicKey({key:{kty:'EC',crv:'P-256',x:raw.subarray(1,33).toString('base64url'),y:raw.subarray(33,65).toString('base64url')},format:'jwk'});
  assert.equal(verify('sha256',Buffer.from(`${header}.${claims}`),{key,dsaEncoding:'ieee-p1363'},Buffer.from(signature,'base64url')),true);
});

test('device sessions are HttpOnly, hashed in D1, reused, and protected by exact Origin',async t => {
  const f=await fixture(t);
  assert.equal((await f.request('/v1/devices',{method:'POST',body:{},origin:null})).status,403);
  assert.equal((await f.request('/v1/devices',{method:'POST',body:{},origin:'https://infant83.io.evil.example'})).status,403);
  const current=await f.register();
  const cookie=current.response.headers.get('Set-Cookie');
  assert.match(cookie,/^__Host-reader_session=/);
  for (const value of ['HttpOnly','Secure','SameSite=Strict','Path=/']) assert.ok(cookie.includes(value));
  assert.equal('token' in current.body,false);
  assert.equal('deviceToken' in current.body,false);
  assert.equal(current.response.headers.get('Access-Control-Allow-Origin'),ORIGIN);
  assert.equal(current.response.headers.get('Access-Control-Allow-Credentials'),'true');
  const stored=await f.db.prepare('SELECT * FROM devices').first();
  const token=current.cookie.split('=')[1];
  assert.equal(stored.token_hash,await sha256(token));
  assert.equal(JSON.stringify(stored).includes(token),false);
  const reused=await f.request('/v1/devices',{method:'POST',body:{},cookie:current.cookie});
  assert.equal((await reused.json()).deviceId,current.id);
  assert.equal((await f.db.prepare('SELECT count(*) n FROM devices').first()).n,1);
  const preflight=await f.request('/v1/config',{method:'OPTIONS',origin:ORIGIN});
  assert.equal(preflight.status,204);
  assert.ok(preflight.headers.get('Access-Control-Allow-Methods').split(',').includes('PATCH'));
  const bad=await f.request('/v1/config',{origin:'https://example.com'});
  assert.equal(bad.status,403);
  assert.equal(bad.headers.has('Access-Control-Allow-Origin'),false);
});

test('baseline catalog sends nothing and likes are per-device, repeatable state updates',async t => {
  const f=await fixture(t);
  const seed=await f.sync();
  assert.equal(seed.status,200,await seed.clone().text());
  assert.equal((await seed.json()).baseline,true);
  assert.equal((await f.db.prepare('SELECT count(*) n FROM publication_events').first()).n,0);
  const a=await f.register(),b=await f.register();
  const path=`/v1/articles/${encodeURIComponent(item().id)}/like`;
  assert.deepEqual(await (await f.request(path)).json(),{ok:true,count:0,liked:false});
  assert.equal((await f.request(path,{method:'PUT',body:{liked:true}})).status,401);
  for(let i=0;i<2;i++) assert.deepEqual(await (await f.request(path,{method:'PUT',cookie:a.cookie,body:{liked:true}})).json(),{ok:true,count:1,liked:true});
  assert.deepEqual(await (await f.request(path,{method:'PUT',cookie:b.cookie,body:{liked:true}})).json(),{ok:true,count:2,liked:true});
  assert.deepEqual(await (await f.request(path,{method:'PUT',cookie:a.cookie,body:{liked:false}})).json(),{ok:true,count:1,liked:false});
  assert.equal((await f.request('/v1/articles/not-in-catalog/like',{method:'PUT',cookie:a.cookie,body:{liked:true}})).status,404);
  assert.equal((await f.request(path,{method:'PUT',cookie:a.cookie,body:{liked:'true'}})).status,400);
  assert.equal((await f.request(path,{method:'PUT',cookie:a.cookie,body:{liked:true,extra:'ignored?'}})).status,400);
});

test('subscription validation rejects SSRF endpoints and keeps device ownership isolated',async t => {
  const f=await fixture(t);
  const a=await f.register(),b=await f.register();
  const browser=browserSubscription();
  for(const endpoint of ['http://web.push.apple.com/test','https://127.0.0.1/internal','https://web.push.apple.com.evil.example/test','https://web.push.apple.com:8443/test','https://user:pass@web.push.apple.com/test']) {
    const response=await f.request('/v1/subscription',{method:'PUT',cookie:a.cookie,body:{subscription:{...browser.subscription,endpoint},topics:['review']}});
    assert.equal(response.status,400);
  }
  assert.equal((await f.request('/v1/subscription',{method:'PUT',cookie:a.cookie,body:{subscription:browser.subscription,topics:['anything']}})).status,400);
  const saved=await f.request('/v1/subscription',{method:'PUT',cookie:a.cookie,body:{subscription:browser.subscription,topics:['review']}});
  assert.equal(saved.status,200);
  assert.deepEqual((await saved.json()).topics,['review']);
  assert.equal((await (await f.request('/v1/subscription',{cookie:b.cookie})).json()).subscribed,false);
  await f.request('/v1/subscription',{method:'DELETE',cookie:b.cookie});
  assert.equal((await (await f.request('/v1/subscription',{cookie:a.cookie})).json()).subscribed,true);
  await f.request('/v1/subscription',{method:'DELETE',cookie:a.cookie});
  assert.equal((await (await f.request('/v1/subscription',{cookie:a.cookie})).json()).subscribed,false);
});

test('public feed verification, initial baseline, edits, new IDs and replay are distinct',async t => {
  const f=await fixture(t);
  const unauthorized=await f.request('/v1/publications/sync',{method:'POST',body:f.getFeed(),origin:null});
  assert.equal(unauthorized.status,401);
  const forged={revision:revision('b'),articles:[{...item(),title:'not public'}]};
  const mismatch=await f.request('/v1/publications/sync',{method:'POST',body:forged,origin:null,headers:{Authorization:`Bearer ${f.env.READER_PUBLISH_TOKEN}`}});
  assert.equal(mismatch.status,409);
  const initial=f.getFeed();
  assert.equal((await f.sync(initial)).status,200);
  const edited={revision:revision('b'),articles:[{...item(),title:'교정된 제목'}]};
  assert.equal((await (await f.sync(edited)).json()).newArticles,0);
  const latest={revision:revision('c'),articles:[...edited.articles,item('2026-10-26_second-review'),item('quantum-course','lecture')]};
  assert.equal((await (await f.sync(latest)).json()).newArticles,2);
  assert.equal((await f.db.prepare('SELECT count(*) n FROM publication_events').first()).n,2);
  assert.equal((await (await f.sync(initial)).json()).replay,true);
  assert.equal((await f.db.prepare('SELECT count(*) n FROM articles WHERE active=1').first()).n,3);
  const conflict=await f.sync({...initial,articles:[{...item(),title:'same SHA different content'}]});
  assert.equal(conflict.status,409);
  assert.equal((await f.db.prepare('SELECT count(*) n FROM publication_events').first()).n,2);
});

test('creation rate limiting stores rotating hashes, without plaintext IP addresses',async t => {
  const f=await fixture(t);
  for(let i=0;i<20;i++) await f.register('198.51.100.200');
  const response=await f.request('/v1/devices',{method:'POST',body:{},headers:{'CF-Connecting-IP':'198.51.100.200'}});
  assert.equal(response.status,429);
  assert.equal(response.headers.get('Retry-After'),'60');
  const values=(await f.db.prepare('SELECT key FROM rate_limits').all()).results;
  assert.equal(JSON.stringify(values).includes('198.51.100.200'),false);
  assert.equal((await f.db.prepare('SELECT count(*) n FROM devices').first()).n,20);
});

async function seedSubscriber(f,label,selected=['review'],created=Date.now()-10_000) {
  const browser=browserSubscription(`endpoint-${label}`);
  const id=`device-${String(label).padStart(3,'0')}`;
  const version=`version-${label}`;
  await f.db.batch([
    f.db.prepare('INSERT INTO devices(id,token_hash,created_at) VALUES(?,?,?)').bind(id,await sha256(id),created),
    f.db.prepare(`INSERT INTO subscriptions(device_id,endpoint_hash,endpoint,p256dh,auth,expiration_time,review_enabled,lecture_enabled,version,created_at,updated_at)
      VALUES(?,?,?,?,?,NULL,?,?,?,?,?)`).bind(id,await sha256(browser.subscription.endpoint),browser.subscription.endpoint,browser.subscription.keys.p256dh,browser.subscription.keys.auth,Number(selected.includes('review')),Number(selected.includes('lecture')),version,created,created),
  ]);
  return {id,version,...browser};
}

async function newEvent(f) {
  await f.sync();
  const feed={revision:revision('b'),articles:[item(),item('2026-10-26_new')]};
  await f.sync(feed);
  return f.db.prepare('SELECT * FROM publication_events').first();
}

test('fanout is paginated and topic-filtered; users joining later are not notified',async t => {
  const f=await fixture(t);
  for(let i=0;i<23;i++) await seedSubscriber(f,i);
  await seedSubscriber(f,100,['lecture']);
  const event=await newEvent(f);
  await seedSubscriber(f,101,['review'],event.created_at+1);
  await fanout(f.env,event.id);
  assert.equal(f.queued.filter(v=>v.type==='push').length,20);
  assert.equal(f.queued.filter(v=>v.type==='fanout').length,1);
  await fanout(f.env,event.id);
  assert.equal(f.queued.filter(v=>v.type==='push').length,23);
  await fanout(f.env,event.id);
  assert.equal((await f.db.prepare('SELECT count(*) n FROM deliveries').first()).n,23);
  assert.equal((await f.db.prepare('SELECT fanout_completed FROM publication_events').first()).fanout_completed,1);
});

test('delivery sends encrypted payload once, honors concurrent redelivery and prunes 410',async t => {
  const f=await fixture(t);
  const subscriber=await seedSubscriber(f,1);
  const event=await newEvent(f);
  await fanout(f.env,event.id);
  let calls=0;
  const transport=async request => {
    calls++;
    assert.equal(request.headers.get('Urgency'),'high');
    assert.equal(request.headers.get('TTL'),'86400');
    const plaintext=ece.decrypt(Buffer.from(await request.arrayBuffer()),{version:'aes128gcm',privateKey:subscriber.client,authSecret:subscriber.auth});
    const payload=JSON.parse(plaintext.toString());
    assert.equal(payload.url,`${ORIGIN}${event.path}`);
    assert.equal(payload.articleId,event.article_id);
    return new Response(null,{status:201});
  };
  await Promise.all([deliver(f.env,event.id,subscriber.id,transport),deliver(f.env,event.id,subscriber.id,transport)]);
  await deliver(f.env,event.id,subscriber.id,transport);
  assert.equal(calls,1);
  assert.equal((await f.db.prepare('SELECT status FROM deliveries').first()).status,'sent');
  const gone=await seedSubscriber(f,2);
  await f.db.prepare('INSERT INTO deliveries(event_id,device_id,subscription_version,created_at) VALUES(?,?,?,?)').bind(event.id,gone.id,gone.version,Date.now()).run();
  await deliver(f.env,event.id,gone.id,async()=>new Response(null,{status:410}));
  assert.equal(await f.db.prepare('SELECT * FROM subscriptions WHERE device_id=?').bind(gone.id).first(),null);
  assert.equal((await f.db.prepare('SELECT status FROM deliveries WHERE device_id=?').bind(gone.id).first()).status,'dead');
});

test('unsubscription, changed endpoint version, and topic opt-out suppress pending delivery',async t => {
  const f=await fixture(t);
  const a=await seedSubscriber(f,1),b=await seedSubscriber(f,2),c=await seedSubscriber(f,3);
  const event=await newEvent(f);
  await fanout(f.env,event.id);
  await f.db.prepare('DELETE FROM subscriptions WHERE device_id=?').bind(a.id).run();
  await f.db.prepare('UPDATE subscriptions SET version=? WHERE device_id=?').bind('changed',b.id).run();
  await f.db.prepare('UPDATE subscriptions SET review_enabled=0 WHERE device_id=?').bind(c.id).run();
  let calls=0;
  for(const sub of [a,b,c]) await deliver(f.env,event.id,sub.id,async()=>{calls++;return new Response(null,{status:201});});
  assert.equal(calls,0);
  assert.equal((await f.db.prepare("SELECT count(*) n FROM deliveries WHERE status='suppressed'").first()).n,3);
});

test('429 retries remain durable and outbox recovery requeues unfinished work',async t => {
  const f=await fixture(t);
  const subscriber=await seedSubscriber(f,1);
  const event=await newEvent(f);
  await fanout(f.env,event.id);
  await assert.rejects(deliver(f.env,event.id,subscriber.id,async()=>new Response(null,{status:429,headers:{'Retry-After':'120'}})),/retry_delivery/);
  const row=await f.db.prepare('SELECT * FROM deliveries').first();
  assert.equal(row.status,'retry');
  assert.ok(row.retry_at>Date.now()+110_000);
  await f.db.prepare('UPDATE deliveries SET retry_at=0').run();
  assert.equal(await recoverOutbox(f.env),1);
  assert.deepEqual(f.queued.at(-1),{type:'push',eventId:event.id,deviceId:subscriber.id});
  await deliver(f.env,event.id,subscriber.id,async()=>new Response(null,{status:201}));
  assert.equal((await f.db.prepare('SELECT status FROM deliveries').first()).status,'sent');
});

test('test push targets only the current device, with 60-second and five-per-day limits',async t => {
  const f=await fixture(t);
  const a=await f.register(),b=await f.register();
  const browser=browserSubscription('test-own-endpoint');
  assert.equal((await f.request('/v1/subscription/test',{method:'POST',cookie:a.cookie,body:{}})).status,409);
  await f.request('/v1/subscription',{method:'PUT',cookie:a.cookie,body:{subscription:browser.subscription,topics:['review']}});
  const accepted=await f.request('/v1/subscription/test',{method:'POST',cookie:a.cookie,body:{}});
  assert.equal(accepted.status,202);
  assert.deepEqual(await accepted.json(),{ok:true,queued:true});
  assert.equal((await f.request('/v1/subscription/test',{method:'POST',cookie:a.cookie,body:{}})).status,429);
  assert.equal((await f.request('/v1/subscription/test',{method:'POST',cookie:b.cookie,body:{}})).status,409);
  for(let i=0;i<4;i++) {
    await f.db.prepare('UPDATE rate_limits SET expires_at=0 WHERE key=?').bind(`test-minute:${a.id}`).run();
    assert.equal((await f.request('/v1/subscription/test',{method:'POST',cookie:a.cookie,body:{}})).status,202);
  }
  await f.db.prepare('UPDATE rate_limits SET expires_at=0 WHERE key=?').bind(`test-minute:${a.id}`).run();
  assert.equal((await f.request('/v1/subscription/test',{method:'POST',cookie:a.cookie,body:{}})).status,429);
  const deliveries=(await f.db.prepare('SELECT * FROM deliveries').all()).results;
  assert.equal(deliveries.length,5);
  assert.ok(deliveries.every(row=>row.device_id===a.id));
  const event=await f.db.prepare('SELECT * FROM publication_events LIMIT 1').first();
  assert.equal(event.title,'ATRL 알림 테스트');
  assert.equal(event.path,'/AI_Tech_Review/');
});

test('immediate test delivery targets its requester without resending a completed article',async t => {
  const f=await fixture(t);
  const current=await f.register();
  const browser=browserSubscription('immediate-test-requester');
  await f.request('/v1/subscription',{method:'PUT',cookie:current.cookie,
    body:{subscription:browser.subscription,topics:['review']}});
  const other=await seedSubscriber(f,2,['lecture']);
  const article=await newEvent(f);
  await fanout(f.env,article.id);
  const received=[];
  const transport=async request => {
    assert.equal(request.url,browser.subscription.endpoint);
    assert.equal(request.headers.get('Urgency'),'high');
    assert.equal(request.headers.get('TTL'),'86400');
    const plaintext=ece.decrypt(Buffer.from(await request.arrayBuffer()),{
      version:'aes128gcm',privateKey:browser.client,authSecret:browser.auth});
    received.push(JSON.parse(plaintext.toString()));
    return new Response(null,{status:201});
  };
  await deliver(f.env,article.id,current.id,transport);
  const completed=await f.db.prepare('SELECT * FROM deliveries WHERE event_id=? AND device_id=?')
    .bind(article.id,current.id).first();
  assert.equal(completed.status,'sent');
  assert.equal(completed.attempts,1);

  const queuedBefore=f.queued.length;
  const response=await worker.fetch(new Request(`${API}/v1/subscription/test`,{
    method:'POST',headers:{Origin:ORIGIN,Cookie:current.cookie,'Content-Type':'application/json'},body:'{}',
  }),f.env);
  assert.equal(response.status,202);
  const testEvent=await f.db.prepare("SELECT * FROM publication_events WHERE kind='test'").first();
  assert.deepEqual(f.queued.slice(queuedBefore),[{type:'push',eventId:testEvent.id,deviceId:current.id}]);
  assert.equal((await f.db.prepare('SELECT COUNT(*) n FROM deliveries WHERE event_id=?')
    .bind(testEvent.id).first()).n,1);
  assert.equal((await f.db.prepare('SELECT COUNT(*) n FROM deliveries WHERE device_id=?')
    .bind(other.id).first()).n,0);
  await deliver(f.env,testEvent.id,current.id,transport);
  await deliver(f.env,article.id,current.id,transport);
  await deliver(f.env,testEvent.id,current.id,transport);
  assert.equal(await recoverOutbox(f.env),0);
  assert.equal(received.length,2);
  assert.equal(received[0].articleId,article.article_id);
  assert.equal(received[1].articleId,null);
  assert.equal(received[1].tag,testEvent.id);
  assert.deepEqual(await f.db.prepare('SELECT * FROM deliveries WHERE event_id=? AND device_id=?')
    .bind(article.id,current.id).first(),completed);
});

test('article and requested test deliveries encrypt matching legacy and declarative fallback content',async t => {
  const f=await fixture(t);
  const current=await f.register();
  const browser=browserSubscription('declarative-fallback-requester');
  await f.request('/v1/subscription',{method:'PUT',cookie:current.cookie,
    body:{subscription:browser.subscription,topics:['review']}});
  const article=await newEvent(f);
  await fanout(f.env,article.id);
  const response=await worker.fetch(new Request(`${API}/v1/subscription/test`,{
    method:'POST',headers:{Origin:ORIGIN,Cookie:current.cookie,'Content-Type':'application/json'},body:'{}',
  }),f.env);
  assert.equal(response.status,202);
  const testEvent=await f.db.prepare("SELECT * FROM publication_events WHERE kind='test'").first();
  const received=[];
  const transport=async request => {
    const plaintext=ece.decrypt(Buffer.from(await request.arrayBuffer()),{
      version:'aes128gcm',privateKey:browser.client,authSecret:browser.auth});
    received.push({endpoint:request.url,payload:JSON.parse(plaintext.toString()),
      ttl:request.headers.get('TTL'),urgency:request.headers.get('Urgency'),
      topic:request.headers.get('Topic'),encoding:request.headers.get('Content-Encoding')});
    return new Response(null,{status:201});
  };
  const events=[article,testEvent];
  for(const event of events) await deliver(f.env,event.id,current.id,transport);
  assert.equal(received.length,2);
  for(const [index,event] of events.entries()) {
    const result=received[index],url=`${ORIGIN}${event.path}`;
    assert.equal(result.endpoint,browser.subscription.endpoint);
    assert.equal(result.ttl,'86400');
    assert.equal(result.urgency,'high');
    assert.equal(result.topic,event.id.replace(/[^A-Za-z0-9_-]/g,'').slice(0,32));
    assert.equal(result.encoding,'aes128gcm');
    assert.deepEqual(result.payload,{title:event.title,body:event.body,url,
      articleId:event.article_id,tag:event.id,web_push:8030,mutable:true,
      notification:{title:event.title,body:event.body,navigate:url,tag:event.id,
        icon:`${ORIGIN}/AI_Tech_Review/assets/apple-touch-icon.png`,
        data:{articleId:event.article_id}}});
    for(const field of ['app_badge','silent','renotify']) {
      assert.equal(Object.hasOwn(result.payload,field),false);
      assert.equal(Object.hasOwn(result.payload.notification,field),false);
    }
    const encoded=JSON.stringify(result.payload);
    for(const secret of [f.env.VAPID_PRIVATE_KEY,f.env.READER_PUBLISH_TOKEN,current.cookie,
      browser.subscription.endpoint,browser.subscription.keys.p256dh,browser.subscription.keys.auth]) {
      assert.equal(encoded.includes(secret),false);
    }
  }
});

test('PDF lecture delivery changes only the matching reader navigation and preserves canonical publication identity',async t => {
  const f=await fixture(t);
  const subscriber=await seedSubscriber(f,1,['review','lecture']);
  const cases=[
    {article:{...item('public-notes','lecture'),path:'/AI_Tech_Review/archive/files/public-notes.pdf'},
      navigate:`${ORIGIN}/AI_Tech_Review/lectures/reader/?id=public-notes`},
    {article:{...item('requested-notes','lecture'),path:'/AI_Tech_Review/archive/files/other-notes.pdf'}},
    {article:item('web-course','lecture')},
    {article:{...item('UPPER-notes','lecture'),path:'/AI_Tech_Review/archive/files/UPPER-notes.pdf'}},
    {article:{...item('notes.v1','lecture'),path:'/AI_Tech_Review/archive/files/notes.v1.pdf'}},
    {article:item('regular-review')},
  ];
  await f.sync();
  const result=await f.sync({revision:revision('b'),articles:[item(),...cases.map(value=>value.article)]});
  assert.equal(result.status,200);
  assert.equal((await result.json()).newArticles,cases.length);
  const events=(await f.db.prepare('SELECT * FROM publication_events ORDER BY article_id').all()).results;
  assert.equal(events.length,cases.length);
  for(const event of events) await fanout(f.env,event.id);
  const publicationEventsBefore=(await f.db.prepare('SELECT * FROM publication_events ORDER BY article_id').all()).results;
  const queuedBefore=f.queued.length;
  const sent=[];
  for(const event of events) {
    const expected=cases.find(value=>value.article.id===event.article_id);
    assert.ok(expected);
    const canonical=`${ORIGIN}${expected.article.path}`;
    await deliver(f.env,event.id,subscriber.id,async request => {
      const encrypted=Buffer.from(await request.arrayBuffer());
      const plaintext=ece.decrypt(encrypted,{version:'aes128gcm',
        privateKey:subscriber.client,authSecret:subscriber.auth});
      const payload=JSON.parse(plaintext.toString());
      assert.equal(payload.url,canonical,'legacy identity retains the public canonical path');
      assert.equal(payload.notification.navigate,expected.navigate || canonical);
      assert.equal(payload.articleId,expected.article.id);
      assert.deepEqual(payload.notification.data,{articleId:expected.article.id});
      assert.equal(payload.tag,event.id);
      assert.equal(payload.mutable,true);
      assert.equal(request.headers.get('TTL'),'86400');
      assert.equal(request.headers.get('Urgency'),'high');
      sent.push(payload);
      return new Response(null,{status:201});
    });
  }
  assert.equal(sent.length,cases.length);
  assert.equal(f.queued.length,queuedBefore,'navigation does not enqueue another event or delivery');
  assert.deepEqual((await f.db.prepare('SELECT * FROM publication_events ORDER BY article_id').all()).results,publicationEventsBefore,
    'delivery navigation leaves the durable event and canonical path unchanged');
  const articles=(await f.db.prepare('SELECT id,path FROM articles ORDER BY id').all()).results;
  for(const {article} of cases) assert.deepEqual(articles.find(value=>value.id===article.id),{id:article.id,path:article.path});
  let repeated=0;
  for(const event of events) await deliver(f.env,event.id,subscriber.id,async()=>{repeated++;return new Response(null,{status:201});});
  assert.equal(repeated,0,'completed delivery must not send again');
});

test('maximum multilingual titles and longest review/PDF paths fit encrypted declarative deliveries',async t => {
  const f=await fixture(t);
  const subscriber=await seedSubscriber(f,1,['review','lecture']);
  const identifier='a'.repeat(180),title='한漢あ'.repeat(80);
  assert.equal(title.length,240);
  assert.equal(Buffer.byteLength(title),720);
  await f.sync();
  const response=await f.sync({revision:revision('b'),articles:[item(),
    {...item(identifier),title},
    {...item(identifier,'lecture'),title,path:`/AI_Tech_Review/archive/files/${identifier}.pdf`},
  ]});
  assert.equal(response.status,200);
  assert.equal((await response.json()).newArticles,2);
  const events=(await f.db.prepare('SELECT * FROM publication_events ORDER BY topic').all()).results;
  const sizes=[];
  for(const event of events) {
    await fanout(f.env,event.id);
    await deliver(f.env,event.id,subscriber.id,async request => {
      const encrypted=Buffer.from(await request.arrayBuffer());
      const plaintext=ece.decrypt(encrypted,{version:'aes128gcm',
        privateKey:subscriber.client,authSecret:subscriber.auth});
      const payload=JSON.parse(plaintext.toString());
      assert.equal(payload.title,title);
      assert.equal(payload.notification.title,title);
      assert.equal(payload.url,`${ORIGIN}${event.path}`);
      assert.equal(payload.notification.navigate,event.topic==='lecture'
        ? `${ORIGIN}/AI_Tech_Review/lectures/reader/?id=${identifier}` : payload.url);
      assert.equal(payload.mutable,true,'declarative delivery must request the receipt/badge worker');
      assert.deepEqual(payload.notification.data,{articleId:event.article_id},
        'native PushEvent has no raw event.data; the proposed notification must carry the article identity');
      assert.equal(payload.articleId,event.article_id);
      sizes.push({plaintext:plaintext.length,encrypted:encrypted.length});
      return new Response(null,{status:201});
    });
  }
  assert.equal(sizes.length,2);
  assert.ok(sizes.every(size=>size.plaintext<=3000 && size.encrypted<4096),JSON.stringify(sizes));
});

test('queue consumer acknowledges terminal/successful messages without retrying a whole batch',async t => {
  const f=await fixture(t);
  let acknowledgements=0,retries=0;
  await worker.queue({messages:[{body:{type:'invalid'},ack(){acknowledgements++;},retry(){retries++;}},{body:{type:'push',eventId:'missing',deviceId:'missing'},ack(){acknowledgements++;},retry(){retries++;}}]},f.env);
  assert.equal(acknowledgements,2);
  assert.equal(retries,0);
});

test('existing published catalog preserves lecture IDs, web slugs and PDF-only lectures',async t => {
  let feed;
  try { feed=JSON.parse(await readFile(join(ROOT,'../../../site/reader-publications.json'),'utf8')); }
  catch(error) { if(error.code==='ENOENT') {t.skip('generated site catalog is absent');return;} throw error; }
  const normalized=normalizeFeed(feed);
  assert.equal(normalized.articles.length,feed.articles.length);
  assert.ok(normalized.articles.some(article=>article.topic==='lecture' && article.path.endsWith('.pdf')));
  for(const path of ['/AI_Tech_Review/lectures/../private/','https://example.com/lectures/test/','/AI_Tech_Review/archive/files/../../private.pdf']) {
    assert.throws(()=>normalizeFeed({revision:revision('d'),articles:[{...item('notes','lecture'),path}]}),/invalid_article_path/);
  }
});

test('full 500-article catalog updates remain one transactional SQL batch',async t => {
  const f=await fixture(t);
  const articles=Array.from({length:500},(_,i)=>item(`catalog-${i}`));
  const initial=await f.sync({revision:revision('d'),articles});
  assert.equal(initial.status,200,await initial.clone().text());
  assert.equal((await f.db.prepare('SELECT count(*) n FROM articles WHERE active=1').first()).n,500);
  const discovery=await f.request('/v1/discovery');
  assert.equal(discovery.status,200);
  assert.equal((await discovery.json()).articles.length,500);
  const updated=await f.sync({revision:revision('e'),articles:articles.map(article=>({...article,title:'수정 제목'}))});
  assert.equal(updated.status,200,await updated.clone().text());
  assert.equal((await updated.json()).newArticles,0);
  assert.equal((await f.db.prepare('SELECT count(*) n FROM publication_events').first()).n,0);
  assert.equal((await f.sync({revision:revision('f'),articles:[...articles,item('too-many')]})).status,400);
  await f.db.prepare("INSERT INTO articles(id,path,title,published_at,topic,created_at,updated_at) VALUES('bypassed-limit','/AI_Tech_Review/reviews/bypassed-limit/','Limit fixture','2026-10-25','review',1,1)").run();
  assert.equal((await f.request('/v1/discovery')).status,503);
});

test('development cookies require both explicit local settings and a loopback API host',async t => {
  const f=await fixture(t,{DEV_ALLOWED_ORIGINS:'http://localhost:8000',DEV_ALLOW_INSECURE_COOKIE:'true'});
  const local=await f.mf.dispatchFetch('http://localhost:8787/v1/devices',{method:'POST',headers:{Origin:'http://localhost:8000','Content-Type':'application/json'},body:'{}'});
  assert.equal(local.status,201);
  const cookie=local.headers.get('Set-Cookie');
  assert.match(cookie,/^reader_session=/);
  assert.equal(cookie.includes('; Secure'),false);
  assert.equal(local.headers.get('Access-Control-Allow-Origin'),'http://localhost:8000');
  const production=await f.request('/v1/devices',{method:'POST',body:{},origin:'http://localhost:8000'});
  assert.match(production.headers.get('Set-Cookie'),/^__Host-reader_session=/);
  assert.ok(production.headers.get('Set-Cookie').includes('; Secure'));
});

test('server expires year-old device tokens, and invalid development configuration stays closed',async t => {
  const f=await fixture(t);
  const current=await f.register();
  await f.db.prepare('UPDATE devices SET created_at=? WHERE id=?').bind(Date.now()-366*86_400_000,current.id).run();
  assert.equal((await f.request('/v1/subscription',{cookie:current.cookie})).status,401);
  const bad=await fixture(t,{DEV_ALLOWED_ORIGINS:'https://evil.example'});
  const response=await bad.request('/v1/config');
  assert.equal(response.status,503);
  assert.equal(response.headers.has('Access-Control-Allow-Origin'),false);
  assert.equal((await response.json()).error,'invalid_development_config');
});

const metricEvent=(articleId=null,type='open',visitorId=randomUUID(),eventId=randomUUID())=>({type,articleId,visitorId,eventId});
const postMetric=(f,body,extra={})=>f.request('/v1/metrics/events',{method:'POST',body,...extra});

test('public metrics start at rollout without creating a device session or exposing identifiers',async t=>{
  const f=await fixture(t);
  const response=await f.request('/v1/metrics',{origin:null});
  assert.equal(response.status,200);
  assert.equal(response.headers.has('Set-Cookie'),false);
  const body=await response.json();
  assert.deepEqual(Object.keys(body).sort(),['article','ok','since','site']);
  assert.ok(Math.abs(Date.now()-Date.parse(body.since))<10_000);
  assert.deepEqual(body.site,{visitors:0,todayVisitors:0,opens:0,shares:0,copies:0,activeSubscribers:0,subscriptionRegistrations:0,articleNotificationsSent:0});
  assert.equal(body.article,null);
  assert.equal((await f.db.prepare('SELECT count(*) n FROM devices').first()).n,0);
  assert.equal((await f.request('/v1/metrics',{origin:'https://evil.example'})).status,403);
  for(const path of ['/v1/metrics?articleId=','/v1/metrics?deviceId=secret','/v1/metrics?articleId=a&articleId=b']) {
    assert.equal((await f.request(path)).status,400);
  }
  assert.equal((await f.request('/v1/metrics?articleId=unknown')).status,404);
});

test('metrics deduplicate concurrent browser/day/article opens and share canonical article IDs',async t=>{
  const f=await fixture(t);
  await f.sync({revision:revision('a'),articles:[item(),item('second')]});
  const event=metricEvent(item().id);
  const responses=await Promise.all(Array.from({length:12},()=>postMetric(f,event)));
  for(const response of responses) assert.equal(response.status,200,await response.clone().text());
  let body=await (await f.request(`/v1/metrics?articleId=${item().id}`)).json();
  assert.deepEqual(body.article,{id:item().id,opens:1,shares:0,copies:0});
  assert.equal(body.site.visitors,1);
  assert.equal(body.site.todayVisitors,1);
  await postMetric(f,{...event,eventId:randomUUID()});
  await postMetric(f,{...event,eventId:randomUUID(),articleId:'second'});
  await postMetric(f,{...event,eventId:randomUUID(),articleId:null});
  await postMetric(f,metricEvent(item().id));
  body=await (await f.request(`/v1/metrics?articleId=${item().id}`)).json();
  assert.equal(body.site.visitors,2);
  assert.equal(body.site.todayVisitors,2);
  assert.equal(body.site.opens,3);
  assert.equal(body.article.opens,2);
  assert.equal((await f.db.prepare('SELECT count(*) n FROM devices').first()).n,0);
  assert.equal(responses[0].headers.has('Set-Cookie'),false);
});

test('share and copy use idempotent action IDs without storing raw browser/event identifiers',async t=>{
  const f=await fixture(t);
  await f.sync({revision:revision('a'),articles:[item(),item('second')]});
  const event=metricEvent(item().id,'share');
  for(const response of await Promise.all(Array.from({length:8},()=>postMetric(f,event)))) assert.equal(response.status,200);
  await postMetric(f,{...event,type:'copy'});
  await postMetric(f,{...event,articleId:'second'});
  const copied={...event,type:'copy',eventId:randomUUID()};
  await postMetric(f,copied);
  await postMetric(f,copied);
  const body=await (await f.request(`/v1/metrics?articleId=${item().id}`)).json();
  assert.equal(body.site.shares,1);
  assert.equal(body.site.copies,1);
  assert.deepEqual(body.article,{id:item().id,opens:0,shares:1,copies:1});
  assert.deepEqual((await (await f.request('/v1/metrics?articleId=second')).json()).article,{id:'second',opens:0,shares:0,copies:0});
  const stored={};
  for(const table of ['metrics_visitors','metrics_daily_visitors','metrics_daily_opens','metrics_actions','rate_limits']) stored[table]=(await f.db.prepare(`SELECT * FROM ${table}`).all()).results;
  const serialized=JSON.stringify(stored);
  for(const privateValue of [event.visitorId,event.eventId,copied.eventId,'198.51.100.10']) assert.equal(serialized.includes(privateValue),false);
  assert.equal(JSON.stringify(body).includes(event.visitorId),false);
});

test('metric writes validate Origin, strict fields, UUIDs, article catalog and bounded JSON',async t=>{
  const f=await fixture(t);
  await f.sync();
  const event=metricEvent(item().id);
  assert.equal((await postMetric(f,event,{origin:null})).status,403);
  assert.equal((await postMetric(f,event,{origin:'https://infant83.io.evil.example'})).status,403);
  for(const body of [{...event,unexpected:true},{...event,visitorId:'device'},{...event,visitorId:[event.visitorId]},{...event,eventId:[event.eventId]},{...event,eventId:{}},{...event,eventId:'00000000-0000-0000-0000-000000000000'},{...event,type:'click'},{...event,type:'share',articleId:null},{...event,articleId:7}]) {
    assert.equal((await postMetric(f,body)).status,400);
  }
  assert.equal((await postMetric(f,{...event,articleId:'not-published'})).status,404);
  assert.equal((await postMetric(f,{...event,visitorId:'x'.repeat(600)})).status,413);
  assert.equal((await f.request('/v1/metrics/events?articleId=ignored',{method:'POST',body:event})).status,400);
  await f.db.prepare('UPDATE articles SET active=0').run();
  assert.equal((await postMetric(f,event)).status,404);
  assert.equal((await f.request(`/v1/metrics?articleId=${item().id}`)).status,404);
  assert.equal((await f.db.prepare('SELECT visitors FROM metrics_state').first()).visitors,0);
});

test('prefetch, common crawlers and browser privacy opt-outs do not inflate metrics',async t=>{
  const f=await fixture(t);
  await f.sync();
  for(const headers of [{'Sec-Purpose':'prefetch;prerender'},{Purpose:'prefetch'},{'User-Agent':'Googlebot/2.1'},{'User-Agent':'HeadlessChrome/123'},{'Sec-GPC':'1'},{DNT:'1'},{'X-ATRL-Internal':'1'}]) {
    assert.equal((await postMetric(f,metricEvent(item().id),{headers})).status,200);
  }
  const summary=await (await f.request('/v1/metrics')).json();
  assert.equal(summary.site.visitors,0);
  assert.equal(summary.site.opens,0);
  assert.equal((await f.db.prepare('SELECT count(*) n FROM rate_limits').first()).n,0);
});

test('metrics apply bounded browser and IP limits without incrementing rejected actions',async t=>{
  const f=await fixture(t);
  await f.sync();
  const event=metricEvent(item().id,'copy');
  const visitorHash=await sha256(`${f.env.RATE_LIMIT_SALT}:metrics-visitor:${event.visitorId}`);
  const bucket=Math.floor(Date.now()/3_600_000);
  await f.db.prepare('INSERT INTO rate_limits(key,hits,expires_at) VALUES(?,?,?)').bind(`metrics-visitor:${visitorHash}:${bucket}`,120,Date.now()+3_600_000).run();
  const limited=await postMetric(f,event);
  assert.equal(limited.status,429);
  assert.equal(limited.headers.get('Retry-After'),'60');
  const next=metricEvent(item().id,'share');
  const ipHash=await sha256(`${f.env.RATE_LIMIT_SALT}:metrics-ip:${Math.floor(Date.now()/86_400_000)}:198.51.100.10`);
  await f.db.prepare('INSERT INTO rate_limits(key,hits,expires_at) VALUES(?,?,?)').bind(`metrics-ip:${ipHash}:${bucket}`,600,Date.now()+3_600_000).run();
  assert.equal((await postMetric(f,next)).status,429);
  assert.equal((await f.db.prepare('SELECT shares,copies,visitors FROM metrics_state').first()).visitors,0);
});

test('KST day boundaries and dedupe retention preserve durable aggregate counts',async t=>{
  assert.equal(kstDay(Date.parse('2026-10-25T14:59:59.999Z')),'2026-10-25');
  assert.equal(kstDay(Date.parse('2026-10-25T15:00:00.000Z')),'2026-10-26');
  const f=await fixture(t);
  await f.sync();
  const event=metricEvent(item().id);
  await postMetric(f,event);
  await postMetric(f,{...event,type:'share',eventId:randomUUID()});
  const before=await (await f.request('/v1/metrics')).json();
  for(const table of ['metrics_daily_visitors','metrics_daily_opens','metrics_actions']) await f.db.prepare(`UPDATE ${table} SET expires_at=0`).run();
  await pruneMetrics(f.env);
  for(const table of ['metrics_daily_visitors','metrics_daily_opens','metrics_actions']) assert.equal((await f.db.prepare(`SELECT count(*) n FROM ${table}`).first()).n,0);
  assert.deepEqual(await (await f.request('/v1/metrics')).json(),before);
  assert.equal((await f.db.prepare('SELECT count(*) n FROM metrics_visitors').first()).n,1);
});

test('subscription metrics count active transitions, excluding saves, concurrent repeats and endpoint migration',async t=>{
  const f=await fixture(t);
  const a=await f.register(),b=await f.register();
  const browser=browserSubscription('metrics-subscribe');
  const save=(who,subscription=browser.subscription,selected=['review'])=>f.request('/v1/subscription',{method:'PUT',cookie:who.cookie,body:{subscription,topics:selected}});
  for(const response of await Promise.all(Array.from({length:4},()=>save(a)))) assert.equal(response.status,200,await response.clone().text());
  let summary=await (await f.request('/v1/metrics')).json();
  assert.equal(summary.site.activeSubscribers,1);
  assert.equal(summary.site.subscriptionRegistrations,1);
  await save(a,browser.subscription,['lecture']);
  const rotated={...browser.subscription,endpoint:'https://web.push.apple.com/metrics-rotated-endpoint'};
  await save(a,rotated);
  await save(b,rotated);
  summary=await (await f.request('/v1/metrics')).json();
  assert.equal(summary.site.activeSubscribers,1);
  assert.equal(summary.site.subscriptionRegistrations,1);
  await f.request('/v1/subscription',{method:'DELETE',cookie:b.cookie});
  await save(b,rotated);
  summary=await (await f.request('/v1/metrics')).json();
  assert.equal(summary.site.subscriptionRegistrations,2);
  await f.db.prepare('UPDATE subscriptions SET expiration_time=1 WHERE device_id=?').bind(b.id).run();
  assert.equal((await (await f.request('/v1/metrics')).json()).site.activeSubscribers,0);
  await save(b,rotated);
  assert.equal((await (await f.request('/v1/metrics')).json()).site.subscriptionRegistrations,3);
});

test('public notification metrics include accepted article sends and active baseline, excluding test alerts',async t=>{
  const f=await fixture(t);
  const subscriber=await seedSubscriber(f,'baseline');
  let summary=await (await f.request('/v1/metrics')).json();
  assert.equal(summary.site.activeSubscribers,1);
  assert.equal(summary.site.subscriptionRegistrations,0);
  const event=await newEvent(f);
  await fanout(f.env,event.id);
  await deliver(f.env,event.id,subscriber.id,async()=>new Response(null,{status:201}));
  // A duplicate transition or manual retry must not count the same delivery again.
  await f.db.prepare("UPDATE deliveries SET status='sent' WHERE event_id=? AND device_id=?").bind(event.id,subscriber.id).run();
  await f.db.prepare("UPDATE deliveries SET status='retry' WHERE event_id=? AND device_id=?").bind(event.id,subscriber.id).run();
  await f.db.prepare("UPDATE deliveries SET status='sent' WHERE event_id=? AND device_id=?").bind(event.id,subscriber.id).run();
  const own=await f.register();
  const browser=browserSubscription('metrics-test-notification');
  await f.request('/v1/subscription',{method:'PUT',cookie:own.cookie,body:{subscription:browser.subscription,topics:['review']}});
  await f.request('/v1/subscription/test',{method:'POST',cookie:own.cookie,body:{}});
  const testEvent=await f.db.prepare("SELECT id FROM publication_events WHERE kind='test'").first();
  await deliver(f.env,testEvent.id,own.id,async()=>new Response(null,{status:201}));
  summary=await (await f.request('/v1/metrics')).json();
  assert.equal(summary.site.articleNotificationsSent,1);
  assert.equal(summary.site.activeSubscribers,2);
  assert.equal(summary.site.subscriptionRegistrations,1);
  assert.equal((await f.db.prepare('SELECT metrics_counted FROM deliveries WHERE event_id=? AND device_id=?').bind(event.id,subscriber.id).first()).metrics_counted,1);
});

test('metrics migration seeds only historical accepted article sends, not historical visits or test alerts',async t=>{
  const f=await fixture(t,{},async db=>{
    await db.batch([
      db.prepare("INSERT INTO devices(id,token_hash,created_at) VALUES('old-device','old-hash',1)"),
      db.prepare("INSERT INTO articles(id,path,title,published_at,topic,created_at,updated_at) VALUES('old-article','/AI_Tech_Review/reviews/old-article/','Old article','2026-10-01','review',1,1)"),
      db.prepare("INSERT INTO publication_events(id,kind,article_id,title,body,path,created_at) VALUES('old-event','article','old-article','Old article','Body','/AI_Tech_Review/reviews/old-article/',1)"),
      db.prepare("INSERT INTO publication_events(id,kind,title,body,path,created_at) VALUES('old-test','test','Test','Test','/AI_Tech_Review/',1)"),
      db.prepare("INSERT INTO deliveries(event_id,device_id,subscription_version,status,created_at,sent_at) VALUES('old-event','old-device','old-version','sent',1,2)"),
      db.prepare("INSERT INTO deliveries(event_id,device_id,subscription_version,status,created_at,sent_at) VALUES('old-test','old-device','old-version','sent',1,2)"),
    ]);
  });
  const summary=await (await f.request('/v1/metrics')).json();
  assert.equal(summary.site.articleNotificationsSent,1);
  for(const field of ['visitors','todayVisitors','opens','shares','copies','subscriptionRegistrations']) assert.equal(summary.site[field],0);
  assert.equal((await f.db.prepare("SELECT metrics_counted FROM deliveries WHERE event_id='old-event'").first()).metrics_counted,1);
  assert.equal((await f.db.prepare("SELECT metrics_counted FROM deliveries WHERE event_id='old-test'").first()).metrics_counted,0);
});

test('a failed counter transaction rolls back visitor and article dedupe keys with aggregates',async t=>{
  const f=await fixture(t);
  await f.sync();
  await f.db.prepare("CREATE TRIGGER metrics_test_abort BEFORE INSERT ON metrics_articles BEGIN SELECT RAISE(ABORT,'test rollback'); END").run();
  const response=await postMetric(f,metricEvent(item().id));
  assert.equal(response.status,500);
  assert.deepEqual(await response.json(),{ok:false,error:'server_error'});
  for(const table of ['metrics_visitors','metrics_daily_visitors','metrics_daily_opens','metrics_articles']) assert.equal((await f.db.prepare(`SELECT count(*) n FROM ${table}`).first()).n,0);
  const summary=await (await f.request('/v1/metrics')).json();
  assert.equal(summary.site.visitors,0);
  assert.equal(summary.site.opens,0);
});

test('discovery ranges use inclusive KST days and strict bounded custom dates',()=>{
  const range=query=>discoveryRange(new URL(`https://api.infant83.io/v1/discovery${query}`),Date.parse('2026-10-25T15:00:00.000Z'));
  assert.deepEqual(range(''),{from:null,to:null,period:'all'});
  assert.deepEqual(range('?period=all'),{from:null,to:null,period:'all'});
  assert.deepEqual(range('?period=7d'),{from:'2026-10-20',to:'2026-10-26',period:'7d'});
  assert.deepEqual(range('?period=30d'),{from:'2026-09-27',to:'2026-10-26',period:'30d'});
  assert.deepEqual(range('?period=90d'),{from:'2026-07-29',to:'2026-10-26',period:'90d'});
  assert.deepEqual(range('?from=2024-02-29&to=2024-02-29'),{from:'2024-02-29',to:'2024-02-29',period:'custom'});
  assert.deepEqual(range('?from=2016-10-18&to=2026-10-25'),{from:'2016-10-18',to:'2026-10-25',period:'custom'});
  for(const query of ['?period=','?period=1d','?period=7d&period=30d','?from=2026-01-01','?to=2026-01-01','?from=2026-01-01&to=2026-01-02&period=all','?from=2026-02-30&to=2026-03-01','?from=2026-01-02&to=2026-01-01','?from=2026-1-01&to=2026-01-02','?from=2016-10-17&to=2026-10-25','?from=2026-01-01&from=2026-01-01&to=2026-01-02','?limit=50']) {
    assert.throws(()=>range(query),/invalid_/);
  }
});

test('discovery exposes only sorted active catalog totals with no session or reader identifiers',async t=>{
  const f=await fixture(t);
  const empty=await f.request('/v1/discovery',{origin:null});
  assert.equal(empty.status,200);
  assert.deepEqual((await empty.json()).articles,[]);
  assert.equal(empty.headers.has('Set-Cookie'),false);
  assert.equal(empty.headers.get('Cache-Control'),'public, max-age=30');
  assert.equal(empty.headers.get('Vary'),'Origin');
  await f.sync({revision:revision('a'),articles:[item('z-last'),item('a-first'),item('removed')]});
  await f.sync({revision:revision('b'),articles:[item('z-last'),item('a-first')]});
  const body=await (await f.request('/v1/discovery')).json();
  assert.ok(Number.isFinite(Date.parse(body.since)));
  assert.match(body.activitySince,/^\d{4}-\d{2}-\d{2}$/);
  assert.deepEqual(body.range,{from:null,to:null,period:'all'});
  assert.deepEqual(body.articles,[{id:'a-first',opens:0,likes:0,shares:0,copies:0,periodOpens:0,periodLikes:0},{id:'z-last',opens:0,likes:0,shares:0,copies:0,periodOpens:0,periodLikes:0}]);
  assert.deepEqual(Object.keys(body).sort(),['activitySince','articles','ok','range','since']);
  assert.equal((await f.db.prepare('SELECT COUNT(*) n FROM devices').first()).n,0);
  assert.equal((await f.request('/v1/discovery',{origin:'https://evil.example'})).status,403);
  for(const query of ['?period=100d','?from=bad&to=bad','?period=all&deviceId=private']) assert.equal((await f.request('/v1/discovery'+query)).status,400);
  assert.equal((await f.request('/v1/discovery',{method:'POST',body:{}})).status,404);
});

test('discovery activity windows sort by daily opens while card totals remain all-time',async t=>{
  const f=await fixture(t);
  await f.sync({revision:revision('a'),articles:[item('article-a'),item('article-b')]});
  const visitor=randomUUID();
  await postMetric(f,metricEvent('article-a','open',visitor));
  await postMetric(f,metricEvent('article-a','open',visitor));
  await postMetric(f,metricEvent('article-a','share',visitor));
  await postMetric(f,metricEvent('article-a','copy',visitor));
  const today=kstDay(),oldDay=kstDay(Date.now()-10*86_400_000);
  await f.db.prepare('INSERT INTO metrics_daily_opens(day,visitor_hash,article_id,expires_at) VALUES(?,?,?,?)').bind(oldDay,'fixture-old','article-a',Date.now()).run();
  const all=await (await f.request('/v1/discovery')).json();
  assert.deepEqual(all.articles[0],{id:'article-a',opens:2,likes:0,shares:1,copies:1,periodOpens:2,periodLikes:0});
  const recent=await (await f.request('/v1/discovery?period=7d')).json();
  assert.deepEqual(recent.articles[0],{id:'article-a',opens:2,likes:0,shares:1,copies:1,periodOpens:1,periodLikes:0});
  const historical=await (await f.request(`/v1/discovery?from=${oldDay}&to=${oldDay}`)).json();
  assert.equal(historical.articles[0].periodOpens,1);
  assert.equal(historical.articles[0].opens,2);
  const current=await f.db.prepare('SELECT * FROM metrics_article_daily WHERE day=? AND article_id=?').bind(today,'article-a').first();
  assert.deepEqual({opens:current.opens,shares:current.shares,copies:current.copies},{opens:1,shares:1,copies:1});
  let prepared=0;
  const wrapped={...f.env,DB:{prepare(sql){prepared++;return f.env.DB.prepare(sql);},batch(statements){return f.env.DB.batch(statements);}}};
  await reviewDiscovery(wrapped,{from:today,to:today,period:'custom'});
  assert.equal(prepared,2,'one two-statement batch regardless of article count');
});

test('period likes are currently retained likes created in the selected window, not historical clicks',async t=>{
  const f=await fixture(t);
  await f.sync();
  const a=await f.register(),b=await f.register();
  const path=`/v1/articles/${item().id}/like`;
  for(const response of await Promise.all(Array.from({length:4},()=>f.request(path,{method:'PUT',cookie:a.cookie,body:{liked:true}})))) assert.equal(response.status,200);
  await f.db.prepare('INSERT INTO likes(article_id,device_id,created_at) VALUES(?,?,?)').bind(item().id,b.id,Date.now()-10*86_400_000).run();
  let all=await (await f.request('/v1/discovery')).json();
  assert.equal(all.articles[0].likes,2);
  assert.equal(all.articles[0].periodLikes,2);
  let recent=await (await f.request('/v1/discovery?period=7d')).json();
  assert.equal(recent.articles[0].likes,2);
  assert.equal(recent.articles[0].periodLikes,1);
  await f.request(path,{method:'PUT',cookie:a.cookie,body:{liked:false}});
  recent=await (await f.request('/v1/discovery?period=7d')).json();
  assert.equal(recent.articles[0].likes,1);
  assert.equal(recent.articles[0].periodLikes,0);
  await f.request(path,{method:'PUT',cookie:a.cookie,body:{liked:true}});
  recent=await (await f.request('/v1/discovery?period=7d')).json();
  assert.equal(recent.articles[0].likes,2);
  assert.equal(recent.articles[0].periodLikes,1);
  await f.db.prepare('DELETE FROM devices WHERE id=?').bind(a.id).run();
  all=await (await f.request('/v1/discovery')).json();
  assert.equal(all.articles[0].likes,1,'device deletion cascades subtract the current aggregate');
});

test('like day movement uses KST midnight and maintains one current total',async t=>{
  const f=await fixture(t);
  await f.sync();
  const a=await f.register();
  await f.db.prepare('INSERT INTO likes(article_id,device_id,created_at) VALUES(?,?,?)').bind(item().id,a.id,Date.parse('2026-10-25T14:59:59.999Z')).run();
  let before=await (await f.request('/v1/discovery?from=2026-10-25&to=2026-10-25')).json();
  assert.equal(before.articles[0].periodLikes,1);
  await f.db.prepare('UPDATE likes SET created_at=? WHERE article_id=? AND device_id=?').bind(Date.parse('2026-10-25T15:00:00.000Z'),item().id,a.id).run();
  before=await (await f.request('/v1/discovery?from=2026-10-25&to=2026-10-25')).json();
  const after=await (await f.request('/v1/discovery?from=2026-10-26&to=2026-10-26')).json();
  assert.equal(before.articles[0].periodLikes,0);
  assert.equal(after.articles[0].periodLikes,1);
  assert.equal(after.articles[0].likes,1);
});

test('daily discovery totals survive private dedupe-ledger expiry without double counting',async t=>{
  const f=await fixture(t);
  await f.sync();
  const event=metricEvent(item().id);
  await postMetric(f,event);
  await postMetric(f,{...event,type:'share',eventId:randomUUID()});
  await postMetric(f,{...event,type:'copy',eventId:randomUUID()});
  const before=await (await f.request('/v1/discovery?period=30d')).json();
  for(const table of ['metrics_daily_visitors','metrics_daily_opens','metrics_actions']) await f.db.prepare(`UPDATE ${table} SET expires_at=0`).run();
  await pruneMetrics(f.env);
  assert.deepEqual(await (await f.request('/v1/discovery?period=30d')).json(),before);
  assert.equal((await f.db.prepare('SELECT count(*) n FROM metrics_article_daily').first()).n,1);
});

test('discovery migration recovers retained actual days and likes without inventing missing daily history',async t=>{
  const today=kstDay(),old='2020-01-01';
  const f=await fixture(t,{},null,async db=>{
    await db.batch([
      db.prepare("INSERT INTO articles(id,path,title,published_at,topic,created_at,updated_at) VALUES('baseline','/AI_Tech_Review/reviews/baseline/','Baseline','2020-01-01','review',1,1)"),
      db.prepare("INSERT INTO devices(id,token_hash,created_at) VALUES('before-discovery','before-discovery-hash',1)"),
      db.prepare('INSERT INTO likes(article_id,device_id,created_at) VALUES(?,?,?)').bind('baseline','before-discovery',Date.parse(`${old}T00:00:00Z`)),
      db.prepare('INSERT INTO metrics_daily_opens(day,visitor_hash,article_id,expires_at) VALUES(?,?,?,?)').bind(today,'existing-real-key','baseline',Date.now()+86_400_000),
      db.prepare('INSERT INTO metrics_actions(event_hash,article_id,kind,expires_at) VALUES(?,?,?,?)').bind('existing-real-share-key','baseline','share',Date.now()+7*86_400_000),
      db.prepare("UPDATE metrics_articles SET opens=10,shares=5 WHERE article_id='baseline'"),
      db.prepare("UPDATE metrics_state SET since='2020-01-01T00:00:00.000Z',opens=10,shares=5 WHERE id=1"),
    ]);
  });
  const all=await (await f.request('/v1/discovery')).json();
  assert.equal(all.since,'2020-01-01T00:00:00.000Z');
  assert.equal(all.activitySince,kstDay(Date.now()-86_400_000));
  assert.deepEqual(all.articles[0],{id:'baseline',opens:10,likes:1,shares:5,copies:0,periodOpens:10,periodLikes:1});
  const current=await (await f.request(`/v1/discovery?from=${today}&to=${today}`)).json();
  assert.equal(current.articles[0].periodOpens,1);
  assert.equal(current.articles[0].periodLikes,0);
  const historical=await (await f.request(`/v1/discovery?from=${old}&to=${old}`)).json();
  assert.equal(historical.articles[0].periodOpens,0,'unknown historical daily opens remain unfilled');
  assert.equal(historical.articles[0].periodLikes,1,'existing current like has its actual creation date');
  assert.equal((await f.db.prepare('SELECT opens FROM metrics_state').first()).opens,10,'daily baseline did not replay all-time triggers');
});


test('internal and known automated likes do not change retained likes; ordinary privacy choice still permits an explicit like',async t=>{
  const f=await fixture(t);await f.sync();const who=await f.register();
  const path=`/v1/articles/${item().id}/like`;
  for(const headers of [{'X-ATRL-Internal':'1'},{'User-Agent':'HeadlessChrome/150'},{'User-Agent':'Googlebot/2.1'}]) {
    const response=await f.request(path,{method:'PUT',cookie:who.cookie,body:{liked:true},headers});
    assert.equal(response.status,200);const body=await response.json();assert.equal(body.excluded,true);assert.equal(body.count,0);assert.equal(body.liked,false);
  }
  assert.equal((await f.db.prepare('SELECT COUNT(*) n FROM likes').first()).n,0);
  const ordinary=await f.request(path,{method:'PUT',cookie:who.cookie,body:{liked:true},headers:{DNT:'1'}});
  assert.equal(ordinary.status,200);assert.equal((await ordinary.json()).count,1);
  const preserve=await f.request(path,{method:'PUT',cookie:who.cookie,body:{liked:false},headers:{'X-ATRL-Internal':'1'}});
  assert.equal((await preserve.json()).count,1,'opting out does not silently delete historical likes');
});
