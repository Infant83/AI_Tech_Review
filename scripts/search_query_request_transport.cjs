/* Local request wire boundary. A trusted caller chooses the snapshot and
 * binds this opaque request identity to its own query generation. No HTTP,
 * logging, source lookup, cancellation callback or profile is installed.
 */
'use strict';
const {createBoundedJson}=require('./search_transport_json.cjs');
const MAX_REQUEST_BYTES=4096;
const KEYS=Object.freeze(['version','source','request','rawQuery','scope','offset','count']);
const OPTIONS=Object.freeze(['rawQuery','scope','offset','count']);
function fail(code){const error=new Error(code);error.name='QueryRequestTransportError';error.code=code;throw error;}
const {serialize,copyBytes}=createBoundedJson({fail,limit:'request_transport_limit',invalidBytes:'invalid_request_bytes',byteCount:'request_transport_byte_count'});
function object(value){return value!==null&&typeof value==='object'&&!Array.isArray(value);}
function keys(value,wanted){return object(value)&&Object.keys(value).length===wanted.length&&Object.keys(value).every((key,i)=>key===wanted[i]);}
function limit(value){if(!Number.isSafeInteger(value)||value<1||value>MAX_REQUEST_BYTES)fail('invalid_request_byte_limit');return value;}
function source(value){
  if(!keys(value,['revision','rawV3Sha256']))fail('invalid_request_source');
  const revision=value.revision,rawV3Sha256=value.rawV3Sha256;
  if(typeof revision!=='string'||!/^[a-f0-9]{40}$/.test(revision)||typeof rawV3Sha256!=='string'||!/^[a-f0-9]{64}$/.test(rawV3Sha256))fail('invalid_request_source');
  return Object.freeze({revision,rawV3Sha256});
}
function request(value){if(typeof value!=='string'||!/^[a-f0-9]{64}$/.test(value))fail('invalid_request_identity');return value;}
function validate(value){
  if(!keys(value,KEYS)||value.version!==1)fail('invalid_request_envelope');
  source(value.source);request(value.request);
  // Strings retain their code units. Unknown scopes reach the original Core;
  // this wire does not add UI cropping, normalization or scope fallback.
  if(typeof value.rawQuery!=='string'||typeof value.scope!=='string')fail('invalid_request_query');
  if(!Number.isSafeInteger(value.offset)||value.offset<0||!Number.isSafeInteger(value.count)||value.count<1)fail('invalid_request_range');
}
function encodeQueryRequest(options,expectedSource,requestIdentity,maxBytes=MAX_REQUEST_BYTES){
  maxBytes=limit(maxBytes);
  const identity=source(expectedSource),localRequest=request(requestIdentity);
  if(!object(options)||Reflect.ownKeys(options).length!==OPTIONS.length||OPTIONS.some(key=>!Object.prototype.hasOwnProperty.call(options,key)))fail('invalid_request_options');
  const envelope={version:1,source:identity,request:localRequest,rawQuery:options.rawQuery,scope:options.scope,offset:options.offset,count:options.count};
  validate(envelope);
  return serialize(envelope,maxBytes);
}
function decodeQueryRequest(input,expectedSource,requestIdentity,maxBytes=MAX_REQUEST_BYTES){
  maxBytes=limit(maxBytes);
  const identity=source(expectedSource),localRequest=request(requestIdentity),bytes=copyBytes(input,maxBytes);
  let text,value;
  try{text=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(bytes);}catch{fail('request_transport_utf8');}
  try{value=JSON.parse(text);}catch{fail('request_transport_json');}
  validate(value);
  if(value.source.revision!==identity.revision||value.source.rawV3Sha256!==identity.rawV3Sha256)fail('request_source_mismatch');
  if(value.request!==localRequest)fail('request_identity_mismatch');
  const canonical=serialize(value,maxBytes);
  if(canonical.length!==bytes.length||canonical.some((byte,i)=>byte!==bytes[i]))fail('noncanonical_request_transport');
  Object.freeze(value.source);
  return Object.freeze(value);
}
module.exports=Object.freeze({MAX_REQUEST_BYTES,encodeQueryRequest,decodeQueryRequest});
