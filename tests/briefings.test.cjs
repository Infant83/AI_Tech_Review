const test = require('node:test'), assert = require('node:assert/strict');
const fs = require('node:fs'), vm = require('node:vm'), crypto = require('node:crypto');
const activity = new (require('node:events').EventEmitter)();
const changed = () => activity.emit('change');
const source = fs.readFileSync(require('node:path').join(__dirname, '../scripts/assets/briefings.js'), 'utf8');
const fields = ['id','date','series','title','title_en','summary','summary_en','tags','language','href','editorial_href','editorial_en_href'];
function records() {
  return Array.from({length: 27}, (_, i) => ({id:'brief-'+i, date:i===0?'2024-03-02':i===25?'2024-03-03':i===26?'2024-01-01':`2024-02-${String(29-Math.floor((i-1)/2)).padStart(2,'0')}`,
    series:'daily-quantum',title:'한글 '+i,title_en:'English '+i,summary:'설명 '+i,summary_en:'Summary '+i,tags:['Quantum'],language:'ko',
    href:`archive/files/brief-${i}.pdf`,editorial_href:i%2?'briefings/2024-02-29/index.html':null,editorial_en_href:i%2?'briefings/2024-02-29/en/index.html':null}));
}
function payload(rows=records()) { return {document_columns:Object.fromEntries(fields.map(key=>[key, rows.map(row=>row[key])])),months:['2024-03','2024-02','2024-01'],latest_month:'2024-03'}; }
class Node {
  constructor(tag='div', text='') { this.tagName=tag;this.children=[];this.dataset={};this.attrs={};this.style={};this.listeners={};this.className='';this._text=text;this.value='';this.hidden=false;this.disabled=false;this.selectionStart=0;this.classList={add:name=>{this.className+=' '+name;}}; }
  append(...nodes) { for(let node of nodes) { if(typeof node==='string')node=new Node('#text',node); if(node.parentNode)node.parentNode.children=node.parentNode.children.filter(x=>x!==node);node.parentNode=this;this.children.push(node); } changed(); }
  after(node) { this.parentNode?.append(node); }
  replaceChildren(...nodes) { this.children.forEach(node=>node.parentNode=null);this.children=[];this._text='';this.append(...nodes);changed(); }
  set textContent(value) { this.replaceChildren();this._text=String(value);changed(); }
  get textContent() { return this._text+this.children.map(x=>x.textContent).join(''); }
  setAttribute(key,value) { this.attrs[key]=String(value);changed(); }
  removeAttribute(key) { delete this.attrs[key];changed(); }
  get lastElementChild() { return this.children.at(-1); }
  addEventListener(type,fn) { (this.listeners[type]??=[]).push(fn); }
  dispatch(type,extra={}) { for(const fn of this.listeners[type]||[])fn({type,target:this,detail:0,preventDefault(){},...extra}); }
  matches(selector) {
    if(selector==='a')return this.tagName==='a';
    if(selector==='button.day-select'||selector==='button.day-select:not(:disabled)')return this.tagName==='button'&&this.className.split(' ').includes('day-select')&&(!selector.includes(':not')||!this.disabled);
    if(selector==='.day-select')return this.className.split(' ').includes('day-select');
    if(selector==='.briefing-row')return this.className==='briefing-row';
    if(selector==='.briefing-tools')return this.className==='briefing-tools';
    const match=selector.match(/^button\[data-date="([^"]+)"\]$/);return Boolean(match&&this.tagName==='button'&&this.dataset.date===match[1]);
  }
  closest(selector) { return this.matches(selector)?this:this.parentNode?.closest(selector)||null; }
  querySelectorAll(selector) { return this.children.flatMap(child=>[...(child.matches(selector)?[child]:[]),...child.querySelectorAll(selector)]); }
  querySelector(selector) { return this.querySelectorAll(selector)[0]||null; }
  contains(node) { return node===this||this.children.some(child=>child.contains(node)); }
  focus() { this.doc.activeElement=this;changed(); }
  setSelectionRange(start,end) { this.selectionStart=start;this.selectionEnd=end; }
  scrollIntoView() { this.scrolled=true;changed(); }
}
function harness(options={}) {
  const rows=options.rows||records(), columns=payload(rows), raw=options.raw||Buffer.from(JSON.stringify(options.payload||columns)+'\n');
  const path=options.path||'/AI_Tech_Review/briefings/', prefix='../'.repeat(path.split('/briefings/')[1].split('/').filter(Boolean).length+1);
  const sha=crypto.createHash('sha256').update(raw).digest('hex');
  const version=options.v2?'2':'1';
  const descriptor={format:'briefing-calendar-v'+version,src:`${prefix}assets/briefing-calendar-v${version}.json?sha=${sha}`,sha256:sha,bytes:raw.length,prefix,months:columns.months,latest_month:columns.latest_month,...options.descriptor};
  const ids={}, root=new Node(), tools=new Node();tools.className='briefing-tools';root.append(tools);
  const doc={documentElement:{lang:options.en?'en':'ko'},activeElement:null,createElement:tag=>node(tag),createTextNode:text=>node('#text',text),getElementById:id=>ids[id]||null,querySelector:selector=>selector==='[data-list-pagination]'?pagination:selector==='[data-site-search]'?(options.shared===false?null:tools):selector==='.briefing-calendar-legend'?legend:root.querySelector(selector)};
  function node(tag='div',text='') { const out=new Node(tag,text);out.doc=doc;return out; }
  root.doc=doc;tools.doc=doc;
  for(const id of ['month','prev','next','search','all-months','reset','calendar-title','calendar','day-panel','day-heading','day-content','list','count','filter-label','clear-day','empty','more']) {
    const out=node(['month'].includes(id)?'select':['prev','next','reset','clear-day','more'].includes(id)?'button':'div');ids['briefing-'+id]=out;(id==='month'?tools:root).append(out);
  }
  ids['briefing-search'].value='';ids['briefing-month'].value='2024-03';ids['briefing-count'].textContent='SSR count';ids['briefing-day-content'].textContent='SSR detail';ids['briefing-more'].hidden=true;
  const ssrRow=node('article','SSR row');ssrRow.className='briefing-row';ssrRow.dataset={id:'brief-0',date:'2024-03-02'};ssrRow.append(node('a','SSR PDF'));ids['briefing-list'].append(ssrRow);
  const day=node('button','2');day.className='day-select';day.dataset.date='2024-03-02';ids['briefing-calendar'].append(day);
  const pagination=node('nav');pagination.dataset={page:String(options.page||1),total:'27',size:'12'};root.append(pagination);
  const legend=node('p','SSR legend');root.append(legend);
  const input=node('script');
  const inline = {...columns, document_columns:Object.fromEntries(fields.map(key => [key, columns.document_columns[key].map(value =>
    ['href','editorial_href','editorial_en_href'].includes(key) && value !== null ? prefix + value : value)]))};
  input.textContent=JSON.stringify(options.inline ? inline : descriptor);ids['briefing-data']=input;root.append(input);
  const location=new URL('https://example.test'+path+(options.query||'')), events={}, requests=[]; let release;
  const held=options.hold?new Promise(resolve=>release=resolve):null;
  const fixtureCrypto = options.digestGate ? {subtle:{async digest(algorithm, bytes) {
    options.onDigest?.(algorithm, bytes);
    await options.digestGate;
    return crypto.webcrypto.subtle.digest(algorithm, bytes);
  }}} : crypto.webcrypto;
  const context={document:doc,location,URL,URLSearchParams,TextDecoder,Uint8Array,AbortController,setTimeout,clearTimeout,crypto:fixtureCrypto,
    history:{replaceState(_a,_b,url){location.href=new URL(url,location.href).href;}},window:{addEventListener(type,fn){events[type]=fn;},matchMedia:query=>({matches:Boolean(options.mobile&&query==='(max-width: 720px)')})},
    fetch:async(url,opts)=>{requests.push({url,opts});changed();if(held)await held; if(options.reject)throw Error('offline');return options.response?options.response(raw,requests.length):new Response(raw,{status:200});}};
  vm.runInNewContext(source,context);
  return {ids,root,doc,requests,day,ssrRow,pagination,location,release,events,descriptor,raw,click(id){ids['briefing-'+id].dispatch('click');},changeMonth(month){ids['briefing-month'].value=month;ids['briefing-month'].dispatch('change');},status(){return root.children.find(node=>node.className==='briefing-data-status');}};
}
const tick=()=>new Promise(resolve=>setImmediate(resolve));
// Rendering mutates the fixture DOM after asynchronous fetch/native SHA work.
// Observe that completion rather than assuming native worker-pool work finishes
// within an arbitrary number of event-loop turns. The single deadline only
// fails a stuck fixture; it does not schedule repeated checks or alter SHA.
function settle(predicate) {
  return new Promise((resolve, reject) => {
    let done = false, queued = false;
    const finish = error => {
      if (done) return;
      done = true;clearTimeout(deadline);activity.off('change', observe);
      if (error) reject(error);else resolve();
    };
    const check = () => {
      try { if (predicate()) finish(); } catch (error) { finish(error); }
    };
    const observe = () => {
      if (queued || done) return;
      queued = true;queueMicrotask(() => { queued = false;if (!done) check(); });
    };
    const deadline = setTimeout(() => finish(new Error('Fixture completion event did not arrive within 5 seconds')), 5000);
    activity.on('change', observe);check();
  });
}

