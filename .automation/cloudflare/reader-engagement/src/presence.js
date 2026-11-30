import {ApiError,object,readJson,sha256} from './security.js';
import {excludedRequest} from './metrics.js';

const DAY=86_400_000;
const HOUR=3_600_000;
const UUID4=/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
export const PRESENCE_LIMITS=Object.freeze({
  windowSeconds:180,heartbeatSeconds:60,minUpdateSeconds:50,
  maxActive:1000,globalDaily:6000,ipHourly:600,
});
const statement=(env,sql,...values)=>env.DB.prepare(sql).bind(...values);
const changed=result=>Number(result?.meta?.changes || 0)>0;
const unavailable=()=>new ApiError('presence_unavailable',503);

function time(now) {
  if (!Number.isSafeInteger(now) || now<0 || now>8_640_000_000_000_000-DAY) throw unavailable();
  return {day:Math.floor(now/DAY),hour:Math.floor(now/HOUR)};
}

function projection(now,activeBrowsers,limited=false,extra={}) {
  return {ok:true,activeBrowsers,windowSeconds:PRESENCE_LIMITS.windowSeconds,
    generatedAt:new Date(now).toISOString(),limited,...extra};
}

function globalKey(day) { return `presence-day:${day}`; }

function activeCount(env,now) {
  // The indexed subquery never materializes more than the fixed display limit + 1.
  return statement(env,`SELECT COUNT(*) AS active FROM
    (SELECT 1 FROM metrics_presence INDEXED BY metrics_presence_expiry WHERE expires_at>? LIMIT ${PRESENCE_LIMITS.maxActive+1})`,now);
}

/** Public aggregate only. No browser, IP, account, article, or route identifiers. */
export async function presenceSummary(env,now=Date.now()) {
  const {day}=time(now);
  let results;
  try {
    results=await env.DB.batch([
      statement(env,'SELECT hits FROM rate_limits WHERE key=?',globalKey(day)),
      activeCount(env,now),
    ]);
  } catch { throw unavailable(); }
  if (!Array.isArray(results) || results.length!==2 || results.some(row=>row?.success===false || !Array.isArray(row?.results))) throw unavailable();
  const budgets=results[0].results,counts=results[1].results;
  if (budgets.length>1 || counts.length!==1) throw unavailable();
  const hits=budgets.length ? budgets[0]?.hits : 0,active=counts[0]?.active;
  if (!Number.isSafeInteger(hits) || hits<0 || !Number.isSafeInteger(active) || active<0 || active>PRESENCE_LIMITS.maxActive+1) throw unavailable();
  // A closed admission budget / full display guard means the estimate is incomplete.
  // It is intentionally unknown rather than an apparently precise zero or ceiling.
  const limited=hits>=PRESENCE_LIMITS.globalDaily || active>=PRESENCE_LIMITS.maxActive;
  return projection(now,limited ? null : active,limited);
}

async function admit(env,key,maximum,expiresAt) {
  try {
    return changed(await statement(env,`INSERT INTO rate_limits(key,hits,expires_at) VALUES(?,1,?)
      ON CONFLICT(key) DO UPDATE SET hits=hits+1 WHERE hits<?`,key,expiresAt,maximum).run());
  } catch { throw unavailable(); }
}

/** A pulse changes only short-lived presence and its cost/rate admission ledgers. */
export async function recordPresence(request,env,now=Date.now()) {
  const {day,hour}=time(now);
  if (new URL(request.url).search) throw new ApiError('invalid_fields');
  const body=object(await readJson(request,512),['visitorId']);
  if (typeof body.visitorId!=='string' || !UUID4.test(body.visitorId)) throw new ApiError('invalid_presence');
  // Exclusions happen before any hash, DB read, ledger write, or presence mutation.
  if (excludedRequest(request)) return projection(now,null,false,{excluded:true});
  if (typeof env.RATE_LIMIT_SALT!=='string' || env.RATE_LIMIT_SALT.length<32) throw new ApiError('server_not_configured',503);
  const id=body.visitorId.toLowerCase();
  const hashFor=period=>sha256(`${env.RATE_LIMIT_SALT}:presence:${period}:${id}`);
  const [hash,previousHash,nextHash,ipHash]=await Promise.all([
    hashFor(day),hashFor(day-1),hashFor(day+1),
    sha256(`${env.RATE_LIMIT_SALT}:presence-ip:${day}:${request.headers.get('CF-Connecting-IP') || 'unknown'}`),
  ]);
  let previous;
  try { previous=await statement(env,'SELECT seen_at FROM metrics_presence WHERE visitor_hash=?',hash).first(); }
  catch { throw unavailable(); }
  if (previous!==null && previous!==undefined) {
    if (!Number.isSafeInteger(previous.seen_at) || previous.seen_at<0) throw unavailable();
    if (previous.seen_at>now-PRESENCE_LIMITS.minUpdateSeconds*1000) return presenceSummary(env,now);
  }

  // Global admission is atomic and precedes the other writes. Rejected attempts
  // and races may consume an admission, so this is a cost guard, not a visit count.
  if (!await admit(env,globalKey(day),PRESENCE_LIMITS.globalDaily,(day+1)*DAY)) return projection(now,null,true);
  if (!await admit(env,`presence-ip:${ipHash}:${hour}`,PRESENCE_LIMITS.ipHourly,(hour+1)*HOUR)) return projection(now,null,true);
  try {
    await env.DB.batch([
      statement(env,'DELETE FROM metrics_presence WHERE visitor_hash=?',previousHash),
      statement(env,`INSERT INTO metrics_presence(visitor_hash,seen_at,expires_at)
        SELECT ?,?,? WHERE
          NOT EXISTS(SELECT 1 FROM metrics_presence WHERE visitor_hash=? AND expires_at>?)
          AND (EXISTS(SELECT 1 FROM metrics_presence WHERE visitor_hash=?)
            OR (SELECT COUNT(*) FROM
              (SELECT 1 FROM metrics_presence INDEXED BY metrics_presence_expiry WHERE expires_at>? LIMIT ${PRESENCE_LIMITS.maxActive+1}))<${PRESENCE_LIMITS.maxActive})
        ON CONFLICT(visitor_hash) DO UPDATE SET seen_at=excluded.seen_at,expires_at=excluded.expires_at
          WHERE metrics_presence.seen_at<=?`,
        hash,now,now+PRESENCE_LIMITS.windowSeconds*1000,nextHash,now,hash,now,now-PRESENCE_LIMITS.minUpdateSeconds*1000),
    ]);
  } catch { throw unavailable(); }
  return presenceSummary(env,now);
}

/** Reuse the existing cleanup cron; no dedicated timer or retained activity log. */
export async function prunePresence(env,now=Date.now()) {
  time(now);
  try { await statement(env,'DELETE FROM metrics_presence WHERE expires_at<=?',now).run(); }
  catch { throw unavailable(); }
}
