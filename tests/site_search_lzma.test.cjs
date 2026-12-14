const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto');
const {Worker:NodeWorker}=require('node:worker_threads');
const generated=require('./helpers/lzma_v5_fixtures.cjs');
const assets=path.resolve(__dirname,'../scripts/public_assets');
const code=()=>fs.readFileSync(path.join(assets,'site-search-lzma-v5.js'),'utf8');
const fixture=()=>generated.fixtures.find(x=>x.name==='current-v3');
const codec=require('../scripts/public_assets/site-search-wire-v3.js');
const digest=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const envelope=(name='current-v3')=>({...generated.fixtures.find(x=>x.name===name).envelope});
function mounted(options={}){
  const timers=new Set(),delays=[],instances=[];
  const decoderVersion=digest(fs.readFileSync(path.join(assets,'site-search-lzma-byte-v5.js'))).slice(0,12);
  const workerVersion=digest(fs.readFileSync(path.join(assets,'site-search-lzma-worker-v5.js'))).slice(0,12);
  class ActualWorker {
    constructor(url){this.url=url;this.terminated=0;instances.push(this);this.child=new NodeWorker(path.join(__dirname,'helpers/lzma_v5_worker.cjs'),{workerData:{url,decoderVersion},resourceLimits:{maxOldGenerationSizeMb:32,maxYoungGenerationSizeMb:16,stackSizeMb:2}});this.child.on('message',data=>this.onmessage?.({data}));this.child.on('error',error=>this.onerror?.(error));}
    postMessage(data,transfer){this.child.postMessage(data,transfer);}
    terminate(){this.terminated++;this.exited=this.child.terminate();}
  }
  class FakeWorker {
    constructor(url){this.url=url;this.terminated=0;instances.push(this);if(options.construct)options.construct(this);}
    postMessage(data){options.post?.(this,data);}
    terminate(){this.terminated++;}
  }
  const sandbox={module:{exports:{}},Uint8Array,ArrayBuffer,TextDecoder,URL,location:new URL('https://example.test/AI_Tech_Review/'),atob:globalThis.atob,btoa:globalThis.btoa,crypto:options.crypto||crypto.webcrypto,
    setTimeout:(callback,delay)=>{delays.push(delay);const id=setTimeout(()=>{timers.delete(id);callback();},delay);timers.add(id);return id;},clearTimeout:id=>{timers.delete(id);clearTimeout(id);}};
  vm.runInNewContext(code(),sandbox);
  const workerType=options.actual?ActualWorker:FakeWorker;
  return {decode:(wire,extra={})=>sandbox.module.exports.decodeAsync(wire,{Worker:workerType,root:'https://example.test/AI_Tech_Review/',decoderVersion,workerVersion,codec,yieldTask:async()=>{},...extra}),timers,delays,instances};
}
function latch(){
  let resolve;
  const promise=new Promise((done,reject)=>{const timer=setTimeout(()=>reject(Error('Bounded fixture signal did not arrive')),20000);resolve=value=>{clearTimeout(timer);done(value);};});
  promise.catch(()=>{});return{promise,resolve};
}
function expectedRejection(operation){const result=assert.rejects(operation);result.catch(()=>{});return result;}
test('actual isolated Worker preserves exact current v3 records, fields and order',async()=>{
  const h=mounted({actual:true}), wire=envelope();
  const restored=await h.decode(wire);
  const expected=generated.canonical;
  assert.deepEqual(restored,expected);assert.equal(restored.records.length,229);
  for(const record of restored.records)assert.deepEqual(Object.keys(record),['id','scope','title','title_en','url','url_en','date','titles','topics','summary','summary_en','text','headings']);
  assert.equal(h.instances.length,1);assert.equal(h.instances[0].terminated,1);assert.equal(h.timers.size,0);assert.deepEqual(h.delays,[15000]);
  await h.instances[0].exited;
});
test('same-size payload corruption with rebound compressed SHA still fails raw verification',async()=>{
  const h=mounted({actual:true}),wire=envelope(), packed=Buffer.from(wire.data,'base64');packed[Math.floor(packed.length/2)]^=1;wire.data=packed.toString('base64');wire.compressedSha256=digest(packed);
  await assert.rejects(h.decode(wire));assert.equal(h.instances[0].terminated,1);assert.equal(h.timers.size,0);await h.instances[0].exited;
});
test('invalid UTF8 bytes are decoded losslessly by Worker then rejected by fatal text transport',async()=>{
  const h=mounted({actual:true});await assert.rejects(h.decode(envelope('invalid-overlong-utf8')));assert.equal(h.instances[0].terminated,1);assert.equal(h.timers.size,0);await h.instances[0].exited;
});
test('malformed header/envelope/base64 rejects before Worker allocation',async()=>{
  const cases=[wire=>{wire.version=4;},wire=>{wire.extra='no';},wire=>{wire.bytes=2097153;},wire=>{wire.data+='=';},wire=>{wire.compressedSha256='f'.repeat(64);},wire=>{const b=Buffer.from(wire.data,'base64');b.fill(255,5,13);wire.data=b.toString('base64');wire.compressedSha256=digest(b);}];
  for(const change of cases){const h=mounted(),wire=envelope();change(wire);await assert.rejects(h.decode(wire));assert.equal(h.instances.length,0);assert.equal(h.timers.size,0);}
});
test('forged Worker messages, runtime errors and message errors terminate and clear timers',async()=>{
  const variants=[w=>w.onmessage({data:{ok:false}}),w=>w.onmessage({data:{ok:true,bytes:new ArrayBuffer(1)}}),w=>w.onmessage({data:{ok:true,bytes:new ArrayBuffer(fixture().raw.length),extra:true}}),w=>w.onerror(Error('worker')),w=>w.onmessageerror(Error('clone'))];
  for(const deliver of variants){const h=mounted({post:worker=>queueMicrotask(()=>deliver(worker))});await assert.rejects(h.decode(envelope()));assert.equal(h.instances[0].terminated,1);assert.equal(h.timers.size,0);assert.equal(h.instances[0].onmessage,null);}
});
test('correct-size forged raw bytes cannot bypass main-thread raw SHA',async()=>{
  const h=mounted({post:(w,data)=>queueMicrotask(()=>w.onmessage({data:{ok:true,bytes:new ArrayBuffer(data.expectedBytes)}}))});await assert.rejects(h.decode(envelope()));assert.equal(h.instances[0].terminated,1);assert.equal(h.timers.size,0);
});
test('timeout, cancel and post failure terminate exactly once, with no fallback',async()=>{
  const timeout=mounted();await assert.rejects(timeout.decode(envelope(),{timeoutMs:5}));assert.equal(timeout.instances[0].terminated,1);assert.equal(timeout.timers.size,0);
  const controller=new AbortController(),cancel=mounted({post:()=>controller.abort()});await assert.rejects(cancel.decode(envelope(),{signal:controller.signal}));assert.equal(cancel.instances[0].terminated,1);assert.equal(cancel.timers.size,0);
  const bad=mounted({post:()=>{throw Error('post');}});await assert.rejects(bad.decode(envelope()));assert.equal(bad.instances[0].terminated,1);assert.equal(bad.timers.size,0);
});
test('cancellation while compressed SHA is pending creates no Worker',async()=>{
  const gate=latch(),started=latch(),controller=new AbortController();
  const h=mounted({crypto:{subtle:{async digest(algorithm,bytes){started.resolve();await gate.promise;return crypto.webcrypto.subtle.digest(algorithm,bytes);}}}});
  const operation=h.decode(envelope(),{signal:controller.signal});const rejected=expectedRejection(operation);try{await started.promise;controller.abort();gate.resolve();await rejected;assert.equal(h.instances.length,0);assert.equal(h.timers.size,0);}finally{gate.resolve();started.resolve();await rejected;}
});
test('cancellation after Worker result but during raw SHA or v3 validation rejects stale result',async()=>{
  const raw=fixture().raw,wire=envelope();
  for(const phase of ['hash','codec']){
    const gate=latch(),started=latch(),controller=new AbortController();let hashes=0;
    const h=mounted({post:w=>queueMicrotask(()=>w.onmessage({data:{ok:true,bytes:Uint8Array.from(raw).buffer}})),crypto:{subtle:{async digest(algorithm,bytes){if(++hashes===2&&phase==='hash'){started.resolve();await gate.promise;}return crypto.webcrypto.subtle.digest(algorithm,bytes);}}}});
    const slowCodec={version:3,async decodeAsync(value){if(phase==='codec'){started.resolve();await gate.promise;}return codec.decodeAsync(value,{yieldTask:async()=>{}});}};
    const operation=h.decode(wire,{signal:controller.signal,codec:slowCodec}), rejected=expectedRejection(operation);try{await started.promise;controller.abort();gate.resolve();await rejected;assert.equal(h.instances[0].terminated,1);assert.equal(h.timers.size,0);}finally{gate.resolve();started.resolve();await rejected;}
  }
});


