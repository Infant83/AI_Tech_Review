const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto');
const assets=path.resolve(__dirname,'../scripts/public_assets');
const controller=()=>fs.readFileSync(path.join(assets,'site-search-v6.js'),'utf8');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
async function mount({query='QML',format='6',stale6=false,newer=false,malformed=false,oversized=false,bundleError=false,runtimeVersion='e'.repeat(12)}={}){
  const old={version:6,revision:'old'},current={version:6,revision:newer?'new':'old'},stamp=sha(Buffer.from(JSON.stringify(old)+'\n'));
  const scripts=[],urls=[],received=[],handlers={},inputHandlers={};let staleCalls=0,old5Calls=0,cancel=0,release=0,notify;
  const completion=()=>new Promise((resolve,reject)=>{const deadline=setTimeout(()=>reject(Error('Bounded v6 loader completion missing')),5000);notify=value=>{clearTimeout(deadline);resolve(value);};});
  let completed=query===null?null:completion();
  const node=()=>({addEventListener(){}}),input={...node(),value:'',focus(){},addEventListener:(event,fn)=>inputHandlers[event]=fn},scope={...node(),value:'all',options:[{value:'all'}]};
  const status={set textContent(value){if(/^(No results|Search could not load)/.test(value))notify?.(value);}},list={replaceChildren(){}},button=node();
  const panel={querySelector:selector=>selector==='[data-search-status]'?status:selector==='[data-search-list]'?list:button};
  const form={dataset:{root:'/',defaultScope:'all',searchFormat:format,searchWireVersion:stamp.slice(0,12),searchWireSha256:stamp,searchCodecVersion:'a'.repeat(12),searchV3CodecVersion:'b'.repeat(12),searchWorkerVersion:'c'.repeat(12),searchByteDecoderVersion:'d'.repeat(12),searchRuntimeVersion:runtimeVersion},querySelector:selector=>selector.startsWith('input')?input:scope,addEventListener:(event,fn)=>handlers[event]=fn};
  const location={href:'https://example.test/'+(query===null?'':'?q='+query)};
  const window={MiniSearch:function(){},SiteSearchWireV3:{version:3},SiteSearchLzmaV5:{version:5,decodeAsync(){old5Calls++;throw Error('old5');}},SiteSearchCore:{createAsync:async()=>({search:()=>[]})},addEventListener(){}};
  if(stale6)window.SiteSearchLzmaV6={version:6,decodeAsync(){staleCalls++;throw Error('stale6');}};
  const document={documentElement:{lang:'en'},body:{classList:{toggle(){}}},querySelector:selector=>selector==='[data-site-search]'?form:selector==='[data-site-search-results]'?panel:null,querySelectorAll:()=>[],createElement:()=>({remove(){}}),head:{append(element){scripts.push(element.src);queueMicrotask(()=>{
    if(bundleError){element.onerror();return;}
    window.MiniSearch=function(){};window.SiteSearchWireV3={version:3};window.SiteSearchCore={createAsync:async(_mini,records)=>{received.push(records);return{search:()=>[]};}};
    window.SiteSearchLzmaV6={version:6,async decodeAsync(value,opts){if(value.version!==6)throw Error('version');assert.equal(opts.workerVersion,'c'.repeat(12));assert.equal(opts.decoderVersion,'d'.repeat(12));return{version:1,records:[value.revision]};}};element.onload();
  });}}};
  vm.runInNewContext(controller(),{document,window,location,URL,TextDecoder,Uint8Array,history:{replaceState:(_a,_b,url)=>location.href=new URL(url,location.href).href},setTimeout:()=>0,clearTimeout(){},fetch:async(url,opts)=>{
    urls.push(String(url));assert.equal(opts.credentials,'omit');let done=false;
    return{ok:true,body:{getReader:()=>({async read(){if(done)return{done:true};done=true;return{done:false,value:oversized?{byteLength:8*1024*1024+1}:new TextEncoder().encode(JSON.stringify(malformed?{version:5}:current)+'\n')};},async cancel(){cancel++;},releaseLock(){release++;}})}};
  }});
  const first=completed?await completed:null;
  return{first,scripts,urls,received,stamp,current,counts:()=>({staleCalls,old5Calls,cancel,release}),async run(){completed=completion();input.value='QML';handlers.submit({preventDefault(){}});return completed;},async retry(){malformed=false;oversized=false;bundleError=false;return this.run();}};
}
test('v6 controller is idle until intent and loads one hash-addressed MAIN4 bundle plus only v6 data',async()=>{
  const idle=await mount({query:null});assert.deepEqual(idle.scripts,[]);assert.deepEqual(idle.urls,[]);
  assert.match(await idle.run(),/^No results/);assert.equal(idle.scripts.length,1);assert.match(idle.scripts[0],/assets\/site-search-runtime-v6\.js\?v=e{12}$/);assert.match(idle.urls[0],/assets\/search-records-v6\.json\?v=[a-f0-9]{12}$/);
  await idle.run();assert.equal(idle.scripts.length,1);assert.equal(idle.urls.length,1);
});
test('cached old5 and preexisting stale6 globals cannot suppress current runtime6 or compatible6 freshness',async()=>{
  const h=await mount({stale6:true,newer:true});assert.match(h.first,/^No results/);assert.equal(h.scripts.length,1);assert.deepEqual(h.received,[['new']]);assert.equal(h.counts().staleCalls,0);assert.equal(h.counts().old5Calls,0);assert(h.urls[0].endsWith('?v='+h.stamp.slice(0,12)));
});
test('format6 alone is accepted; retries stay6 and malformed or oversized data cannot use stale5 fallback',async()=>{
  for(const mode of [{format:'5'},{format:'4'},{runtimeVersion:'bad'}]){const h=await mount(mode);assert.match(h.first,/^Search could not load/);assert.equal(h.scripts.length,0);assert.equal(h.urls.length,0);}
  for(const mode of [{malformed:true},{oversized:true},{bundleError:true}]){const h=await mount(mode);assert.match(h.first,/^Search could not load/);assert.equal(h.received.length,0);assert.match(await h.retry(),/^No results/);assert.equal(h.scripts.length,2);assert.equal(h.urls.length,2);assert(h.scripts.every(url=>url.includes('site-search-runtime-v6.js')));assert(h.urls.every(url=>url.includes('search-records-v6.json')));assert.equal(h.counts().old5Calls,0);if(mode.oversized)assert.deepEqual([h.counts().cancel,h.counts().release],[1,2]);}
});
test('exact runtime bundle exports browser APIs6/3 and preserves separate Worker5 loading',()=>{
  const context={URL,TextDecoder,Uint8Array,ArrayBuffer,crypto:crypto.webcrypto,location:new URL('https://example.test/'),atob,btoa,setTimeout,clearTimeout};
  vm.runInNewContext(fs.readFileSync(path.join(assets,'site-search-runtime-v6.js'),'utf8'),context);
  assert.equal(typeof context.MiniSearch,'function');assert.equal(typeof context.SiteSearchCore.createAsync,'function');assert.equal(context.SiteSearchWireV3.version,3);assert.equal(context.SiteSearchLzmaV6.version,6);assert.equal(context.SiteSearchLzmaV5,undefined);
});
