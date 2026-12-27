'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const wire=require('../scripts/search_query_request_transport.cjs');
const SOURCE=Object.freeze({revision:'d'.repeat(40),rawV3Sha256:'a'.repeat(64)}),REQUEST='b'.repeat(64);
const options=(rawQuery='copper',extra={})=>({rawQuery,scope:'all',offset:0,count:10,...extra});
const encode=(value=options(),cap=wire.MAX_REQUEST_BYTES)=>wire.encodeQueryRequest(value,SOURCE,REQUEST,cap);
const decode=(bytes,cap=wire.MAX_REQUEST_BYTES)=>wire.decodeQueryRequest(bytes,SOURCE,REQUEST,cap);
const code=wanted=>error=>error?.name==='QueryRequestTransportError'&&error.code===wanted&&error.message===wanted;
const canonical=value=>Buffer.from(JSON.stringify(value)+'\n');
const units=value=>Array.from({length:value.length},(_,i)=>value.charCodeAt(i));

test('request wire retains raw strings and explicit page range without normalization, UI crop or fallback',()=>{
  for(const rawQuery of ['', '  COPPER  ', '㌖'.repeat(91), ' '.repeat(181)+'copper', '한글e\u0301😀\ud800x\udfff\u0000\n\\"\u2028\u2029']){
    for(const scope of ['all','reviews','REVIEWS','unknown','', ' scope\ud800']){
      const expected=options(rawQuery,{scope,offset:Number.MAX_SAFE_INTEGER,count:Number.MAX_SAFE_INTEGER}),bytes=encode(expected),body=decode(bytes);
      assert.equal(Buffer.from(bytes).toString(),JSON.stringify({version:1,source:SOURCE,request:REQUEST,...expected})+'\n');
      assert.deepEqual(Object.keys(body),['version','source','request','rawQuery','scope','offset','count']);
      assert.deepEqual(units(body.rawQuery),units(rawQuery));assert.deepEqual(units(body.scope),units(scope));
      assert.equal(body.offset,expected.offset);assert.equal(body.count,expected.count);
      assert.ok(Object.isFrozen(body)&&Object.isFrozen(body.source));
    }
  }
  assert.deepEqual(decode(encode({count:1,offset:0,scope:'all',rawQuery:'copper'})),decode(encode(options('copper',{count:1}))));
  const body=decode(encode(options('copper',{offset:-0})));assert.ok(Object.is(body.offset,-0));
  assert.match(Buffer.from(encode(options('',{offset:-0}))).toString(),/"offset":-0/);
});

test('request cap measures escaped UTF8, punctuation and LF, refuses oversize without trimming or mutation',()=>{
  const value=options('\ud800😀é'.repeat(30)),bytes=encode(value);
  assert.deepEqual(encode(value,bytes.length),bytes);
  assert.throws(()=>encode(value,bytes.length-1),code('request_transport_limit'));
  assert.throws(()=>decode(bytes,bytes.length-1),code('request_transport_limit'));
  const empty=encode(options('')).length,exact=options('x'.repeat(wire.MAX_REQUEST_BYTES-empty));
  assert.equal(encode(exact).length,4096);
  const oversized=options(exact.rawQuery+'x');assert.throws(()=>encode(oversized),code('request_transport_limit'));
  assert.equal(oversized.rawQuery.length,exact.rawQuery.length+1);
  assert.throws(()=>encode(options('\ud800'.repeat(700))),code('request_transport_limit'));
  for(const cap of [0,-1,1.2,4097,Infinity,'100',null])assert.throws(()=>encode(value,cap),code('invalid_request_byte_limit'));
});

test('expected source and opaque request must match; neither silently selects a new source',()=>{
  const bytes=encode(),other={...SOURCE,revision:'e'.repeat(40)};
  assert.throws(()=>wire.decodeQueryRequest(bytes,other,REQUEST),code('request_source_mismatch'));
  assert.throws(()=>wire.decodeQueryRequest(bytes,SOURCE,'f'.repeat(64)),code('request_identity_mismatch'));
  for(const source of [{...SOURCE,extra:true},{rawV3Sha256:SOURCE.rawV3Sha256,revision:SOURCE.revision},{...SOURCE,revision:'../source'},{...SOURCE,rawV3Sha256:'A'.repeat(64)}]){
    assert.throws(()=>wire.encodeQueryRequest(options(),source,REQUEST),code('invalid_request_source'));
  }
  for(const id of ['', 'query text', 'B'.repeat(64),0,null])assert.throws(()=>wire.decodeQueryRequest(bytes,SOURCE,id),code('invalid_request_identity'));
});