test('byte decoder preserves arbitrary binary, dictionary wrap and exact 2MiB cap',()=>{
  const decoder=require('../scripts/public_assets/site-search-lzma-byte-v5.js');
  for(const item of generated.fixtures){
    const result=decoder.decodeBytes(item.compressed,item.raw.length),stats=result.statistics;
    assert.equal(Buffer.compare(Buffer.from(result.bytes),item.raw),0,item.name);
    assert.equal(stats.producedBytes,item.raw.length);assert.equal(stats.outputBytes,item.raw.length);assert.equal(stats.windowBytes,1048576);assert.equal(stats.consumedBytes,item.compressed.length);assert.equal(stats.rangeCode,0);assert(stats.operations>0&&stats.operations<=134217728);
  }
});
test('fixed header, hard EOF, size caps and strict UInt32 EOS reject malformed streams',()=>{
  const decoder=require('../scripts/public_assets/site-search-lzma-byte-v5.js'),item=fixture(),tiny=generated.fixtures.find(x=>x.name==='tiny-ascii');
  for(let i=0;i<14;i++){const input=new Uint8Array(tiny.compressed);input[i]^=1;assert.throws(()=>decoder.preflight(input,tiny.raw.length));}
  const unknown=new Uint8Array(tiny.compressed);unknown.fill(255,5,13);assert.throws(()=>decoder.preflight(unknown,tiny.raw.length));
  for(let keep=0;keep<=20;keep++)assert.throws(()=>decoder.decodeBytes(item.compressed.slice(0,keep),item.raw.length));
  for(let missing=1;missing<=64;missing++)assert.throws(()=>decoder.decodeBytes(item.compressed.slice(0,-missing),item.raw.length));
  for(const suffix of [Uint8Array.of(0),Uint8Array.of(1),tiny.compressed]){const input=new Uint8Array(item.compressed.length+suffix.length);input.set(item.compressed);input.set(suffix,item.compressed.length);assert.throws(()=>decoder.decodeBytes(input,item.raw.length));}
  // Native known-size mode accepts this literal NUL+range flush without EOS.
  // Our byte path must continue to the explicit marker and throw at hard EOF.
  const markerless=new Uint8Array(Buffer.from('5d000010000100000000000000000000000000','hex'));
  assert.throws(()=>decoder.decodeBytes(markerless,1),/truncated input/);
  for(const name of ['tiny-ascii','all-bytes-nul-astral']){
    const sample=generated.fixtures.find(x=>x.name===name),stats=decoder.decodeBytes(sample.compressed,sample.raw.length).statistics;assert.equal(stats.rawRangeCode,-4294967296);assert.equal(stats.rangeCode,0);
    const bad=new Uint8Array(sample.compressed);bad[bad.length-1]^=1;assert.throws(()=>decoder.decodeBytes(bad,sample.raw.length),/end-mark/);
  }
});
test('literal and copy writes are bounded before mutation; work and input caps stay finite',()=>{
  const decoder=require('../scripts/public_assets/site-search-lzma-byte-v5.js');
  for(const name of ['tiny-ascii','dictionary-rollover']){
    const item=generated.fixtures.find(x=>x.name===name),smaller=new Uint8Array(item.compressed);new DataView(smaller.buffer).setBigUint64(5,BigInt(item.raw.length-1),true);assert.throws(()=>decoder.decodeBytes(smaller,item.raw.length-1),/output-limit/);
  }
  const item=fixture();assert.throws(()=>decoder.decodeBytes(item.compressed,item.raw.length,{maxOperations:1}),/work-limit/);
  for(const limit of [0,-1,0.5,Infinity,134217729])assert.throws(()=>decoder.decodeBytes(item.compressed,item.raw.length,{maxOperations:limit}));
  for(const size of [0,-1,0.5,2097153,Number.MAX_SAFE_INTEGER])assert.throws(()=>decoder.preflight(item.compressed,size));
  let seed=0x41a7c0de;const random=()=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return seed>>>0;};const tiny=generated.fixtures.find(x=>x.name==='tiny-ascii');
  for(let i=0;i<96;i++){const changed=new Uint8Array(tiny.compressed);changed[14+random()%(changed.length-14)]^=1<<(random()%8);try{const result=decoder.decodeBytes(changed,tiny.raw.length,{maxOperations:65536});assert(result.statistics.operations<=65536);assert.equal(result.bytes.length,tiny.raw.length);assert.equal(result.statistics.consumedBytes,changed.length);assert.equal(result.statistics.rangeCode,0);}catch(error){if(error.code==='ERR_ASSERTION')throw error;}}
});
test('raw UTF16 values and unchanged ranked results match the old exact corpus',async()=>{
  const h=mounted({actual:true}),actual=await h.decode(envelope()),expected=generated.canonical;
  const core=require('../scripts/public_assets/site-search-core.js'),MiniSearch=require('../scripts/public_assets/minisearch.js');
  const direct=core.create(MiniSearch,expected.records),restored=await core.createAsync(MiniSearch,actual.records);
  for(const query of ['', 'QML','OLED','한글','quantum','2026-12','English','?!','unknown'])for(const scope of ['all','reviews','lectures','briefings','books'])assert.deepEqual(restored.search(query,scope),direct.search(query,scope));
  for(let i=0;i<actual.records.length;i++)for(const key of generated.fields)assert.equal(actual.records[i][key],expected.records[i][key]);await h.instances[0].exited;
});