test('ordinary start, shared q, focus and native links preserve SSR with zero calendar requests',()=>{
  for(const query of ['', '?q=Quantum']) { const h=harness({query});assert.equal(h.requests.length,0);assert.equal(h.ids['briefing-list'].children[0],h.ssrRow);assert.equal(h.ids['briefing-day-content'].textContent,'SSR detail');assert.equal(h.ids['briefing-more'].hidden,false);h.day.dispatch('focus');assert.equal(h.requests.length,0);assert.equal(h.day.tabIndex,0); }
});
test('single-flight keeps repeated previous-month intent and popstate latest selection',async()=>{
  const h=harness({hold:true});h.click('prev');h.click('prev');assert.equal(h.requests.length,1);assert.equal(h.ids['briefing-list'].children[0],h.ssrRow);assert.equal(h.ids['briefing-month'].value,'2024-01');
  h.location.search='?month=2024-02&date=2024-02-29';h.events.popstate();h.release();await settle(()=>h.ids['briefing-day-panel'].dataset.selected==='true');
  assert.equal(h.requests.length,1);assert.equal(h.ids['briefing-month'].value,'2024-02');assert.match(h.location.search,/date=2024-02-29/);assert.equal(h.ids['briefing-list'].children.length,2);
});
test('deep English descriptor rebases only native article/PDF links and explicit month starts once',async()=>{
  const h=harness({path:'/AI_Tech_Review/briefings/en/page/2/',en:true,query:'?month=2024-02'});await settle(()=>h.ids['briefing-list'].children[0]!==h.ssrRow);
  assert.equal(h.requests.length,1);assert.match(h.requests[0].url,/\/AI_Tech_Review\/assets\/briefing-calendar-v1\.json\?sha=[a-f0-9]{64}$/);
  const links=h.ids['briefing-list'].querySelectorAll('a');assert(links.some(a=>a.href==='../../../../briefings/2024-02-29/en/index.html'));assert(links.some(a=>a.href==='../../../../archive/files/brief-1.pdf'));
});
test('bad lengths, same-size corruption, HTTP, redirects and private columns fail closed with explicit retry',async()=>{
  const cases=[{reject:true},{raw:Buffer.from([255])},{raw:Buffer.from('not JSON')},{descriptor:{bytes:10}},{response:raw=>new Response(Buffer.from(raw).fill(32),{status:200})},{response:raw=>new Response(raw,{status:503})},{response:raw=>{const r=new Response(raw);Object.defineProperty(r,'redirected',{value:true});return r;}},{payload:(()=>{const p=payload();p.document_columns.mail_id=Array(27).fill('PRIVATE');return p;})()}];
  for(const options of cases){const h=harness(options);h.changeMonth('2024-02');await settle(()=>Boolean(h.status().querySelector('a')));assert.equal(h.ids['briefing-list'].children[0],h.ssrRow);assert.equal(h.ids['briefing-day-content'].textContent,'SSR detail');const link=h.status().querySelector('a');assert.match(link.href,/month=2024-02/);assert.equal(link.className,'briefing-clear-search');assert.equal(link.style.display,'inline-flex');assert.equal(link.style.alignItems,'center');assert.equal(h.status().children.find(x=>x.tagName==='button').className,'briefing-clear-search');assert.equal(h.requests.length,1);h.status().children.find(x=>x.tagName==='button').dispatch('click');await settle(()=>h.requests.length===2);assert.equal(h.requests[1].url,h.requests[0].url);assert.equal(h.requests[1].opts.cache,'reload');}
});
test('foreign path and descriptor binding are rejected before network access',async()=>{
  for(const descriptor of [{src:'https://foreign.test/assets/briefing-calendar-v1.json'}, {prefix:'../../'}, {sha256:'x'.repeat(64)}, {bytes:8000001}]){const h=harness({descriptor});h.click('prev');await settle(()=>Boolean(h.status().querySelector('a')));assert.equal(h.requests.length,0);assert.equal(h.ids['briefing-list'].children[0],h.ssrRow);}
});
test('legacy inline is synchronous and uses no fetch',()=>{
  const h=harness({inline:true,query:'?month=2024-02'});assert.equal(h.requests.length,0);assert.equal(h.ids['briefing-list'].children.length,12);assert.notEqual(h.ids['briefing-list'].children[0],h.ssrRow);
});
test('IME waits for composition end, preserves caret, and pending checkbox wins',async()=>{
  const h=harness({hold:true,shared:false}), input=h.ids['briefing-search'];input.dispatch('compositionstart');input.value='한글 1';input.selectionStart=3;input.dispatch('input',{isComposing:true});assert.equal(h.requests.length,0);input.dispatch('compositionend');assert.equal(h.requests.length,1);h.ids['briefing-all-months'].checked=true;h.ids['briefing-all-months'].dispatch('change');h.release();await settle(()=>h.ids['briefing-list'].children[0]!==h.ssrRow);assert.equal(input.value,'한글 1');assert.equal(input.selectionStart,3);assert.equal(h.ids['briefing-all-months'].checked,true);assert.equal(h.requests.length,1);
});
test('more on a deep default page preserves offset and expands after one load',async()=>{
  const h=harness({page:2,path:'/AI_Tech_Review/briefings/page/2/'});assert.equal(h.requests.length,0);h.ids['briefing-more'].focus();h.click('more');await settle(()=>h.ids['briefing-list'].children.length>1);assert.equal(h.requests.length,1);assert.equal(h.ids['briefing-list'].children.length,15);assert.equal(h.ids['briefing-more'].hidden,true);assert.equal(h.doc.activeElement,h.ids['briefing-list'].children[12].querySelector('a'));
});


