const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {Worker:NodeWorker}=require('node:worker_threads');
const generated=require('./helpers/lzma_v5_fixtures.cjs');
const transport=require('../scripts/public_assets/site-search-lzma-v6.js');
const codec=require('../scripts/public_assets/site-search-wire-v3.js');
const assets=path.resolve(__dirname,'../scripts/public_assets');
const sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
globalThis.location=new URL('https://example.test/AI_Tech_Review/');
const workerVersion=sha(fs.readFileSync(path.join(assets,'site-search-lzma-worker-v5.js'))).slice(0,12);
const decoderVersion=sha(fs.readFileSync(path.join(assets,'site-search-lzma-byte-v5.js'))).slice(0,12);
const wire=(name='current-v3')=>({...generated.fixtures.find(item=>item.name===name).envelope,version:6});
const options=extra=>({root:'https://example.test/AI_Tech_Review/',workerVersion,decoderVersion,codec,yieldTask:async()=>{},...extra});
class ActualWorker {
  static instances=[];
  constructor(url){this.url=url;this.terminated=0;ActualWorker.instances.push(this);this.child=new NodeWorker(path.join(__dirname,'helpers/lzma_v5_worker.cjs'),{workerData:{url,decoderVersion},resourceLimits:{maxOldGenerationSizeMb:32,maxYoungGenerationSizeMb:16,stackSizeMb:2}});this.child.on('message',data=>this.onmessage?.({data}));this.child.on('error',error=>this.onerror?.(error));}
  postMessage(data,transfer){this.child.postMessage(data,transfer);}
  terminate(){this.terminated++;this.exited=this.child.terminate();}
}
test('v6 envelope restores exact v3 records through unchanged Worker5/byte5 and keeps native UTF16/ranking',async()=>{
  assert.equal(transport.version,6);
  const result=await transport.decodeAsync(wire(),options({Worker:ActualWorker}));
  assert.deepEqual(result,generated.canonical);
  const instance=ActualWorker.instances.at(-1);
  assert.equal(instance.url,'https://example.test/AI_Tech_Review/assets/site-search-lzma-worker-v5.js?v='+workerVersion+'&decoder='+decoderVersion);
  assert.equal(instance.terminated,1);await instance.exited;
  const MiniSearch=require('../scripts/public_assets/minisearch.js'),core=require('../scripts/public_assets/site-search-core.js');
  const direct=core.create(MiniSearch,generated.canonical.records),restored=await core.createAsync(MiniSearch,result.records);
  for(const query of ['QML','OLED','한글','English','?!'])for(const scope of ['all','reviews','lectures','briefings','books'])assert.deepEqual(restored.search(query,scope),direct.search(query,scope));
});
test('API6 refuses stale5, unknown versions, extra keys, caps, bad hashes and foreign root before Worker allocation',async()=>{
  let allocated=0;class Forbidden{constructor(){allocated++;throw Error('unexpected Worker');}}
  const changes=[x=>x.version=5,x=>x.version=7,x=>x.extra=true,x=>x.bytes=2097153,x=>x.compressedSha256='0'.repeat(64),x=>x.data+='='];
  for(const change of changes){const value=wire();change(value);await assert.rejects(transport.decodeAsync(value,options({Worker:Forbidden})));}
  for(const extra of [{root:'https://foreign.test/'},{workerVersion:'bad'},{decoderVersion:'bad'},{timeoutMs:15001},{signal:AbortSignal.abort()}])await assert.rejects(transport.decodeAsync(wire(),options({Worker:Forbidden,...extra})));
  assert.equal(allocated,0);
});
test('API6 cancellation/timeout retains one termination and never falls back to5',async()=>{
  for(const mode of ['timeout','abort','wrong-result']){
    let terminated=0;const controller=new AbortController();
    class Worker{postMessage(){if(mode==='abort')controller.abort();else if(mode==='wrong-result')queueMicrotask(()=>this.onmessage({data:{ok:true,bytes:new ArrayBuffer(1)}}));}terminate(){terminated++;}}
    await assert.rejects(transport.decodeAsync(wire(),options({Worker,timeoutMs:5,signal:controller.signal})));
    assert.equal(terminated,1);
  }
});