test('format5 loader accepts newer compatible data behind a cache hint and retries only format5',async()=>{
  const source=fs.readFileSync(path.join(assets,'site-search-v5.js'),'utf8');
  async function mount({malformed=false,oversized=false,format='5',newer=false,query='QML'}={}){
    const original=envelope(),oldBody=new TextEncoder().encode(JSON.stringify(original)+'\n');
    const actual=envelope(newer?'newer-v3':'current-v3'),body=new TextEncoder().encode(JSON.stringify(actual)+'\n');
    const stamp=digest(oldBody),urls=[],received=[],handlers={},inputHandlers={};let cancel=0,release=0,notify;
    const completion=()=>new Promise((resolve,reject)=>{const timer=setTimeout(()=>reject(Error('Bounded loader status did not arrive')),5000);notify=value=>{clearTimeout(timer);resolve(value);};});
    let completed=query===null?null:completion();
    const node=()=>({addEventListener(){}}),input={...node(),value:'',focus(){},addEventListener:(event,fn)=>{inputHandlers[event]=fn;}},scope={...node(),value:'all',options:[{value:'all'}]};
    const status={set textContent(value){if(/^(No results|Search could not load)/.test(value))notify?.(value);}},list={replaceChildren(){}},button=node();
    const panel={querySelector:selector=>selector==='[data-search-status]'?status:selector==='[data-search-list]'?list:button};
    const form={dataset:{root:'/',defaultScope:'all',searchFormat:format,searchWireVersion:stamp.slice(0,12),searchWireSha256:stamp,searchCodecVersion:'a'.repeat(12),searchV3CodecVersion:'b'.repeat(12),searchWorkerVersion:'c'.repeat(12),searchByteDecoderVersion:'d'.repeat(12)},querySelector:selector=>selector.startsWith('input')?input:scope,addEventListener:(name,fn)=>{handlers[name]=fn;}};
    const location={href:'http://localhost/'+(query===null?'':'?q='+query)};
    const helper={version:5,async decodeAsync(value,options){assert.equal(options.decoderVersion,'d'.repeat(12));const h=mounted({actual:true});return h.decode(value);}};
    const window={MiniSearch:{},SiteSearchWireV3:codec,SiteSearchLzmaV5:helper,SiteSearchCore:{createAsync:async(_mini,rows)=>{received.push(rows);return {search:()=>[]};}},addEventListener(){}};
    const document={documentElement:{lang:'en'},body:{classList:{toggle(){}}},querySelector:selector=>selector==='[data-site-search]'?form:selector==='[data-search-results]'||selector==='[data-site-search-results]'?panel:null,querySelectorAll:()=>[]};
    vm.runInNewContext(source,{document,window,location,URL,TextDecoder,Uint8Array,crypto:crypto.webcrypto,history:{replaceState:(_a,_b,url)=>{location.href=new URL(url,location.href).href;}},setTimeout:()=>0,clearTimeout(){},fetch:async(url,options)=>{
      urls.push(String(url));assert.equal(options.credentials,'omit');let done=false;
      return {ok:true,body:{getReader:()=>({async read(){if(done)return{done:true};done=true;return{done:false,value:oversized?{byteLength:8*1024*1024+1}:malformed?new TextEncoder().encode('{}'):body};},async cancel(){cancel++;},releaseLock(){release++;}})}};
    }});
    const first=completed?await completed:null;
    return {first,urls,received,stamp,actualSha:digest(body),counts:()=>({cancel,release}),async retry(){malformed=false;oversized=false;completed=completion();handlers.submit({preventDefault(){}});return completed;}};
  }
  const idle=await mount({query:null});assert.equal(idle.urls.length,0);assert.equal(idle.received.length,0);
  const normal=await mount();assert.match(normal.first,/^No results/);assert.equal(normal.received[0].length,229);
  const fresh=await mount({newer:true});assert.match(fresh.first,/^No results/);assert.notEqual(fresh.actualSha,fresh.stamp);assert.equal(fresh.received[0].length,230);assert.equal(fresh.received[0].at(-1).id,'new-publication');assert(fresh.urls[0].endsWith('?v='+fresh.stamp.slice(0,12)));
  for(const mode of [{malformed:true},{oversized:true}]){const h=await mount(mode);assert.match(h.first,/^Search could not load/);assert.equal(h.received.length,0);if(mode.oversized)assert.deepEqual(h.counts(),{cancel:1,release:1});assert.match(await h.retry(),/^No results/);assert.equal(h.urls.length,2);assert(h.urls.every(url=>url.includes('search-records-v5.json')));}
  const unknown=await mount({format:'4'});assert.match(unknown.first,/^Search could not load/);assert.equal(unknown.urls.length,0);
});
