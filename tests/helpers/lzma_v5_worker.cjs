/* Browser Worker bridge: only the pinned, reviewed local production byte source. */
const {parentPort,workerData}=require('node:worker_threads');
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),crypto=require('node:crypto').webcrypto;
const assets=path.resolve(__dirname,'../../scripts/public_assets');
const sandbox={Uint8Array,ArrayBuffer,TextDecoder,URL,crypto,setTimeout,clearTimeout,location:new URL(workerData.url),
 postMessage:(message,transfer)=>parentPort.postMessage(message,transfer),close:()=>parentPort.close()};
sandbox.self=sandbox;const context=vm.createContext(sandbox);
sandbox.importScripts=relative=>{const url=new URL(relative,workerData.url);if(url.origin!==sandbox.location.origin||!url.pathname.endsWith('/assets/site-search-lzma-byte-v5.js')||url.search!=='?v='+workerData.decoderVersion||url.hash)throw Error('Pinned worker import');vm.runInContext(fs.readFileSync(path.join(assets,'site-search-lzma-byte-v5.js'),'utf8'),context);};
vm.runInContext(fs.readFileSync(path.join(assets,'site-search-lzma-worker-v5.js'),'utf8'),context);
parentPort.on('message',data=>sandbox.onmessage?.({data}));