test('pending old-calendar day click uses that day month, and focus movement never fetches',async()=>{
  const h=harness({hold:true});h.click('prev');h.ids['briefing-calendar'].dispatch('click',{target:h.day});
  assert.equal(h.ids['briefing-month'].value,'2024-03');assert.equal(h.day.attrs['aria-pressed'],'true');assert.equal(h.ids['briefing-clear-day'].hidden,false);assert.equal(h.ids['briefing-list'].children[0],h.ssrRow);assert.equal(h.ssrRow.querySelectorAll('a').length,1);h.release();await settle(()=>h.ids['briefing-day-panel'].dataset.selected==='true');
  assert.equal(h.ids['briefing-list'].children.length,1);assert.match(h.location.search,/date=2024-03-02/);
});
test('response during IME retains uncommitted text until composition end',async()=>{
  const h=harness({hold:true,shared:false}), input=h.ids['briefing-search'];h.click('prev');input.dispatch('compositionstart');input.value='조합중';h.release();await settle(()=>h.ids['briefing-count'].textContent!=='SSR count');assert.equal(input.value,'조합중');input.dispatch('compositionend');assert.equal(input.value,'조합중');assert.equal(h.requests.length,1);
});
test('pending popstate does not rewrite a user history URL after delayed response',async()=>{
  const h=harness({hold:true});h.click('prev');h.location.search='?month=2024-02&date=2024-02-29&keep=1';const wanted=h.location.href;h.events.popstate();h.release();await settle(()=>h.ids['briefing-day-panel'].dataset.selected==='true');assert.equal(h.location.href,wanted);
});


