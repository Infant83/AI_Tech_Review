/* Isolated Node-local Fetch preview of the existing read-only query boundary.
 * Not imported by the live Worker, browser, publisher or delivery profile.
 * A trusted caller supplies one already-bound public-or-private snapshot.
 * Origin/request identity are correlation controls, not authentication.
 * This module does not establish Workers compatibility, CPU fit or log policy.
 */
'use strict';
const {evaluateQuery}=require('./search_query_contract.cjs');
const {MAX_REQUEST_BYTES,decodeQueryRequest}=require('./search_query_request_transport.cjs');
const {MAX_PAGE_BYTES,encodeQueryPage}=require('./search_query_page_transport.cjs');
const {createBoundedJson}=require('./search_transport_json.cjs');
const BODY_READ_TIMEOUT_MS=1000;
const REQUEST_ID_HEADER='X-ATRL-Search-Request';
const error=(code)=>Object.assign(new Error(code),{name:'QueryHttpPreviewError',code});
const typedLength=Object.getOwnPropertyDescriptor(Object.getPrototypeOf(Uint8Array.prototype),'byteLength').get;
const {copyBytes:copyChunk}=createBoundedJson({fail:code=>{throw error(code);},limit:'request_limit',invalidBytes:'invalid_body',byteCount:'invalid_body'});
const headers=()=>({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
  'Referrer-Policy':'no-referrer','Cross-Origin-Resource-Policy':'same-origin'});
function response(status,body,type='text/plain; charset=utf-8',extra={}){
  return new Response(body,{status,headers:{...headers(),'Content-Type':type,...extra}});
}
function reject(status,code,extra){return response(status,code+'\n',undefined,extra);}
function discardBody(request){
  if(!request.body?.locked){try{Promise.resolve(request.body?.cancel()).catch(()=>{});}catch{}}
}

async function boundedBody(request,timeoutMs){
  let reader;
  try{reader=request.body?.getReader();}catch{throw error('invalid_body');}
  if(!reader)throw error('invalid_body');
  const signal=request.signal;let timer,done=false,rejectControl;
  const stopped=new Promise((_,no)=>{rejectControl=no;});
  const aborted=()=>rejectControl(error('cancelled'));
  signal.addEventListener('abort',aborted,{once:true});
  timer=setTimeout(()=>rejectControl(error('body_timeout')),timeoutMs);
  if(signal.aborted)aborted();
  const chunks=[];let total=0;
  try{
    while(true){
      let part;
      try{part=await Promise.race([reader.read(),stopped]);}
      catch(e){if(e?.name==='QueryHttpPreviewError')throw e;throw error('invalid_body');}
      if(signal.aborted)throw error('cancelled');
      if(part.done){done=true;break;}
      // Empty chunks must not create an unbounded microtask/chunk loop that
      // starves the timer while consuming no bytes of the4096B allowance.
      let chunk;
      try{
        if(!(part.value instanceof Uint8Array)||typedLength.call(part.value)===0)throw error('invalid_body');
        // Reuse the existing intrinsic length/nonshared-backing/owned-copy
        // boundary. A shadow byteLength must never bypass the remaining cap.
        chunk=copyChunk(part.value,MAX_REQUEST_BYTES-total);
      }catch(e){if(e?.name==='QueryHttpPreviewError')throw e;throw error('invalid_body');}
      total+=chunk.length;chunks.push(chunk);
    }
    const own=new Uint8Array(total);let offset=0;
    for(const chunk of chunks){own.set(chunk,offset);offset+=chunk.length;}
    return own;
  }finally{
    clearTimeout(timer);signal.removeEventListener('abort',aborted);
    // Neither a rejected nor a never-settling producer cancellation may hang
    // this response. The outstanding read already has a race rejection handler.
    if(!done){try{Promise.resolve(reader.cancel()).catch(()=>{});}catch{}}
    try{reader.releaseLock();}catch{}
  }
}

