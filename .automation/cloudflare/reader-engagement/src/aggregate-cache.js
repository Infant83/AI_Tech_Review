/* Public aggregate bodies only. Never cache a cookie or an authorization result. */
const TTL=30;
const exact=(value,keys)=>value && typeof value==='object' && !Array.isArray(value)
  && Object.keys(value).length===keys.length && keys.every(key=>Object.hasOwn(value,key));
const count=value=>Number.isSafeInteger(value) && value>=0;
const iso=value=>typeof value==='string' && /^\d{4}-\d{2}-\d{2}T/.test(value) && Number.isFinite(Date.parse(value));
const day=value=>typeof value==='string' && /^\d{4}-\d{2}-\d{2}$/.test(value)
  && Number.isFinite(Date.parse(value+'T00:00:00Z')) && new Date(value+'T00:00:00Z').toISOString().slice(0,10)===value;
const id=value=>typeof value==='string' && /^[A-Za-z0-9][A-Za-z0-9:_-]{0,179}$/.test(value);
function validProjection(key,value) {
  if(!value || value.ok!==true) return false;
  if(key==='presence') return exact(value,['ok','activeBrowsers','windowSeconds','generatedAt','limited'])
    && value.windowSeconds===180 && iso(value.generatedAt) && typeof value.limited==='boolean'
    && (value.limited ? value.activeBrowsers===null : count(value.activeBrowsers) && value.activeBrowsers<=1000);
  const [kind,period,to]=key.split('/'),from=new Date(Date.parse(to+'T00:00:00Z')-(Number(period.slice(0,-1))-1)*86400000).toISOString().slice(0,10);
  const common=iso(value.since) && day(value.activitySince) && exact(value.range,['period','from','to'])
    && value.range.period===period && value.range.from===from && value.range.to===to
    && Array.isArray(value.articles) && value.articles.length<=500;
  if(!common) return false;
  const ids=new Set();
  for(const row of value.articles) {
    const fields=kind==='insights' ? ['id','periodOpens'] : ['id','opens','likes','shares','copies','periodOpens','periodLikes'];
    if(!exact(row,fields) || !id(row.id) || ids.has(row.id) || fields.some(key=>key!=='id' && !count(row[key]))) return false;
    ids.add(row.id);
  }
  if(kind==='discovery') return exact(value,['ok','since','activitySince','range','articles']);
  if(!exact(value,['ok','since','activitySince','generatedAt','range','coverage','articles','daily','limits']) || !iso(value.generatedAt)
    || new Date(Date.parse(value.generatedAt)+9*3600000).toISOString().slice(0,10)!==to) return false;
  if(!exact(value.coverage,['timezone','collectionStartedOn','activityRecordedFrom','firstDayMayBePartial','todayPartial','outageHistoryAvailable'])
    || value.coverage.timezone!=='Asia/Seoul' || !day(value.coverage.collectionStartedOn)
    || value.coverage.activityRecordedFrom!==value.activitySince || value.coverage.firstDayMayBePartial!==true
    || value.coverage.todayPartial!==true || value.coverage.outageHistoryAvailable!==false) return false;
  if(!exact(value.limits,['maxArticles','maxDays','maxRows','maxBytes']) || value.limits.maxArticles!==500
    || value.limits.maxDays!==90 || value.limits.maxRows!==10000 || value.limits.maxBytes!==750000) return false;
  return Array.isArray(value.daily) && value.daily.length<=10000 && value.daily.every(row=>
    exact(row,['day','articleId','opens']) && day(row.day) && row.day>=from && row.day<=to && ids.has(row.articleId) && count(row.opens));
}
export async function cachedAggregate(key,read,cache=globalThis.caches?.default) {
  if (!/^(?:presence|(?:insights|discovery)\/(?:7d|30d|90d)\/\d{4}-\d{2}-\d{2})$/.test(key)) throw Error('invalid_aggregate_key');
  if(key!=='presence' && !day(key.split('/')[2])) throw Error('invalid_aggregate_key');
  const request=new Request(`https://api.infant83.io/_aggregate_cache/v1/${key}`);
  if (cache) {
    try {
      const hit=await cache.match(request);
      if (hit?.status===200) {
        const value=await hit.json();
        if(validProjection(key,value)) return value;
      }
    } catch { /* Cache failure must not make a public DB read unavailable. */ }
  }
  const value=await read();
  if(!validProjection(key,value)) throw Error('invalid_public_aggregate');
  const serialized=JSON.stringify(value),maximum=key==='presence' ? 4096 : key.startsWith('discovery/') ? 300000 : 750000;
  if(new TextEncoder().encode(serialized).byteLength>maximum) throw Error('invalid_public_aggregate');
  if(cache) {
    try {
      await cache.put(request,new Response(serialized,{headers:{'Content-Type':'application/json','Cache-Control':`public,max-age=${TTL}`}}));
    } catch { /* Same availability policy as a cache miss. */ }
  }
  return value;
}

// A user's confirmed like/unlike must not immediately read their prior cached count.
export async function invalidateDiscovery(now=Date.now(),cache=globalThis.caches?.default) {
  if(!cache) return;
  const day=new Date(now+9*3600000).toISOString().slice(0,10);
  for(const period of ['7d','30d','90d']) {
    try { await cache.delete(new Request(`https://api.infant83.io/_aggregate_cache/v1/discovery/${period}/${day}`)); } catch { /* Best effort; TTL still bounds staleness. */ }
  }
}