test('keyboard focus before activation uses SSR buttons without network',()=>{
  const h=harness(), next=h.doc.createElement('button');next.className='day-select';next.dataset.date='2024-03-03';h.ids['briefing-calendar'].append(next);
  h.ids['briefing-calendar'].dispatch('keydown',{target:h.day,key:'ArrowRight'});assert.equal(h.doc.activeElement,next);assert.equal(next.tabIndex,0);assert.equal(h.day.tabIndex,-1);assert.equal(h.requests.length,0);
});
test('first mobile pointer selection replays scrolling after data is ready',async()=>{
  const h=harness({hold:true,mobile:true});h.day.focus();h.ids['briefing-calendar'].dispatch('click',{target:h.day,detail:1});assert.equal(h.ids['briefing-day-panel'].scrolled,undefined);h.release();await settle(()=>h.ids['briefing-day-panel'].scrolled===true);assert.equal(h.requests.length,1);
});
test('explicit retry can recover the same expected data and latest desired month',async()=>{
  const h=harness({response:(raw,attempt)=>new Response(raw,{status:attempt===1?503:200})});h.changeMonth('2024-02');await settle(()=>Boolean(h.status().querySelector('a')));h.status().children.find(x=>x.tagName==='button').dispatch('click');await settle(()=>h.ids['briefing-count'].textContent!=='SSR count');assert.equal(h.requests.length,2);assert.equal(h.ids['briefing-month'].value,'2024-02');assert.equal(h.requests[1].opts.cache,'reload');
});


