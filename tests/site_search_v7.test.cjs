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
