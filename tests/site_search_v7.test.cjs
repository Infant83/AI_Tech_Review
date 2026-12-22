const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto');
const assets=path.resolve(__dirname,'../scripts/public_assets'),source=()=>fs.readFileSync(path.join(assets,'site-search-v7.js'),'utf8'),sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
async function mount({query='QML',format='7',stale7=false,newer=false,decodeError=false,oversized=false,bundleError=false,runtimeVersion='e'.repeat(12)}={}){
 const old=Uint8Array.from([65,84,82,76,55,10,0,0,0,0,1]),current=Uint8Array.from(old);if(newer)current[10]=2;const stamp=sha(old);
 const scripts=[],urls=[],received=[],handlers={};let staleCalls=0,old6Calls=0,cancel=0,release=0,notify;
 const completion=()=>new Promise((resolve,reject)=>{const deadline=setTimeout(()=>reject(Error('Bounded v7 loader completion missing')),5000);notify=value=>{clearTimeout(deadline);resolve(value);};});
 let completed=query===null?null:completion();const node=()=>({addEventListener(){}}),input={...node(),value:'',focus(){}},scope={...node(),value:'all',options:[{value:'all'}]};
 const status={set textContent(value){if(/^(No results|Search could not load)/.test(value))notify?.(value);}},list={replaceChildren(){}},button=node();
 const panel={querySelector:selector=>selector==='[data-search-status]'?status:selector==='[data-search-list]'?list:button};
 const form={dataset:{root:'/',defaultScope:'all',searchFormat:format,searchWireVersion:stamp.slice(0,12),searchWireSha256:stamp,searchCodecVersion:'a'.repeat(12),searchV3CodecVersion:'b'.repeat(12),searchWorkerVersion:'c'.repeat(12),searchByteDecoderVersion:'d'.repeat(12),searchRuntimeVersion:runtimeVersion},querySelector:selector=>selector.startsWith('input')?input:scope,addEventListener:(event,fn)=>handlers[event]=fn};
 const location={href:'https://example.test/'+(query===null?'':'?q='+query)};
 const window={MiniSearch:function(){},SiteSearchWireV3:{version:3},SiteSearchLzmaV6:{version:6,decodeAsync(){old6Calls++;throw Error('old6');}},SiteSearchCore:{createAsync:async()=>({search:()=>[]})},addEventListener(){}};
 if(stale7)window.SiteSearchBinaryV7={version:7,decodeAsync(){staleCalls++;throw Error('stale7');}};
 const document={documentElement:{lang:'en'},body:{classList:{toggle(){}}},querySelector:selector=>selector==='[data-site-search]'?form:selector==='[data-site-search-results]'?panel:null,querySelectorAll:()=>[],createElement:()=>({remove(){}}),head:{append(element){scripts.push(element.src);queueMicrotask(()=>{
  if(bundleError){element.onerror();return;}
  window.MiniSearch=function(){};window.SiteSearchWireV3={version:3};window.SiteSearchCore={createAsync:async(_mini,records)=>{received.push(records);return{search:()=>[]};}};
  window.SiteSearchBinaryV7={version:7,async decodeAsync(value,opts){assert(value instanceof Uint8Array);if(decodeError)throw Error('packet');assert.equal(opts.workerVersion,'c'.repeat(12));assert.equal(opts.decoderVersion,'d'.repeat(12));return{version:1,records:[value[10]===2?'new':'old']};}};element.onload();
 });}}};
 vm.runInNewContext(source(),{document,window,location,URL,TextDecoder,Uint8Array,history:{replaceState:(_a,_b,url)=>location.href=new URL(url,location.href).href},setTimeout:()=>0,clearTimeout(){},fetch:async(url,opts)=>{
  urls.push(String(url));assert.equal(opts.credentials,'omit');let done=false;
  return{ok:true,body:{getReader:()=>({async read(){if(done)return{done:true};done=true;return{done:false,value:oversized?{byteLength:8*1024*1024+1}:current};},async cancel(){cancel++;},releaseLock(){release++;}})}};
 }});
 const first=completed?await completed:null;
 return{first,scripts,urls,received,stamp,counts:()=>({staleCalls,old6Calls,cancel,release}),async run(){completed=completion();input.value='QML';handlers.submit({preventDefault(){}});return completed;},async retry(){decodeError=false;oversized=false;bundleError=false;return this.run();}};
}
test('v7 remains idle until intent and loads one bound main4 runtime plus only the binary7 packet',async()=>{
 const h=await mount({query:null});assert.deepEqual(h.scripts,[]);assert.deepEqual(h.urls,[]);assert.match(await h.run(),/^No results/);assert.equal(h.scripts.length,1);assert.match(h.scripts[0],/assets\/site-search-runtime-v7\.js\?v=e{12}$/);assert.match(h.urls[0],/assets\/search-records-v7\.bin\?v=[a-f0-9]{12}$/);await h.run();assert.equal(h.scripts.length,1);assert.equal(h.urls.length,1);
});
test('cached old6/stale7 globals cannot suppress runtime7; older HTML accepts a newer self-validating7 packet',async()=>{
 const h=await mount({stale7:true,newer:true});assert.match(h.first,/^No results/);assert.equal(h.scripts.length,1);assert.deepEqual(h.received,[['new']]);assert.equal(h.counts().staleCalls,0);assert.equal(h.counts().old6Calls,0);assert(h.urls[0].endsWith('?v='+h.stamp.slice(0,12)));
});
test('unknown/old format or bad runtime refuses; stream/decode/asset errors retry only7 without old6 fallback',async()=>{
 for(const mode of [{format:'6'},{format:'5'},{format:'8'},{runtimeVersion:'bad'}]){const h=await mount(mode);assert.match(h.first,/^Search could not load/);assert.equal(h.scripts.length,0);assert.equal(h.urls.length,0);}
 for(const mode of [{decodeError:true},{oversized:true},{bundleError:true}]){const h=await mount(mode);assert.match(h.first,/^Search could not load/);assert.equal(h.received.length,0);assert.match(await h.retry(),/^No results/);assert.equal(h.scripts.length,2);assert.equal(h.urls.length,2);assert(h.scripts.every(url=>url.includes('site-search-runtime-v7.js')));assert(h.urls.every(url=>url.includes('search-records-v7.bin')));assert.equal(h.counts().old6Calls,0);if(mode.oversized)assert.deepEqual([h.counts().cancel,h.counts().release],[1,2]);}
});
test('generated exact main4 bundle exports Binary7/Wire3 and leaves old Worker5 separate',()=>{
 const context={URL,TextDecoder,TextEncoder,Uint8Array,DataView,ArrayBuffer,crypto:crypto.webcrypto,location:new URL('https://example.test/'),setTimeout,clearTimeout};vm.runInNewContext(fs.readFileSync(path.join(assets,'site-search-runtime-v7.js'),'utf8'),context);assert.equal(typeof context.MiniSearch,'function');assert.equal(typeof context.SiteSearchCore.createAsync,'function');assert.equal(context.SiteSearchWireV3.version,3);assert.equal(context.SiteSearchBinaryV7.version,7);assert.equal(context.SiteSearchLzmaV6,undefined);
});