test('invalid date restores explicit all-period semantics of synchronous inline data',async()=>{
  for(const shared of [true,false]) for(const deep of [false,true]) {
    const query='?month=2024-02&date=2024-02-01&'+(shared?'period':'scope')+'=all';
    const extra=deep?{path:'/AI_Tech_Review/briefings/page/2/',page:2}:{};
    const legacy=harness({inline:true,query,shared,...extra}), lazy=harness({query,shared,...extra});
    await settle(()=>lazy.ids['briefing-count'].textContent!=='SSR count');
    assert.equal(lazy.ids['briefing-all-months'].checked,legacy.ids['briefing-all-months'].checked);assert.equal(lazy.ids['briefing-all-months'].checked,true);
    assert.equal(lazy.ids['briefing-month'].value,legacy.ids['briefing-month'].value);assert.equal(lazy.ids['briefing-list'].children.length,legacy.ids['briefing-list'].children.length);
    assert.deepEqual(lazy.ids['briefing-list'].children.map(row=>row.dataset.id),legacy.ids['briefing-list'].children.map(row=>row.dataset.id));
  }
});
test('keyboard focus changed while data was pending survives the calendar replacement',async()=>{
  const h=harness({hold:true}), next=h.doc.createElement('button');next.className='day-select';next.dataset.date='2024-03-03';h.ids['briefing-calendar'].append(next);h.day.focus();
  h.ids['briefing-calendar'].dispatch('click',{target:h.day});h.ids['briefing-calendar'].dispatch('keydown',{target:h.day,key:'ArrowRight'});assert.equal(h.doc.activeElement,next);h.release();
  await settle(()=>h.ids['briefing-day-panel'].dataset.selected==='true');assert.equal(h.doc.activeElement.dataset.date,'2024-03-03');assert.equal(h.doc.activeElement.tabIndex,0);assert.equal(h.ids['briefing-calendar'].querySelector('button[data-date="2024-03-02"]').tabIndex,-1);assert.equal(h.ids['briefing-calendar'].querySelectorAll('.day-select').filter(button=>button.tabIndex===0).length,1);
});
test('first more expansion never steals focus moved to another control while pending',async()=>{
  const h=harness({hold:true});h.ids['briefing-more'].focus();h.click('more');h.ids['briefing-search'].focus();h.release();await settle(()=>h.ids['briefing-count'].textContent!=='SSR count');assert.equal(h.doc.activeElement,h.ids['briefing-search']);
});


test('completion observes native SHA resolution after more than the former 100-turn limit',async()=>{
  let releaseDigest;
  const digestGate=new Promise(resolve=>releaseDigest=resolve);
  const calls=[], h=harness({digestGate,onDigest:(algorithm,bytes)=>{calls.push({algorithm,bytes:Buffer.from(bytes)});changed();}});
  let completed=false;
  const completion=settle(()=>h.ids['briefing-count'].textContent!=='SSR count');
  // Observe rejection immediately while waiting for digest-start, then drain it
  // in finally as well. A broken loader must fail within the same bounded wait.
  const observed=completion.then(()=>{completed=true;},()=>{});
  try {
    h.changeMonth('2024-02');await settle(()=>calls.length===1);
    for(let turn=0;turn<101;turn++)await tick();
    assert.equal(completed,false);assert.equal(h.ids['briefing-list'].children[0],h.ssrRow);
    assert.equal(calls.length,1);assert.equal(calls[0].algorithm,'SHA-256');assert.deepEqual(calls[0].bytes,h.raw);
    releaseDigest();await completion;
    assert.equal(h.ids['briefing-month'].value,'2024-02');assert.equal(h.requests.length,1);
    assert.equal(crypto.createHash('sha256').update(calls[0].bytes).digest('hex'),h.descriptor.sha256);
  } finally { releaseDigest();await observed; }
});


