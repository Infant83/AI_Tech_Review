const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const zlib=require('node:zlib'),crypto=require('node:crypto');
const codec=require('../scripts/public_assets/site-search-wire-v3.js');
const transport=require('../scripts/public_assets/site-search-gzip-v4.js');
const core=require('../scripts/public_assets/site-search-core.js'),MiniSearch=require('../scripts/public_assets/minisearch.js');
const workerSource=fs.readFileSync(require.resolve('../scripts/public_assets/site-search-gzip-worker-v4.js'),'utf8');
const fields=['id','scope','title','title_en','url','url_en','date','titles','topics','summary','summary_en','text','headings'];
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const fixture=()=>({version:3,coverage:'public only',fields,columns:[
 ['note','other'],['reviews','lectures'],['한글 🧪','QML'],['Ａ English','Other'],['reviews/note/','lectures/other/'],
 ['reviews/note/en/',''],['2026-12-07','2026-12-06'],[[2,' · ',3],[2]],['QML','OLED'],
 ['공백  두 개\n','다른 내용'],['Mixed CASE','More'],[[9,' ',10],[9]],['e\u0301\ud800','🧪']
]});
function envelope(wire=fixture()){
 const raw=Buffer.from(JSON.stringify(wire)+'\n'),compressed=zlib.gzipSync(raw,{level:9,mtime:0});
 return {version:4,encoding:'gzip-base64',bytes:raw.length,sha256:sha(raw),compressedBytes:compressed.length,compressedSha256:sha(compressed),data:compressed.toString('base64')};
}
const asArray=b=>Uint8Array.from(b).buffer;
function workerMessage(data,{missingNative=false}={}){
 return new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>reject(Error('Worker fixture did not settle')),1000);
  const self={postMessage(message){clearTimeout(timer);resolve(message);},close(){}};
  const context={self,ArrayBuffer,Uint8Array,crypto:crypto.webcrypto,DecompressionStream:missingNative?undefined:DecompressionStream};
  vm.runInNewContext(workerSource,context);self.onmessage({data});
 });
}
class VMWorker{
 static instances=[];
 constructor(url){this.url=url;this.terminated=0;VMWorker.instances.push(this);}
 postMessage(data){workerMessage(data).then(message=>{if(!this.terminated)this.onmessage?.({data:message});});}
 terminate(){this.terminated++;}
}
const options=extra=>({root:'http://localhost/AI_Tech_Review/',workerVersion:'a'.repeat(12),Worker:VMWorker,codec,yieldTask:async()=>{},...extra});
globalThis.location={href:'http://localhost/AI_Tech_Review/',origin:'http://localhost'};

test('printed gzip Worker/helper restore exact Unicode fields, order and unchanged ranked results',async()=>{
 const wire=fixture(),before=JSON.stringify(wire),packed=envelope(wire);
 const expected=await codec.decodeAsync(wire),actual=await transport.decodeAsync(packed,options());
 assert.deepEqual(actual,expected);assert.equal(JSON.stringify(wire),before);
 assert.equal(actual.records[0].headings,'e\u0301\ud800');
 const direct=core.create(MiniSearch,expected.records),restored=await core.createAsync(MiniSearch,actual.records);
 for(const query of ['', 'QML','OLED','한글','English','mixed','?!','unknown'])for(const scope of ['all','reviews','lectures','briefings','books'])assert.deepEqual(restored.search(query,scope),direct.search(query,scope));
 const instance=VMWorker.instances.at(-1);assert.equal(instance.terminated,1);assert.equal(instance.url,'http://localhost/AI_Tech_Review/assets/site-search-gzip-worker-v4.js?v='+'a'.repeat(12));
});

test('wrapper rejects shape/base64/size/hash errors before constructing Worker',async()=>{
 let workers=0;class Forbidden{constructor(){workers++;throw Error('should not start');}}
 const mutations=[w=>w.version=3,w=>w.extra=true,w=>w.encoding='br',w=>w.bytes=true,w=>w.bytes=8*1024*1024+1,w=>w.compressedBytes=1.5,w=>w.compressedBytes=8*1024*1024+1,w=>w.data=' '+w.data.slice(1),w=>w.data=w.data.slice(0,-4),w=>w.compressedSha256='0'.repeat(64),w=>w.sha256='invalid'];
 for(const mutate of mutations){const w=envelope();mutate(w);await assert.rejects(transport.decodeAsync(w,options({Worker:Forbidden})),/Invalid search transport/);}
 assert.equal(workers,0);
});

test('native Worker rejects truncation, CRC, output overflow, wrong SHA and missing capability',async()=>{
 const w=envelope(),compressed=Buffer.from(w.data,'base64');
 const good={bytes:asArray(compressed),expectedBytes:w.bytes,expectedSha256:w.sha256};
 assert.equal((await workerMessage(good)).ok,true);
 for(const data of [
  {...good,bytes:asArray(compressed.subarray(0,-4))},
  {...good,bytes:asArray(Buffer.from(compressed).map((v,i)=>i===compressed.length-8?v^1:v))},
  {...good,expectedBytes:w.bytes-1}, {...good,expectedBytes:w.bytes+1},
  {...good,expectedSha256:'0'.repeat(64)}, {...good,expectedBytes:8*1024*1024+1}
 ])assert.equal((await workerMessage(data)).ok,false);
 assert.equal((await workerMessage(good,{missingNative:true})).ok,false);
});

