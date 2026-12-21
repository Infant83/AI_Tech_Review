const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {Worker:NodeWorker}=require('node:worker_threads');
const generated=require('./helpers/lzma_v5_fixtures.cjs');
const transport=require('../scripts/public_assets/site-search-binary-v7.js');
const codec=require('../scripts/public_assets/site-search-wire-v3.js');
const assets=path.resolve(__dirname,'../scripts/public_assets'),sha=raw=>crypto.createHash('sha256').update(raw).digest('hex');
globalThis.location=new URL('https://example.test/AI_Tech_Review/');
const workerVersion=sha(fs.readFileSync(path.join(assets,'site-search-lzma-worker-v5.js'))).slice(0,12),decoderVersion=sha(fs.readFileSync(path.join(assets,'site-search-lzma-byte-v5.js'))).slice(0,12);
const fixture=generated.fixtures.find(item=>item.name==='current-v3');
function packet({changes={},headerText,tail=Buffer.from(fixture.compressed)}={}){
 const old=fixture.envelope,header={version:7,encoding:'lzma-alone-binary',bytes:old.bytes,sha256:old.sha256,compressedBytes:old.compressedBytes,compressedSha256:old.compressedSha256,...changes};
 const raw=Buffer.from(headerText===undefined?JSON.stringify(header):headerText,'utf8'),prefix=Buffer.alloc(10);prefix.write('ATRL7\n');prefix.writeUInt32LE(raw.length,6);return Buffer.concat([prefix,raw,tail]);
}
const options=extra=>({root:'https://example.test/AI_Tech_Review/',workerVersion,decoderVersion,codec,yieldTask:async()=>{},...extra});
class ActualWorker{
 static instances=[];
 constructor(url){this.url=url;this.terminated=0;ActualWorker.instances.push(this);this.child=new NodeWorker(path.join(__dirname,'helpers/lzma_v5_worker.cjs'),{workerData:{url,decoderVersion},resourceLimits:{maxOldGenerationSizeMb:32,maxYoungGenerationSizeMb:16,stackSizeMb:2}});this.child.on('message',data=>this.onmessage?.({data}));this.child.on('error',error=>this.onerror?.(error));}
 postMessage(data,transfer){assert.deepEqual(Object.keys(data),['bytes','expectedBytes','expectedSha256','compressedSha256']);assert.deepEqual(Buffer.from(data.bytes),Buffer.from(fixture.compressed));assert.equal(transfer.length,1);assert.equal(transfer[0],data.bytes);this.child.postMessage(data,transfer);}
 terminate(){this.terminated++;this.exited=this.child.terminate();}
}
test('binary7 restores identical original13 fields/order/UTF16 and rank through unchanged Worker5 tail protocol',async()=>{
 assert.equal(transport.version,7);const input=packet(),before=sha(input);
 const backing=Buffer.concat([Buffer.from('outside-prefix'),input,Buffer.from('outside-suffix')]);
 const view=new Uint8Array(backing.buffer,backing.byteOffset+14,input.byteLength);
 for(const data of [input,input.buffer.slice(input.byteOffset,input.byteOffset+input.byteLength),view]){
  const result=await transport.decodeAsync(data,options({Worker:ActualWorker}));assert.deepEqual(result,generated.canonical);
  const instance=ActualWorker.instances.at(-1);assert.equal(instance.url,'https://example.test/AI_Tech_Review/assets/site-search-lzma-worker-v5.js?v='+workerVersion+'&decoder='+decoderVersion);assert.equal(instance.terminated,1);await instance.exited;
  const MiniSearch=require('../scripts/public_assets/minisearch.js'),core=require('../scripts/public_assets/site-search-core.js'),direct=core.create(MiniSearch,generated.canonical.records),restored=await core.createAsync(MiniSearch,result.records);
  for(const query of ['QML','OLED','한글','English','?!'])for(const scope of ['all','reviews','lectures','briefings','books'])assert.deepEqual(restored.search(query,scope),direct.search(query,scope));
 }
 assert.equal(sha(input),before);assert.equal(input.byteLength,packet().byteLength);
});
test('binary7 refuses framing, ordered canonical six-key headers, wrong binding/caps and foreign roots before Worker allocation',async()=>{
 let allocated=0;class Forbidden{constructor(){allocated++;throw Error('unexpected Worker');}}
 const old=JSON.parse(packet().subarray(10,10+packet().readUInt32LE(6)).toString());
 const duplicate=JSON.stringify(old).replace('"version":7','"version":7,"version":7'),reordered={encoding:old.encoding,version:7,...Object.fromEntries(Object.entries(old).slice(2))};
 const bad=[new Uint8Array(),new Uint8Array([65]),packet({changes:{version:6}}),packet({changes:{version:8}}),packet({changes:{bytes:true}}),packet({changes:{bytes:2097153}}),packet({changes:{compressedBytes:2097153}}),packet({changes:{extra:true}}),packet({changes:{compressedSha256:'0'.repeat(64)}}),packet({headerText:duplicate}),packet({headerText:JSON.stringify(reordered)}),packet({headerText:JSON.stringify(old)+'\n'}),packet({headerText:JSON.stringify(old).replace('"version":7','"version":7.0')}),packet({headerText:JSON.stringify(old).replace('"version":7','"version":NaN')}),packet({headerText:' '.repeat(513)}),packet({headerText:'{"version":"한"}'}),Buffer.concat([packet(),Buffer.from([0])]),packet().subarray(0,packet().length-1)];
 const magic=packet();magic[0]=66;bad.push(magic);const length=packet();length.writeUInt32LE(0xffffffff,6);bad.push(length);
 for(const value of bad)await assert.rejects(transport.decodeAsync(value,options({Worker:Forbidden})));
 for(const value of [null,{},new DataView(new ArrayBuffer(10))])await assert.rejects(transport.decodeAsync(value,options({Worker:Forbidden})));
 for(const extra of [{root:'https://foreign.test/'},{workerVersion:'bad'},{decoderVersion:'bad'},{timeoutMs:15001},{signal:AbortSignal.abort()}])await assert.rejects(transport.decodeAsync(packet(),options({Worker:Forbidden,...extra})));
 assert.equal(allocated,0);
});
test('binary7 timeout, abort, extra response keys and wrong output settle once and terminate without fallback',async()=>{
 for(const mode of ['timeout','abort','wrong-result','extra-key']){
  let terminated=0;const controller=new AbortController();
  class Worker{postMessage(){if(mode==='abort')controller.abort();else if(mode!=='timeout')queueMicrotask(()=>{const bytes=mode==='extra-key'?new ArrayBuffer(fixture.envelope.bytes):new ArrayBuffer(1);this.onmessage?.({data:mode==='extra-key'?{ok:true,bytes,extra:true}:{ok:true,bytes}});});}terminate(){terminated++;}}
  await assert.rejects(transport.decodeAsync(packet(),options({Worker,timeoutMs:5,signal:controller.signal})));assert.equal(terminated,1);
 }
});

test('binary7 raw digest remains verified after unchanged Worker5 restoration',async()=>{
 await assert.rejects(transport.decodeAsync(packet({changes:{sha256:'0'.repeat(64)}}),options({Worker:ActualWorker})));
 const instance=ActualWorker.instances.at(-1);assert.equal(instance.terminated,1);await instance.exited;
});