function pairedFixture(native='ko') {
  const rows=records();
  for(const index of [1,22]) {
    const row=rows[index];
    Object.assign(row,{id:row.date+'-daily-research-brief-'+index,series:'daily-research',language:native,editorial_href:null,editorial_en_href:null});
    row.href=`archive/files/${row.id}.pdf`;
  }
  const data=payload(rows), other=native==='ko'?'en':'ko';
  data.pdf_pairs=[1,22].map(index=>({id:rows[index].id,[native]:rows[index].href,[other]:`archive/files/${rows[index].id}-${other}.pdf`}));
  return {rows,data};
}
test('v2 retains one issue with both native PDF actions in current-language order across calendar, detail, filter and More',async()=>{
  for(const en of [false,true]) for(const native of ['ko','en']) {
    const {rows,data}=pairedFixture(native), h=harness({rows,payload:data,v2:true,en,path:en?'/AI_Tech_Review/briefings/en/page/2/':'/AI_Tech_Review/briefings/',query:'?month=2024-02',shared:false});
    await settle(()=>h.ids['briefing-count'].textContent!=='SSR count');
    assert.equal(h.requests.length,1);assert.match(h.requests[0].url,/briefing-calendar-v2\.json\?sha=/);
    assert.equal(h.ids['briefing-list'].children.length,12);
    const pair=data.pdf_pairs[0], row=h.ids['briefing-list'].children.find(item=>item.dataset.id===pair.id), language=en?'en':'ko', other=en?'ko':'en';
    const actions=row.children[2].querySelectorAll('a');
    assert.equal(row.children[2].children[0].textContent,en?'English PDF · Korean PDF':'한국어 PDF · 영어 PDF');
    assert.deepEqual(actions.map(link=>link.href),[pair[language],pair[language],pair[other],pair[other]].map(href=>h.descriptor.prefix+href));
    assert.match(actions[0].textContent,en?/Read English PDF/:/한국어 PDF 읽기/);
    assert.equal(actions[0].target,'_blank');assert.equal(actions[0].rel,'noopener');assert.equal(actions[1].attrs.download,'');
    assert.equal(row.querySelector('a').href,h.descriptor.prefix+pair[language]);
    const topicLinks=h.ids['briefing-calendar'].querySelectorAll('a');assert(topicLinks.some(link=>link.href===h.descriptor.prefix+pair[language]));
    const detailLinks=h.ids['briefing-day-content'].querySelectorAll('a').filter(link=>link.parentNode.tagName!=='h4'&&(link.href===h.descriptor.prefix+pair.ko||link.href===h.descriptor.prefix+pair.en));
    assert.deepEqual(detailLinks.map(link=>link.href),[pair[language],pair[language],pair[other],pair[other]].map(href=>h.descriptor.prefix+href));
    h.click('more');
    assert.equal(h.ids['briefing-list'].children.length,24);
    const older=data.pdf_pairs[1], later=h.ids['briefing-list'].children.find(item=>item.dataset.id===older.id);
    assert(later);assert(later.querySelectorAll('a').some(link=>link.href===h.descriptor.prefix+older.en));
    assert.equal(later.children[2].children[0].textContent,en?'English PDF · Korean PDF':'한국어 PDF · 영어 PDF');
    const input=h.ids['briefing-search'];input.value='English 22';input.dispatch('input');
    // Search also matches the two original issues dated February 22. Those
    // separate issues remain visible alongside the single paired parent.
    const filtered=h.ids['briefing-list'].children;
    assert.deepEqual(filtered.map(item=>item.dataset.id),['brief-16','brief-15',older.id]);
    assert.equal(filtered.filter(item=>item.dataset.id===older.id).length,1);
    assert.equal(filtered.find(item=>item.dataset.id===older.id),later,'Filtering keeps both links on the cached parent row');
    assert.equal(h.requests.length,1);
    assert.equal(h.ids['briefing-list'].children.some(item=>item.dataset.id===older.id+'-'+other),false);
  }
});
test('v2 rejects invalid sparse pairs without replacing SSR, including v1 downgrade and format/path mismatch',async()=>{
  const {rows,data}=pairedFixture(), variants=[];
  const changed=mutate=>{const copy=structuredClone(data);mutate(copy);variants.push({rows,payload:copy,v2:true});};
  changed(p=>p.pdf_pairs=[]);
  changed(p=>p.pdf_pairs.push(p.pdf_pairs[0]));
  changed(p=>p.pdf_pairs[0].id='missing');
  changed(p=>p.pdf_pairs[0].extra='private');
  changed(p=>p.pdf_pairs[0].en=p.pdf_pairs[0].ko);
  changed(p=>p.pdf_pairs[0].en='archive/files/unregistered-en.pdf');
  changed(p=>p.pdf_pairs[0].en='archive/%2e%2e/private.pdf');
  changed(p=>p.document_columns.series[1]='daily-quantum-exercise');
  changed(p=>p.document_columns.href[1]='archive/files/another.pdf');
  changed(p=>p.document_columns.private=Array(rows.length).fill('private'));
  variants.push({rows,payload:data}, {rows,payload:data,v2:true,descriptor:{format:'briefing-calendar-v1'}}, {rows,payload:payload(rows),descriptor:{format:'briefing-calendar-v2'}});
  for(const options of variants) {
    const h=harness(options);h.changeMonth('2024-02');await settle(()=>Boolean(h.status().querySelector('a')));
    assert.equal(h.ids['briefing-list'].children[0],h.ssrRow);assert.equal(h.ids['briefing-day-content'].textContent,'SSR detail');
    assert.equal(h.requests.length,options.descriptor?0:1);
  }
});
test('English deferred singleton names the actual Korean PDF in list and detail',async()=>{
  const h=harness({en:true,query:'?month=2024-02&date=2024-02-29'});
  await settle(()=>h.ids['briefing-count'].textContent!=='SSR count');
  assert.equal(h.ids['briefing-list'].children[0].children[2].children[0].textContent,'Korean PDF');
  assert.match(h.ids['briefing-list'].textContent,/Read Korean PDF/);assert.match(h.ids['briefing-list'].textContent,/Download Korean PDF/);
  assert.match(h.ids['briefing-day-content'].textContent,/Read Korean PDF/);assert.match(h.ids['briefing-day-content'].textContent,/Download Korean PDF/);
  assert.doesNotMatch(h.ids['briefing-day-content'].textContent,/Read English PDF/);
});

