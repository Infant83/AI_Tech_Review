/* Local, bounded page serialization over the existing opaque query boundary.
 * No HTTP/cursor/cache/logging, browser installation or profile activation.
 * Request identity prevents local mix-ups; it is not authentication.
 */
'use strict';
const {pageQuery}=require('./search_query_contract.cjs');
const FIELDS=Object.freeze(['id','scope','title','title_en','url','url_en','date','titles','topics','summary','summary_en','text','headings']);
const KEYS=Object.freeze(['version','source','request','total','offset','nextOffset','rows']);
const MAX_PAGE_BYTES=100000;
const typed=Uint8Array.prototype;
const byteLength=Object.getOwnPropertyDescriptor(Object.getPrototypeOf(typed),'byteLength').get;
const backingBuffer=Object.getOwnPropertyDescriptor(Object.getPrototypeOf(typed),'buffer').get;
const arrayLength=Object.getOwnPropertyDescriptor(ArrayBuffer.prototype,'byteLength').get;
const setBytes=typed.set;
const own=(value,key)=>Object.prototype.hasOwnProperty.call(value,key);
function fail(code){const error=new Error(code);error.name='QueryPageTransportError';error.code=code;throw error;}
function object(value){return value!==null&&typeof value==='object'&&!Array.isArray(value);}
function keys(value,wanted){return object(value)&&Object.keys(value).length===wanted.length&&Object.keys(value).every((key,i)=>key===wanted[i]);}
function limit(value){if(!Number.isSafeInteger(value)||value<1||value>MAX_PAGE_BYTES)fail('invalid_page_byte_limit');return value;}
function source(value){
  if(!keys(value,['revision','rawV3Sha256']))fail('invalid_page_source');
  const revision=value.revision,rawV3Sha256=value.rawV3Sha256;
  if(typeof revision!=='string'||!/^[a-f0-9]{40}$/.test(revision)||typeof rawV3Sha256!=='string'||!/^[a-f0-9]{64}$/.test(rawV3Sha256))fail('invalid_page_source');
  return Object.freeze({revision,rawV3Sha256});
}
function request(value){if(typeof value!=='string'||!/^[a-f0-9]{64}$/.test(value))fail('invalid_page_request');return value;}
function sameSource(a,b){return a.revision===b.revision&&a.rawV3Sha256===b.rawV3Sha256;}
function validate(value){
  if(!keys(value,KEYS)||value.version!==1)fail('invalid_page_envelope');
  source(value.source);request(value.request);
  if(!Number.isSafeInteger(value.total)||value.total<0||Object.is(value.total,-0)||!Number.isSafeInteger(value.offset)||value.offset<0||!Array.isArray(value.rows))fail('invalid_page_range');
  const start=Math.min(value.offset,value.total),end=start+value.rows.length;
  if(end>value.total||(start<value.total&&value.rows.length===0)||value.nextOffset!==(end<value.total?end:null))fail('invalid_page_range');
  for(const row of value.rows){
    const scored=object(row)&&own(row,'score');
    if(!keys(row,scored?[...FIELDS,'score']:FIELDS)||FIELDS.some(key=>typeof row[key]!=='string'))fail('invalid_page_row');
    // Refuse nonfinite scores rather than silently replacing them with null.
    // The writer explicitly spells -0, preserving its original Number value.
    if(scored&&(!Number.isFinite(row.score)||typeof row.score!=='number'))fail('invalid_page_score');
  }
}
function quotedBytes(value,remaining){
  let bytes=2;
  if(bytes>remaining)fail('page_transport_limit');
  for(let i=0;i<value.length;i++){
    const c=value.charCodeAt(i);
    if(c===34||c===92||[8,9,10,12,13].includes(c))bytes+=2;
    else if(c<32)bytes+=6;
    else if(c>=0xd800&&c<=0xdbff){
      const next=value.charCodeAt(i+1);
      if(next>=0xdc00&&next<=0xdfff){bytes+=4;i++;}else bytes+=6;
    }else if(c>=0xdc00&&c<=0xdfff)bytes+=6;
    else bytes+=c<128?1:c<2048?2:3;
    if(bytes>remaining)fail('page_transport_limit');
  }
  return bytes;
}
function serialize(value,maxBytes){
  // Each string is measured before JSON.stringify can allocate its escaped
  // form. All chunks share one cap including punctuation and the final LF.
  // This bounds wire output, not the engine/snapshot or process peak heap.
  const chunks=[];let used=0;
  const token=text=>{const size=text.length;if(size>maxBytes-used)fail('page_transport_limit');used+=size;chunks.push(text);};
  const string=text=>{const size=quotedBytes(text,maxBytes-used);used+=size;chunks.push(JSON.stringify(text));};
  function emit(item){
    if(typeof item==='string')string(item);
    else if(item===null)token('null');
    else if(typeof item==='number')token(Object.is(item,-0)?'-0':JSON.stringify(item));
    else if(Array.isArray(item)){token('[');item.forEach((child,i)=>{if(i)token(',');emit(child);});token(']');}
    else{token('{');Object.keys(item).forEach((key,i)=>{if(i)token(',');string(key);token(':');emit(item[key]);});token('}');}
  }
  emit(value);token('\n');
  const encoded=new TextEncoder().encode(chunks.join(''));
  if(encoded.byteLength!==used)fail('page_transport_byte_count');
  return encoded;
}
function copyBytes(value,maxBytes){
  let length,view,backing;
  if(value instanceof Uint8Array){length=byteLength.call(value);backing=backingBuffer.call(value);view=value;}
  else if(value instanceof ArrayBuffer){length=arrayLength.call(value);backing=value;view=new Uint8Array(value);}
  else fail('invalid_page_bytes');
  // Intrinsic brand validation also catches foreign-realm shared buffers.
  try{arrayLength.call(backing);}catch{fail('invalid_page_bytes');}
  if(length<1||length>maxBytes)fail('page_transport_limit');
  const bytes=new Uint8Array(length);setBytes.call(bytes,view);return bytes;
}
function encodeQueryPage(boundResult,pageOptions,expectedSource,requestIdentity,maxBytes=MAX_PAGE_BYTES){
  maxBytes=limit(maxBytes);
  const identity=source(expectedSource),localRequest=request(requestIdentity);
  if(!object(pageOptions))fail('invalid_page_options');
  // Capture trusted options before pageQuery invokes cancellation callbacks.
  const options={offset:pageOptions.offset,count:pageOptions.count,expectedIdentity:identity,signal:pageOptions.signal,isCurrent:pageOptions.isCurrent};
  if(own(pageOptions,'generation'))options.generation=pageOptions.generation;
  const page=pageQuery(boundResult,options);
  const envelope={version:1,source:identity,request:localRequest,total:page.total,offset:page.offset,nextOffset:page.nextOffset,rows:page.rows};
  validate(envelope);
  return serialize(envelope,maxBytes);
}
function decodeQueryPage(input,expectedSource,requestIdentity,maxBytes=MAX_PAGE_BYTES){
  maxBytes=limit(maxBytes);
  const identity=source(expectedSource),localRequest=request(requestIdentity),bytes=copyBytes(input,maxBytes);
  let text,value;
  try{text=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(bytes);}catch{fail('page_transport_utf8');}
  try{value=JSON.parse(text);}catch{fail('page_transport_json');}
  validate(value);
  if(!sameSource(value.source,identity))fail('page_source_mismatch');
  if(value.request!==localRequest)fail('page_request_mismatch');
  // Exact canonical bytes also reject duplicate keys, alternate spellings,
  // whitespace, trailing input and replacement of escaped lone surrogates.
  const canonical=serialize(value,maxBytes);
  if(canonical.length!==bytes.length||canonical.some((byte,i)=>byte!==bytes[i]))fail('noncanonical_page_transport');
  Object.freeze(value.source);value.rows.forEach(Object.freeze);Object.freeze(value.rows);
  return Object.freeze(value);
}
module.exports=Object.freeze({MAX_PAGE_BYTES,encodeQueryPage,decodeQueryPage});
