/* Internal canonical JSON wire primitives. Callers validate a fixed schema
 * before serialization. The cap bounds output bytes, not parser/engine heap.
 * No I/O, query logging, source selection or authentication is performed.
 */
'use strict';
const typed=Uint8Array.prototype;
const byteLength=Object.getOwnPropertyDescriptor(Object.getPrototypeOf(typed),'byteLength').get;
const backingBuffer=Object.getOwnPropertyDescriptor(Object.getPrototypeOf(typed),'buffer').get;
const arrayLength=Object.getOwnPropertyDescriptor(ArrayBuffer.prototype,'byteLength').get;
const setBytes=typed.set;
function createBoundedJson({fail,limit,invalidBytes,byteCount}){
function quotedBytes(value,remaining){
  let bytes=2;
  if(bytes>remaining)fail(limit);
  for(let i=0;i<value.length;i++){
    const c=value.charCodeAt(i);
    if(c===34||c===92||[8,9,10,12,13].includes(c))bytes+=2;
    else if(c<32)bytes+=6;
    else if(c>=0xd800&&c<=0xdbff){
      const next=value.charCodeAt(i+1);
      if(next>=0xdc00&&next<=0xdfff){bytes+=4;i++;}else bytes+=6;
    }else if(c>=0xdc00&&c<=0xdfff)bytes+=6;
    else bytes+=c<128?1:c<2048?2:3;
    if(bytes>remaining)fail(limit);
  }
  return bytes;
}
function serialize(value,maxBytes){
  // Each string is measured before JSON.stringify can allocate its escaped
  // form. All chunks share one cap including punctuation and the final LF.
  // This bounds wire output, not the engine/snapshot or process peak heap.
  const chunks=[];let used=0;
  const token=text=>{const size=text.length;if(size>maxBytes-used)fail(limit);used+=size;chunks.push(text);};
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
  if(encoded.byteLength!==used)fail(byteCount);
  return encoded;
}
function copyBytes(value,maxBytes){
  let length,view,backing;
  if(value instanceof Uint8Array){length=byteLength.call(value);backing=backingBuffer.call(value);view=value;}
  else if(value instanceof ArrayBuffer){length=arrayLength.call(value);backing=value;view=new Uint8Array(value);}
  else fail(invalidBytes);
  // Intrinsic brand validation also catches foreign-realm shared buffers.
  try{arrayLength.call(backing);}catch{fail(invalidBytes);}
  if(length<1||length>maxBytes)fail(limit);
  const bytes=new Uint8Array(length);setBytes.call(bytes,view);return bytes;
}
  return Object.freeze({serialize,copyBytes});
}
module.exports=Object.freeze({createBoundedJson});
