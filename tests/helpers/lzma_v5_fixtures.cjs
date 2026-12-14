/* Independent stdlib fixture compression; no runtime/browser dependency. */
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),zlib=require('node:zlib');
const {spawnSync}=require('node:child_process');
const root=path.resolve(__dirname,'../..');
const frozen=fs.readFileSync(path.join(root,'publication/search-compatibility/v4-7313d707.json'));
const sha=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
if(sha(frozen)!=='14beda214acda2b56909d9e62f3f73c267768bc7bd4d894652d16839e2ef2294')throw Error('Frozen v4 fixture pin');
const current=zlib.gunzipSync(Buffer.from(JSON.parse(frozen).data,'base64'));
if(sha(current)!=='d44bf370e415f44d6e7082efc1cb6e29c4523535491581ed7027838522a47423')throw Error('Exact v3 fixture pin');
const all=Buffer.from(Array.from({length:256},(_,i)=>i));
const pattern=Buffer.concat([all,Buffer.from('\0dictionary-wrap\0'),Buffer.from('한영😀𝄞')]);
const repeated=size=>Buffer.concat(Array.from({length:Math.ceil(size/pattern.length)},()=>pattern)).subarray(0,size);
const raw={
 'current-v3':current,
 'all-bytes-nul-astral':Buffer.concat([Buffer.concat(Array(8).fill(all)),Buffer.from([0,0,65,0]),Buffer.from('한영 😀 𝄞 𐀀')]),
 'invalid-overlong-utf8':Buffer.concat([Buffer.from('UTF8-invalid:'),Buffer.from([0x80,0xbf,0xc0,0x80,0xc1,0xbf,0xe0,0x80,0x80,0xed,0xa0,0x80,0xf0,0x80,0x80,0x80,0xf4,0x90,0x80,0x80,0xf5,0x80,0x80,0x80,0xfe,0xff,0]),Buffer.from('end')]),
 'dictionary-rollover':repeated(1048576+32768),'tiny-ascii':Buffer.from('ATRL\n'),'one-byte':Buffer.from('A'),'exact-raw-cap':repeated(2097152)
};
const newer=JSON.parse(current);newer.columns.forEach((column,index)=>column.push(index===0?'new-publication':Array.isArray(column.at(-1))?[...column.at(-1)]:column.at(-1)));raw['newer-v3']=Buffer.from(JSON.stringify(newer)+'\n');
const python=String.raw`
import base64,hashlib,json,lzma,sys
from scripts.site_search_wire import decode_wire_v3
from scripts.site_search_gzip import canonical_json
from scripts.site_search_lzma import encode_lzma_transport
values=json.load(sys.stdin);out=[]
for name,encoded in values.items():
 raw=base64.b64decode(encoded,validate=True)
 if name=='current-v3':
  envelope=json.loads(encode_lzma_transport(raw))
 else:
  packed=bytearray(lzma.compress(raw,format=lzma.FORMAT_ALONE,filters=[{'id':lzma.FILTER_LZMA1,'preset':6,'dict_size':1048576,'lc':3,'lp':0,'pb':2}]))
  packed[5:13]=len(raw).to_bytes(8,'little');packed=bytes(packed)
  envelope={'version':5,'encoding':'lzma-alone-base64','bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'compressedBytes':len(packed),'compressedSha256':hashlib.sha256(packed).hexdigest(),'data':base64.b64encode(packed).decode('ascii')}
 out.append({'name':name,'envelope':envelope})
print(json.dumps({'fixtures':out,'canonical':decode_wire_v3(json.loads(base64.b64decode(values['current-v3'])) )},ensure_ascii=True,separators=(',',':')))
`;
const result=spawnSync(process.env.ATRL_TEST_PYTHON||'python3',['-c',python],{cwd:root,input:JSON.stringify(Object.fromEntries(Object.entries(raw).map(([name,bytes])=>[name,bytes.toString('base64')]))),encoding:'utf8',maxBuffer:8*1024*1024,timeout:10000});
if(result.error||result.status!==0)throw Error('Bounded stdlib fixture generation failed: '+String(result.error||result.stderr).slice(0,1200));
const generated=JSON.parse(result.stdout),fixtures=generated.fixtures.map(({name,envelope})=>({name,raw:raw[name],compressed:new Uint8Array(Buffer.from(envelope.data,'base64')),envelope}));
module.exports={fixtures,canonical:generated.canonical,fields:['id','scope','title','title_en','url','url_en','date','titles','topics','summary','summary_en','text','headings']};