function createReadOnlyQueryHandler({snapshot,origin,pathname='/api/search/query-preview',bodyReadTimeoutMs=BODY_READ_TIMEOUT_MS}={}){
  let url;
  try{url=new URL(origin);}catch{throw error('invalid_preview_configuration');}
  if(url.protocol!=='https:'||url.origin!==origin||url.href!==origin+'/'||
    typeof pathname!=='string'||!/^\/[A-Za-z0-9/_-]+$/.test(pathname)||
    !Number.isSafeInteger(bodyReadTimeoutMs)||bodyReadTimeoutMs<1||bodyReadTimeoutMs>5000||
    !snapshot||!/^[a-f0-9]{40}$/.test(snapshot.identity?.revision)||
    !/^[a-f0-9]{64}$/.test(snapshot.identity?.rawV3Sha256))throw error('invalid_preview_configuration');
  const expectedSource=Object.freeze({revision:snapshot.identity.revision,rawV3Sha256:snapshot.identity.rawV3Sha256});
  const target=origin+pathname;
  return async function handle(request){
    if(!(request instanceof Request))return reject(400,'invalid_request');
    const deny=(status,code,extra)=>{discardBody(request);return reject(status,code,extra);};
    // URL queries are never decoded as search requests or reflected in errors.
    if(request.url!==target)return deny(404,'not_found');
    if(request.headers.get('Origin')!==origin)return deny(403,'origin_rejected');
    if(request.method!=='POST')return deny(405,'method_rejected',{Allow:'POST'});
    const type=request.headers.get('Content-Type')?.trim().toLowerCase();
    if(!type||!/^application\/json(?:\s*;\s*charset=utf-8)?$/.test(type)||
      request.headers.has('Content-Encoding'))return deny(415,'media_type_rejected');
    if(request.headers.has('Transfer-Encoding'))return deny(400,'invalid_body');
    const requestId=request.headers.get(REQUEST_ID_HEADER);
    if(!/^[a-f0-9]{64}$/.test(requestId||''))return deny(400,'invalid_request_identity');
    const length=request.headers.get('Content-Length');let declared=null;
    if(length!==null){
      if(!/^(?:0|[1-9][0-9]{0,9})$/.test(length))return deny(400,'invalid_body_length');
      declared=Number(length);
      if(declared>MAX_REQUEST_BYTES)return deny(413,'request_limit');
    }
    try{
      const bytes=await boundedBody(request,bodyReadTimeoutMs);
      if(declared!==null&&declared!==bytes.byteLength)return deny(400,'invalid_body_length');
      const input=decodeQueryRequest(bytes,expectedSource,requestId);
      const control={signal:request.signal};
      const result=evaluateQuery(snapshot,input.rawQuery,input.scope,control);
      const page=encodeQueryPage(result,{offset:input.offset,count:input.count,...control},expectedSource,requestId);
      return response(200,page,'application/json; charset=utf-8');
    }catch(e){
      if(e?.name==='QueryHttpPreviewError'){
        if(e.code==='request_limit')return deny(413,'request_limit');
        if(e.code==='body_timeout')return deny(408,'body_timeout');
        if(e.code==='cancelled')return deny(499,'cancelled');
        return deny(400,'invalid_body');
      }
      if(e?.name==='QueryRequestTransportError'){
        if(e.code==='request_transport_limit')return deny(413,'request_limit');
        if(e.code==='request_source_mismatch')return deny(409,'source_mismatch');
        return deny(400,'invalid_request');
      }
      if(e?.name==='QueryPageTransportError'&&e.code==='page_transport_limit')return deny(413,'page_limit');
      if(e?.name==='QueryContractError'&&e.code==='query_cancelled')return deny(499,'cancelled');
      return deny(500,'query_failed');
    }
  };
}
module.exports=Object.freeze({BODY_READ_TIMEOUT_MS,REQUEST_ID_HEADER,MAX_REQUEST_BYTES,MAX_PAGE_BYTES,createReadOnlyQueryHandler});
