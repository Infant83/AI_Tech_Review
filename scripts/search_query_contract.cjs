/* Immutable local query boundary. Trusted dependency injection is not source
 * authentication: callers/verification receipts bind the actual engine files.
 * No HTTP, controller, publication, persistence or delivery-profile activation.
 */
'use strict';

const {createHash}=require('node:crypto');
const FIELDS=Object.freeze(['id','scope','title','title_en','url','url_en','date','titles','topics','summary','summary_en','text','headings']);
const MAX_RAW_BYTES=8*1024*1024; // Existing MAX_WIRE_BYTES; not Binary7's2MiB ALONE raw limit.
const snapshots=new WeakMap(),results=new WeakMap();
const typedPrototype=Object.getPrototypeOf(Uint8Array.prototype);
const typedByteLength=Object.getOwnPropertyDescriptor(typedPrototype,'byteLength').get;
const arrayByteLength=Object.getOwnPropertyDescriptor(ArrayBuffer.prototype,'byteLength').get;
const setBytes=Uint8Array.prototype.set;
const hasOwn=(object,key)=>Object.prototype.hasOwnProperty.call(object,key);

function fail(code){const error=new Error(code);error.name='QueryContractError';error.code=code;throw error;}
function object(value){return value!==null&&typeof value==='object';}
function copiedRaw(value){
  let length,view;
  if(value instanceof Uint8Array){length=typedByteLength.call(value);view=value;}
  else if(value instanceof ArrayBuffer){length=arrayByteLength.call(value);view=new Uint8Array(value);}
  else fail('invalid_raw_v3_bytes');
  if(length<1||length>MAX_RAW_BYTES)fail('raw_v3_limit');
  const own=new Uint8Array(length);setBytes.call(own,view);return own;
}
function control(options={}){
  if(!object(options))fail('invalid_query_control');
  const signal=options.signal,generation=options.generation,isCurrent=options.isCurrent;
  if(isCurrent!==undefined&&isCurrent!==null&&typeof isCurrent!=='function')fail('invalid_generation_control');
  return Object.freeze({signal,generation,isCurrent});
}
function checkControl(value){
  if(value.signal?.aborted)fail('query_cancelled');
  if(value.isCurrent&&!value.isCurrent(value.generation))fail('stale_generation');
}
function sameIdentity(value,identity){
  return object(value)&&value.revision===identity.revision&&value.rawV3Sha256===identity.rawV3Sha256;
}
function sourceRow(row){
  if(!object(row)||Array.isArray(row))fail('invalid_decoded_row');
  const keys=Object.keys(row);
  if(keys.length!==FIELDS.length||FIELDS.some((field,index)=>keys[index]!==field))fail('invalid_decoded_row');
  const own={};
  for(const field of FIELDS){if(typeof row[field]!=='string')fail('invalid_decoded_row');own[field]=row[field];}
  return Object.freeze(own);
}
function resultRow(row){
  if(!object(row)||Array.isArray(row))fail('invalid_core_result');
  const keys=Object.keys(row),scored=hasOwn(row,'score');
  if(keys.length!==FIELDS.length+(scored?1:0)||FIELDS.some((field,index)=>keys[index]!==field)||scored&&keys[FIELDS.length]!=='score')fail('invalid_core_result');
  const own={};
  for(const field of FIELDS){if(typeof row[field]!=='string')fail('invalid_core_result');own[field]=row[field];}
  if(scored){if(typeof row.score!=='number')fail('invalid_core_result');own.score=row.score;}
  return Object.freeze(own);
}