test('Worker timeout/error/wrong result always terminates and later explicit retry remains independent',async()=>{
 for(const behavior of ['timeout','error','messageerror','false','short','forged']){
  let terminated=0;
  class Broken{
   postMessage(){if(behavior==='timeout')return;queueMicrotask(()=>{
    if(behavior==='error')return this.onerror();if(behavior==='messageerror')return this.onmessageerror();
    this.onmessage({data:{ok:behavior!=='false',bytes:new ArrayBuffer(behavior==='short'?1:envelope().bytes)}});
   });}
   terminate(){terminated++;}
  }
  await assert.rejects(transport.decodeAsync(envelope(),options({Worker:Broken,timeoutMs:5})),/Invalid search transport/);assert.equal(terminated,1);
 }
 assert.equal((await transport.decodeAsync(envelope(),options())).records.length,2);
});

test('existing decoded JSON and UTF16 expansion limits remain in force after gzip',async()=>{
 const wire=fixture();wire.columns[0][0]='a'.repeat(2*1024*1024);
 await assert.rejects(transport.decodeAsync(envelope(wire),options()),/Invalid search wire/);
 const expansion=fixture();expansion.columns[0][0]='a'.repeat(100000);expansion.columns[1][0]=Array(25).fill(0);
 await assert.rejects(transport.decodeAsync(envelope(expansion),options()),/Invalid search wire/);
});

test('format4 loader accepts newer compatible data behind an old cache hint and retries only v4',async()=>{
 const source=fs.readFileSync(require.resolve('../scripts/public_assets/site-search-v4.js'),'utf8');
 async function mounted({malformed=false,oversized=false,format='4',newer=false}={}){
  const original=envelope(),oldBody=new TextEncoder().encode(JSON.stringify(original)+'\n'),wire=fixture();
  if(newer)wire.columns.forEach((column,index)=>column.push(index===0?'new-publication':typeof column[1]==='string'?column[1]:[...column[1]]));
  const packed=envelope(wire),body=new TextEncoder().encode(JSON.stringify(packed)+'\n'),digest=sha(oldBody),urls=[],received=[],handlers={};let cancel=0,release=0,resolve;
  let completed=new Promise(done=>{resolve=done;});
  const node=()=>({addEventListener(){}}),input={...node(),value:'',focus(){}},scope={...node(),value:'all',options:[{value:'all'}]};
  const status={set textContent(v){if(/^(No results|Search could not load)/.test(v))resolve(v);}},list={replaceChildren(){}},button=node();
  const panel={querySelector:s=>s==='[data-search-status]'?status:s==='[data-search-list]'?list:button};
  const form={dataset:{root:'/',defaultScope:'all',searchFormat:format,searchWireVersion:digest.slice(0,12),searchWireSha256:digest,searchCodecVersion:'a'.repeat(12),searchV3CodecVersion:'b'.repeat(12),searchWorkerVersion:'c'.repeat(12)},querySelector:s=>s.startsWith('input')?input:scope,addEventListener:(n,f)=>{handlers[n]=f;}};
  globalThis.SiteSearchWireV3=codec;globalThis.Worker=VMWorker;
  const location={href:'http://localhost/?q=QML'},window={MiniSearch:{},SiteSearchWireV3:codec,SiteSearchGzipV4:transport,SiteSearchCore:{createAsync:async(_mini,rows)=>{received.push(rows);return {search:()=>[]};}},addEventListener(){}};
  const document={documentElement:{lang:'en'},body:{classList:{toggle(){}}},querySelector:s=>s==='[data-site-search]'?form:s==='[data-site-search-results]'?panel:null,querySelectorAll:()=>[]};
  vm.runInNewContext(source,{document,window,location,URL,TextDecoder,Uint8Array,crypto:crypto.webcrypto,history:{replaceState:(_a,_b,target)=>{location.href=new URL(target,location.href).href;}},setTimeout:()=>0,clearTimeout(){},fetch:async(url,opts)=>{
   urls.push(String(url));assert.equal(opts.credentials,'omit');let done=false;
   return {ok:true,body:{getReader:()=>({async read(){if(done)return {done:true};done=true;return {done:false,value:oversized?{byteLength:8*1024*1024+1}:malformed?new TextEncoder().encode('{}'):body};},async cancel(){cancel++;},releaseLock(){release++;}})}};
  }});
  const first=await completed;
  return {first,urls,received,actualEnvelopeSha:sha(body),htmlStamp:digest,counts:()=>({cancel,release}),async retry(){malformed=false;oversized=false;completed=new Promise(done=>{resolve=done;});handlers.submit({preventDefault(){}});return completed;}};
 }
 const normal=await mounted();assert.match(normal.first,/^No results/);assert.equal(normal.received.length,1);
 const fresh=await mounted({newer:true});assert.match(fresh.first,/^No results/);assert.notEqual(fresh.actualEnvelopeSha,fresh.htmlStamp);assert.equal(fresh.received[0].length,3);assert.equal(fresh.received[0][2].id,'new-publication');assert.ok(fresh.urls[0].endsWith('?v='+fresh.htmlStamp.slice(0,12)));
 for(const mode of [{malformed:true},{oversized:true}]){const app=await mounted(mode);assert.match(app.first,/^Search could not load/);assert.equal(app.received.length,0);if(mode.oversized)assert.deepEqual(app.counts(),{cancel:1,release:1});assert.match(await app.retry(),/^No results/);assert.equal(app.urls.length,2);assert.ok(app.urls.every(u=>u.includes('search-records-v4.json')));}
 const unknown=await mounted({format:'3'});assert.match(unknown.first,/^Search could not load/);assert.equal(unknown.urls.length,0);
});