function dqbFixture(native='ko') {
  const rows=records(), other=native==='ko'?'en':'ko';
  for(const index of [1,22]) {
    const row=rows[index];
    Object.assign(row,{id:row.date+'-daily-quantum-brief-'+index,series:'daily-quantum',language:native,
      editorial_href:index===1?`briefings/${row.date}/index.html`:null,
      editorial_en_href:index===1?`briefings/${row.date}/en/index.html`:null});
    row.href=`archive/files/${row.id}.pdf`;
  }
  const data=payload(rows);
  data.pdf_pairs=[1,22].map(index=>({id:rows[index].id,[native]:rows[index].href,[other]:`archive/files/${rows[index].id}-${other}.pdf`}));
  return {rows,data};
}
function mixedBriefingFixture() {
  const {rows,data:research}=pairedFixture(), quantum=rows[2];
  Object.assign(quantum,{id:quantum.date+'-daily-quantum-brief',series:'daily-quantum',language:'en',
    editorial_href:`briefings/${quantum.date}/index.html`,editorial_en_href:`briefings/${quantum.date}/en/index.html`});
  quantum.href=`archive/files/${quantum.id}.pdf`;
  rows[3].date=quantum.date;
  const data=payload(rows);
  data.pdf_pairs=[...research.pdf_pairs,{id:quantum.id,en:quantum.href,ko:`archive/files/${quantum.id}-ko.pdf`}];
  return {rows,data,researchId:rows[1].id,quantumId:quantum.id,singletonId:rows[3].id};
}
test('DQB v2 preserves native KO or EN PDFs, original editorials and same-date issues across More and back',async()=>{
  for(const en of [false,true]) for(const native of ['ko','en']) {
    const {rows,data}=dqbFixture(native), language=en?'en':'ko', other=en?'ko':'en';
    const h=harness({rows,payload:data,v2:true,en,path:en?'/AI_Tech_Review/briefings/en/':'/AI_Tech_Review/briefings/',query:'?month=2024-02'});
    await settle(()=>h.ids['briefing-count'].textContent!=='SSR count');
    assert.equal(h.requests.length,1);assert.equal(h.ids['briefing-list'].children.length,12);
    const pair=data.pdf_pairs[0], row=h.ids['briefing-list'].children.find(item=>item.dataset.id===pair.id);
    assert(row);assert(h.ids['briefing-list'].children.some(item=>item.dataset.id==='brief-2'),'Same-date original issue stays separate');
    const links=row.children[2].querySelectorAll('a').filter(link=>/\.pdf$/.test(link.href));
    assert.deepEqual(links.map(link=>link.href),[pair[language],pair[language],pair[other],pair[other]].map(href=>h.descriptor.prefix+href));
    assert.match(links[0].textContent,en?/Read English PDF/:/한국어 PDF 읽기/);
    assert.equal(links[1].attrs.download,'');assert.equal(links[0].target,'_blank');
    assert.equal(row.querySelector('a').href,h.descriptor.prefix+rows[1][en?'editorial_en_href':'editorial_href'],'Paired PDFs do not replace the original editorial route');
    h.click('more');
    assert.equal(h.ids['briefing-list'].children.length,24);
    const older=data.pdf_pairs[1], olderRow=h.ids['briefing-list'].children.find(item=>item.dataset.id===older.id);
    assert(olderRow);assert.equal(olderRow.querySelector('a').href,h.descriptor.prefix+older[language],'PDF-only older issue opens the available current-language PDF');
    h.location.search='?month=2024-02&date=2024-02-29';h.events.popstate();
    assert.deepEqual(new Set(h.ids['briefing-list'].children.map(item=>item.dataset.id)),new Set([pair.id,'brief-2']));
    assert.equal(h.ids['briefing-list'].children.find(item=>item.dataset.id===pair.id),row);
    h.location.search='?month=2024-02';h.events.popstate();
    assert.equal(h.ids['briefing-list'].children.filter(item=>item.dataset.id===pair.id).length,1);
    assert.equal(h.requests.length,1);
  }
});
test('mixed DRB and English-native DQB PDF pairs remain two issues beside an independent same-date singleton',async()=>{
  for(const en of [false,true]) {
    const {rows,data,researchId,quantumId,singletonId}=mixedBriefingFixture();
    const h=harness({rows,payload:data,v2:true,en,query:'?month=2024-02&date=2024-02-29'});
    await settle(()=>h.ids['briefing-count'].textContent!=='SSR count');
    const visible=h.ids['briefing-list'].children;
    assert.equal(visible.length,3);
    assert.deepEqual(new Set(visible.map(item=>item.dataset.id)),new Set([researchId,quantumId,singletonId]));
    const language=en?'en':'ko', other=en?'ko':'en';
    for(const id of [researchId,quantumId]) {
      const pair=data.pdf_pairs.find(item=>item.id===id), row=visible.find(item=>item.dataset.id===id);
      const links=row.children[2].querySelectorAll('a').filter(link=>/\.pdf$/.test(link.href));
      assert.deepEqual(links.map(link=>link.href),[pair[language],pair[language],pair[other],pair[other]].map(href=>h.descriptor.prefix+href));
      const details=h.ids['briefing-day-content'].querySelectorAll('a').filter(link=>link.parentNode.tagName!=='h4'&&(link.href===h.descriptor.prefix+pair.ko||link.href===h.descriptor.prefix+pair.en));
      assert.deepEqual(details.map(link=>link.href),links.map(link=>link.href));
      assert.equal(visible.filter(item=>item.dataset.id===id).length,1);
      assert.equal(visible.some(item=>item.dataset.id===id+'-'+other),false);
    }
    const day=h.ids['briefing-calendar'].querySelector('button[data-date="2024-02-29"]');
    assert.equal(day.children.find(node=>node.className==='day-count').textContent,'3');
    assert.equal(h.requests.length,1);
  }
});
test('DQB sparse validation rejects DQE or weekly pairs, date changes and PDF links bound to the other same-date series',async()=>{
  const {rows,data,quantumId,researchId}=mixedBriefingFixture(), variants=[];
  const index=rows.findIndex(row=>row.id===quantumId), pairIndex=data.pdf_pairs.findIndex(pair=>pair.id===quantumId), research=data.pdf_pairs.find(pair=>pair.id===researchId);
  const changed=mutate=>{const copy=structuredClone(data);mutate(copy);variants.push(copy);};
  changed(p=>p.document_columns.series[index]='daily-quantum-exercise');
  changed(p=>p.document_columns.series[index]='weekly-review');
  changed(p=>p.document_columns.date[index]='2024-03-01');
  changed(p=>p.pdf_pairs[pairIndex].en=research.en);
  changed(p=>p.pdf_pairs[pairIndex].ko=research.ko);
  changed(p=>p.pdf_pairs[pairIndex].sha256='a'.repeat(64));
  for(const candidate of variants) {
    const h=harness({rows,payload:candidate,v2:true});h.changeMonth('2024-02');
    await settle(()=>Boolean(h.status().querySelector('a')));
    assert.equal(h.ids['briefing-list'].children[0],h.ssrRow);
    assert.equal(h.ids['briefing-day-content'].textContent,'SSR detail');
    assert.equal(h.requests.length,1);
  }
});