// Independent source and stdlib-compressed packets exercise the actual generated
// runtime, not the unchanged standalone Binary7 helper or a restore stub.
const {Worker:NodeWorker}=require('node:worker_threads');
const {spawnSync}=require('node:child_process');
const zlib=require('node:zlib');
const fields13=['id','scope','title','title_en','url','url_en','date','titles','topics','summary','summary_en','text','headings'];
const workerVersion=sha(fs.readFileSync(path.join(assets,'site-search-lzma-worker-v5.js'))).slice(0,12);
const decoderVersion=sha(fs.readFileSync(path.join(assets,'site-search-lzma-byte-v5.js'))).slice(0,12);
function rawMemberReference(){
 const names=['minisearch.js','site-search-core.js','site-search-wire-v3.js','site-search-binary-v7.js'];
 const raw=Buffer.concat([Buffer.from('/* ATRL search v7 */\n'),...names.flatMap((name,index)=>[Buffer.from(`\n;/*${index+1}*/\n`),fs.readFileSync(path.join(assets,name))]),Buffer.from('\n;\n')]);
 assert.equal(sha(raw),'841b7ace9c6ab5b34b17e3d505e07699748d473dfb107b10802070d438caf74a');
 return raw;
}
function loadActualRuntime(raw,commonJS=false){
 const context={URL,TextDecoder,TextEncoder,Uint8Array,DataView,ArrayBuffer,AbortController,crypto:crypto.webcrypto,
  location:new URL('https://example.test/AI_Tech_Review/'),setTimeout,clearTimeout,performance:{now:()=>0}};
 const exportsInOrder=[];
 if(commonJS){
  let current={};const module={};Object.defineProperty(module,'exports',{get(){return current;},set(value){current=value;exportsInOrder.push(value);}});
  context.module=module;context.exports=current;
 }
 vm.runInNewContext(raw.toString('utf8'),context,{timeout:1000});
 if(commonJS){assert.equal(exportsInOrder.length,4);return{MiniSearch:exportsInOrder[0],core:exportsInOrder[1],wire:exportsInOrder[2],binary:exportsInOrder[3],context};}
 return{MiniSearch:context.MiniSearch,core:context.SiteSearchCore,wire:context.SiteSearchWireV3,binary:context.SiteSearchBinaryV7,context};
}
let packetFixtures;
function independentPackets(){
 if(packetFixtures)return packetFixtures;
 const frozen=fs.readFileSync(path.join(__dirname,'../publication/search-compatibility/v4-7313d707.json'));
 assert.equal(sha(frozen),'14beda214acda2b56909d9e62f3f73c267768bc7bd4d894652d16839e2ef2294');
 const wire=JSON.parse(zlib.gunzipSync(Buffer.from(JSON.parse(frozen).data,'base64')).toString('utf8'));
 assert.deepEqual(wire.fields,fields13);
 const unicode=['independent-utf16-😀','reviews','한영 😀 e\u0301 \ud800','English 𝄞 \udfff','reviews/utf16/','reviews/utf16/en/','2026-12-22','QML 한영 😀','QEC MLFF','띄어쓰기와 \ud800 보존','English \udfff summary','quantum machine learning OLED','UTF16 😀 e\u0301'];
 wire.columns.forEach((column,index)=>column.push(unicode[index]));
 const newer=JSON.parse(JSON.stringify(wire));
 newer.columns.forEach((column,index)=>column.push(index===0?'independent-new-publication':unicode[index]));
 const raws=[wire,newer].map(value=>Buffer.from(JSON.stringify(value)+'\n'));
 const python=String.raw`import base64,hashlib,json,lzma,sys
out=[]
for value in json.load(sys.stdin):
 raw=base64.b64decode(value,validate=True)
 tail=bytearray(lzma.compress(raw,format=lzma.FORMAT_ALONE,filters=[{'id':lzma.FILTER_LZMA1,'preset':6,'dict_size':1048576,'lc':3,'lp':0,'pb':2}]))
 tail[5:13]=len(raw).to_bytes(8,'little');tail=bytes(tail)
 header={'version':7,'encoding':'lzma-alone-binary','bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'compressedBytes':len(tail),'compressedSha256':hashlib.sha256(tail).hexdigest()}
 encoded=json.dumps(header,ensure_ascii=True,separators=(',',':')).encode('ascii')
 packet=b'ATRL7\n'+len(encoded).to_bytes(4,'little')+encoded+tail
 out.append(base64.b64encode(packet).decode('ascii'))
print(json.dumps(out,separators=(',',':')))`;
 const result=spawnSync(process.env.ATRL_TEST_PYTHON||'python3',['-c',python],{input:JSON.stringify(raws.map(raw=>raw.toString('base64'))),encoding:'utf8',timeout:10000,maxBuffer:1024*1024});
 assert.equal(result.error,undefined);assert.equal(result.status,0,result.stderr);
 packetFixtures=JSON.parse(result.stdout).map((encoded,index)=>({packet:Buffer.from(encoded,'base64'),wire:index?newer:wire,unicode}));
 return packetFixtures;
}
function realWorkerFor(packet){
 const headerLength=packet.readUInt32LE(6),header=JSON.parse(packet.subarray(10,10+headerLength));
 const expectedTail=packet.subarray(10+headerLength);
 return class RealWorker{
  static instances=[];
  constructor(url){
   assert.equal(String(url),`https://example.test/AI_Tech_Review/assets/site-search-lzma-worker-v5.js?v=${workerVersion}&decoder=${decoderVersion}`);
   this.terminated=0;this.constructor.instances.push(this);
   this.child=new NodeWorker(path.join(__dirname,'helpers/lzma_v5_worker.cjs'),{workerData:{url:String(url),decoderVersion},resourceLimits:{maxOldGenerationSizeMb:32,maxYoungGenerationSizeMb:16,stackSizeMb:2}});
   this.child.on('message',data=>this.onmessage?.({data}));this.child.on('error',error=>this.onerror?.(error));
  }
  postMessage(data,transfers){
   assert.deepEqual(Object.keys(data),['bytes','expectedBytes','expectedSha256','compressedSha256']);
   assert.deepEqual(Buffer.from(data.bytes),expectedTail);assert.equal(data.expectedBytes,header.bytes);assert.equal(data.expectedSha256,header.sha256);
   assert.equal(data.compressedSha256,header.compressedSha256);assert.equal(transfers.length,1);assert.equal(transfers[0],data.bytes);
   this.child.postMessage(data,transfers);
  }
  terminate(){this.terminated++;this.exited=this.child.terminate();}
 };
}
const plain=value=>JSON.parse(JSON.stringify(value));
const optionsFor=(api,Worker)=>({root:'https://example.test/AI_Tech_Review/',workerVersion,decoderVersion,codec:api.wire,Worker,yieldTask:async()=>{}});
test('actual generated bundle preserves browser/CommonJS rows, UTF16 and rank through real unchanged Worker5/byte5',async()=>{
 const fixture=independentPackets()[0],reference=rawMemberReference(),generated=fs.readFileSync(path.join(assets,'site-search-runtime-v7.js'));
 const queries=['QML','quantum machine learning','양자 머신 러닝','QEC','양자 오류 정정','MLFF','machine learning force field','OLED','한영','😀','2026-12','?!'];
 for(const commonJS of [false,true]){
  const before=loadActualRuntime(reference,commonJS),after=loadActualRuntime(generated,commonJS);
  assert.equal(after.binary.version,7);assert.equal(after.wire.version,3);assert.equal(after.MiniSearch.name,before.MiniSearch.name);
  assert.deepEqual(Object.keys(after.core),Object.keys(before.core));assert.equal(after.context.SiteSearchLzmaV6,undefined);
  const restored=[];
  for(const api of [before,after]){
   const Worker=realWorkerFor(fixture.packet),result=await api.binary.decodeAsync(fixture.packet,optionsFor(api,Worker));
   assert.equal(Worker.instances.length,1);assert.equal(Worker.instances[0].terminated,1);await Worker.instances[0].exited;
   for(const row of result.records)assert.deepEqual(Array.from(Object.keys(row)),fields13);
   const last=result.records.at(-1);fields13.forEach((key,index)=>assert.deepEqual(Buffer.from(last[key],'utf16le'),Buffer.from(fixture.unicode[index],'utf16le')));
   restored.push(result);
  }
  assert.deepEqual(plain(restored[1]),plain(restored[0]));
  const direct=before.core.create(before.MiniSearch,restored[0].records),sync=after.core.create(after.MiniSearch,restored[1].records);let yields=0;
  const async=await after.core.createAsync(after.MiniSearch,restored[1].records,{batchSize:7,now:()=>0,yieldTask:async()=>{yields++;}});assert(yields>1);
  for(const query of queries)for(const scope of ['all','reviews','lectures','briefings','books']){
   const expected=plain(direct.search(query,scope));assert.deepEqual(plain(sync.search(query,scope)),expected);assert.deepEqual(plain(async.search(query,scope)),expected);
  }
 }
});
test('actual generated Binary7 preserves pre-allocation refusals and one-termination failure lifetimes',async()=>{
 const packet=independentPackets()[0].packet,api=loadActualRuntime(fs.readFileSync(path.join(assets,'site-search-runtime-v7.js')));let allocated=0;
 class Forbidden{constructor(){allocated++;throw Error('unexpected worker');}}
 const magic=Buffer.from(packet);magic[0]=66;
 for(const [value,extra] of [[magic,{}],[packet,{root:'https://foreign.test/'}],[packet,{timeoutMs:15001}],[packet,{signal:AbortSignal.abort()}]])await assert.rejects(api.binary.decodeAsync(value,{...optionsFor(api,Forbidden),...extra}));
 assert.equal(allocated,0);
 for(const mode of ['timeout','abort','wrong-result','extra-key']){
  let terminated=0;const controller=new AbortController();
  class Worker{postMessage(){if(mode==='abort')controller.abort();else if(mode!=='timeout')queueMicrotask(()=>this.onmessage?.({data:mode==='extra-key'?{ok:true,bytes:new ArrayBuffer(1),extra:true}:{ok:true,bytes:new ArrayBuffer(1)}}));}terminate(){terminated++;}}
  await assert.rejects(api.binary.decodeAsync(packet,{...optionsFor(api,Worker),timeoutMs:5,signal:controller.signal}));assert.equal(terminated,1);
 }
});
async function mountActualRuntime({packet,oldPacketHint,corrupt=false}){
 const scripts=[],urls=[],handlers={};let resolve,reject,deadline,old6Calls=0,stale7Calls=0;
 const Worker=realWorkerFor(packet),runtime=fs.readFileSync(path.join(assets,'site-search-runtime-v7.js'));
 const completion=()=>new Promise((done,fail)=>{resolve=done;reject=fail;deadline=setTimeout(()=>fail(Error('Actual runtime loader completion missing')),20000);});
 let pending=completion();
 const node=()=>({addEventListener(){}}),input={...node(),value:'',focus(){}},scope={...node(),value:'all',options:[{value:'all'}]};
 const status={set textContent(value){if(/^(No results|Search could not load)/.test(value)){clearTimeout(deadline);resolve(value);}}};
 const list={replaceChildren(){}},button=node(),panel={querySelector:selector=>selector==='[data-search-status]'?status:selector==='[data-search-list]'?list:button};
 const form={dataset:{root:'/AI_Tech_Review/',defaultScope:'all',searchFormat:'7',searchWireVersion:oldPacketHint.slice(0,12),searchWireSha256:oldPacketHint,searchCodecVersion:'a'.repeat(12),searchV3CodecVersion:'b'.repeat(12),searchWorkerVersion:workerVersion,searchByteDecoderVersion:decoderVersion,searchRuntimeVersion:sha(runtime).slice(0,12)},querySelector:selector=>selector.startsWith('input')?input:scope,addEventListener:(event,fn)=>handlers[event]=fn};
 const location={href:'https://example.test/AI_Tech_Review/?q=independentnoresultszz',origin:'https://example.test'};
 const window={URL,TextDecoder,TextEncoder,Uint8Array,DataView,ArrayBuffer,crypto:crypto.webcrypto,location:new URL(location.href),setTimeout,clearTimeout,performance:{now:()=>0},Worker,addEventListener(){},MiniSearch:function(){},SiteSearchCore:{createAsync(){throw Error('stale core');}},SiteSearchWireV3:{version:3},SiteSearchLzmaV6:{version:6,decodeAsync(){old6Calls++;throw Error('old6');}},SiteSearchBinaryV7:{version:7,decodeAsync(){stale7Calls++;throw Error('stale7');}}};
 const document={documentElement:{lang:'en'},body:{classList:{toggle(){}}},querySelector:selector=>selector==='[data-site-search]'?form:selector==='[data-site-search-results]'?panel:null,querySelectorAll:()=>[],createElement:()=>({remove(){}}),head:{append(element){scripts.push(element.src);queueMicrotask(()=>{try{vm.runInNewContext(runtime.toString('utf8'),window,{timeout:1000});element.onload();}catch(error){clearTimeout(deadline);reject(error);}});}}};
 vm.runInNewContext(source(),{document,window,location,URL,TextDecoder,Uint8Array,history:{replaceState:(_a,_b,url)=>location.href=new URL(url,location.href).href},setTimeout,clearTimeout,fetch:async(url,opts)=>{
  urls.push(String(url));assert.equal(opts.credentials,'omit');const bytes=Uint8Array.from(packet);if(corrupt)bytes[0]=66;let part=0;
  return{ok:true,body:{getReader:()=>({async read(){if(part===0){part++;return{done:false,value:bytes.subarray(0,17)};}if(part===1){part++;return{done:false,value:bytes.subarray(17)};}return{done:true};},async cancel(){},releaseLock(){}})}};
 }});
 const first=await pending;
 return{first,scripts,urls,Worker,counts:()=>({old6Calls,stale7Calls}),async run(){pending=completion();handlers.submit({preventDefault(){}});return pending;},async retry(){corrupt=false;return this.run();}};
}
test('actual generated runtime overrides stale caches, accepts newer7 and retries only7 after a failed packet',async()=>{
 const [old,newer]=independentPackets(),hint=sha(old.packet);
 const cached=await mountActualRuntime({packet:newer.packet,oldPacketHint:hint});assert.match(cached.first,/^No results/);assert.equal(cached.scripts.length,1);assert(cached.scripts[0].endsWith('?v='+sha(fs.readFileSync(path.join(assets,'site-search-runtime-v7.js'))).slice(0,12)));assert(cached.urls[0].endsWith('?v='+hint.slice(0,12)));assert.equal(cached.Worker.instances.length,1);assert.equal(cached.Worker.instances[0].terminated,1);await cached.Worker.instances[0].exited;
 assert.match(await cached.run(),/^No results/);assert.equal(cached.scripts.length,1);assert.equal(cached.urls.length,1);assert.equal(cached.Worker.instances.length,1);assert.deepEqual(cached.counts(),{old6Calls:0,stale7Calls:0});
 const retry=await mountActualRuntime({packet:newer.packet,oldPacketHint:hint,corrupt:true});assert.match(retry.first,/^Search could not load/);assert.equal(retry.Worker.instances.length,0);assert.match(await retry.retry(),/^No results/);assert.equal(retry.scripts.length,2);assert.equal(retry.urls.length,2);assert(retry.scripts.every(url=>url.includes('site-search-runtime-v7.js')));assert(retry.urls.every(url=>url.includes('search-records-v7.bin')));assert.deepEqual(retry.counts(),{old6Calls:0,stale7Calls:0});assert.equal(retry.Worker.instances.length,1);assert.equal(retry.Worker.instances[0].terminated,1);await retry.Worker.instances[0].exited;
});