async function bindQuerySnapshot(source,dependencies){
  if(!object(source)||!object(dependencies))fail('invalid_snapshot_input');
  // Read/copy all caller-owned inputs and trusted function references before the first await.
  const revision=source.revision,rawInput=source.rawV3,expected=source.rawV3Sha256;
  const MiniSearch=dependencies.MiniSearch,core=dependencies.core,wire=dependencies.wire;
  const create=core?.createAsync,decode=wire?.decodeAsync;
  const yieldTask=dependencies.yieldTask,now=dependencies.now;
  const bindingControl=control({signal:dependencies.signal});
  if(typeof revision!=='string'||!/^[a-f0-9]{40}$/.test(revision))fail('invalid_revision');
  if(typeof expected!=='string'||!/^[a-f0-9]{64}$/.test(expected))fail('invalid_raw_v3_sha256');
  if(typeof MiniSearch!=='function'||typeof create!=='function'||wire?.version!==3||typeof decode!=='function')fail('invalid_query_dependencies');
  const raw=copiedRaw(rawInput);
  if(createHash('sha256').update(raw).digest('hex')!==expected)fail('snapshot_hash_mismatch');
  const identity=Object.freeze({revision,rawV3Sha256:expected});
  checkControl(bindingControl);
  const parsed=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
  const yieldCaptured=yieldTask||(()=>new Promise(resolve=>setTimeout(resolve,0)));
  const guardedYield=async()=>{checkControl(bindingControl);await yieldCaptured();checkControl(bindingControl);};
  // Do not impose a new canonical spelling/duplicate-key parser or2MiB raw cap.
  // The actual injected v3 decoder owns existing shape/UTF16/decoded-JSON bounds.
  const decoded=await decode.call(wire,parsed,{yieldTask:guardedYield,now});
  checkControl(bindingControl);
  if(!object(decoded)||decoded.version!==1||typeof decoded.coverage!=='string'||!Array.isArray(decoded.records))fail('invalid_decoded_snapshot');
  const rows=Object.freeze(decoded.records.map(sourceRow)),coverage=decoded.coverage;
  const engine=await create.call(core,MiniSearch,rows,{yieldTask:guardedYield,now});
  checkControl(bindingControl);
  const search=engine?.search;
  if(typeof search!=='function')fail('invalid_query_engine');
  const handle=Object.freeze({identity,coverage,recordCount:rows.length});
  snapshots.set(handle,{identity,raw,rows,engine,search});
  return handle;
}

function evaluateQuery(snapshot,rawQuery,scope='all',options={}){
  const state=object(snapshot)&&snapshots.get(snapshot);
  if(!state)fail('invalid_snapshot_handle');
  const selected=control(options);checkControl(selected);
  // Exactly one original Core call: no coercion, normalization, UI crop, scope
  // fallback, URL filtering or query serialization is added by this boundary.
  const found=state.search.call(state.engine,rawQuery,scope);
  if(!Array.isArray(found))fail('invalid_core_results');
  const rows=Object.freeze(found.map(resultRow));
  checkControl(selected);
  const handle=Object.freeze({identity:state.identity,total:rows.length});
  results.set(handle,{identity:state.identity,rows,control:selected});
  return handle;
}

function pageQuery(boundResult,options={}){
  const state=object(boundResult)&&results.get(boundResult);
  if(!state)fail('invalid_result_handle');
  if(!object(options))fail('invalid_page_options');
  const givenOffset=options.offset,givenCount=options.count,givenIdentity=options.expectedIdentity;
  const offset=givenOffset===undefined?0:givenOffset,count=givenCount===undefined?10:givenCount;
  const expectedIdentity=givenIdentity===undefined?state.identity:givenIdentity;
  const explicitGeneration=hasOwn(options,'generation');
  const pageControl=control({signal:options.signal,generation:explicitGeneration?options.generation:state.control.generation,isCurrent:options.isCurrent});
  if(!Number.isSafeInteger(offset)||offset<0||!Number.isSafeInteger(count)||count<1)fail('invalid_page_range');
  if(!sameIdentity(expectedIdentity,state.identity))fail('snapshot_identity_mismatch');
  if(explicitGeneration&&!Object.is(pageControl.generation,state.control.generation))fail('stale_generation');
  // A new page callback cannot override the original query's cancellation or
  // generation guard and resurrect a result that is already stale.
  checkControl(state.control);checkControl(pageControl);
  const total=state.rows.length,start=Math.min(offset,total),end=start+Math.min(count,total-start);
  const rows=Object.freeze(state.rows.slice(start,end));
  checkControl(state.control);checkControl(pageControl);
  return Object.freeze({identity:state.identity,total,offset,nextOffset:end<total?end:null,rows});
}

module.exports=Object.freeze({bindQuerySnapshot,evaluateQuery,pageQuery});