test('encoder requires explicit typed options and safe ranges, does not coerce Core inputs',()=>{
  for(const value of [undefined,null,[],{rawQuery:'x',scope:'all',offset:0},{...options(),generation:1}])assert.throws(()=>wire.encodeQueryRequest(value,SOURCE,REQUEST),code('invalid_request_options'));
  const hidden=options(),symbol=options();Object.defineProperty(hidden,'extra',{value:true});symbol[Symbol('extra')]=true;
  for(const value of [hidden,symbol])assert.throws(()=>encode(value),code('invalid_request_options'));
  for(const change of [{rawQuery:null},{rawQuery:123},{rawQuery:new String('x')},{scope:undefined},{scope:[]}])assert.throws(()=>encode({...options(),...change}),code('invalid_request_query'));
  for(const change of [{offset:-1},{offset:0.5},{offset:Infinity},{offset:'0'},{offset:2**53},{count:0},{count:-0},{count:-1},{count:1.5},{count:NaN},{count:'1'}])assert.throws(()=>encode({...options(),...change}),code('invalid_request_range'));
});

test('receiver rejects schema extensions, reordered/duplicate keys, altered version and numeric spellings',()=>{
  const bytes=encode(),text=Buffer.from(bytes).toString(),body=JSON.parse(text);
  for(const value of [{...body,extra:1},{...body,version:2},{...body,rawQuery:9},{...body,count:0},{source:body.source,version:1,...Object.fromEntries(Object.entries(body).slice(2))}]){
    assert.throws(()=>decode(canonical(value)),error=>error.name==='QueryRequestTransportError');
  }
  for(const value of [text.replace('"version":1','"version":1,"version":1'),text.replace('"count":10','"count":1e1'),text.replace('"rawQuery"','"\\u0072awQuery"'),text.trimEnd(),text+' ',text.replace('copper','copp\\u0065r')])assert.throws(()=>decode(Buffer.from(value)),code('noncanonical_request_transport'));
  const duplicateAltered=text.replace('"rawQuery":"copper"','"rawQuery":"original","rawQuery":"copper"');
  assert.throws(()=>decode(Buffer.from(duplicateAltered)),code('noncanonical_request_transport'));
});

test('receiver rejects malformed UTF8, BOM, truncated or trailing JSON using fixed error codes',()=>{
  const bytes=encode();
  assert.throws(()=>decode(Uint8Array.from([0xc0,0xaf])),code('request_transport_utf8'));
  for(const value of [bytes.subarray(0,bytes.length-2),Buffer.concat([Buffer.from([0xef,0xbb,0xbf]),bytes]),Buffer.concat([bytes,Buffer.from('{}')])])assert.throws(()=>decode(value),code('request_transport_json'));
});

test('receiver owns bounded nonshared bytes, handles views and rejects spoofed length/shared backing',()=>{
  const bytes=encode(),surrounded=Buffer.concat([Buffer.from('prefix'),bytes,Buffer.from('suffix')]);
  const body=decode(surrounded.subarray(6,6+bytes.length));surrounded.fill(0);assert.equal(body.rawQuery,'copper');
  assert.throws(()=>{body.rawQuery='changed';},TypeError);
  const ab=bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);assert.equal(decode(ab).rawQuery,'copper');
  const huge=new Uint8Array(4097);Object.defineProperty(huge,'byteLength',{value:1});assert.throws(()=>decode(huge),code('request_transport_limit'));
  for(const input of ['bytes',new Uint8Array(new SharedArrayBuffer(5)),new Uint8Array(require('node:vm').runInNewContext('new SharedArrayBuffer(5)'))])assert.throws(()=>decode(input),code('invalid_request_bytes'));
  assert.throws(()=>decode(new Uint8Array(0)),code('request_transport_limit'));
});
