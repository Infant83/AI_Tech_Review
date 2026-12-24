/* Independent small literal wire fixtures; no production encoder or corpus. */
'use strict';
const {createHash}=require('node:crypto');
const FIELDS=Object.freeze(['id','scope','title','title_en','url','url_en','date','titles','topics','summary','summary_en','text','headings']);
const REVISION='a'.repeat(40),SECOND_REVISION='b'.repeat(40);
function record(id,scope,date,terms,overrides={}){
  return {id,scope,title:'제목 '+id,title_en:'Title '+id,url:'reviews/'+id+'/',url_en:'reviews/'+id+'/en/',date,
    titles:terms,topics:'',summary:'원문 '+id+' 😀 \ud800',summary_en:'Original '+id+' \udfff',text:terms,headings:'',...overrides};
}
function fixtureRows(){
  const rows=[
    record('r-a','reviews','2026-12-10','needle'),
    record('r-b','reviews','2026-12-10','needle'),
    record('l-a','lectures','2026-12-11','needle'),
    record('unsafe-http','books','2026-12-31','needle',{url:'http://books.example.test/unsafe',url_en:''}),
    record('unsafe-root','reviews','2026-12-30','needle',{url:'../../outside/',url_en:''}),
    record('book-good','books','2026-12-09','needle',{url:'https://books.example.test/good',url_en:''}),
    record('unicode','reviews','2026-12-12','needle 한영 😀',{title:'한영 😀 e\u0301 \ud800',summary:'한영 \udfff 😀',summary_en:'English \ud800'}),
    record('qml-en','lectures','2026-12-13','quantum machine learning'),
    record('qml-ko','reviews','2026-12-14','양자 머신 러닝'),
    record('mlff','books','2026-12-15','machine-learning force field',{url:'https://books.example.test/mlff'}),
    record('qec','briefings','2026-12-16','quantum error correction'),
    record('omega','reviews','2026-12-17','omega')
  ];
  for(let i=0;i<6;i++){
    const terms=i===4?'株式会社'.repeat(180):i===5?'株式会社'.repeat(45)+'別':'needle copper';
    rows.push(record('f-'+i,['reviews','lectures','briefings','books'][i%4],'2026-12-0'+(i+1),terms,i%4===3?{url:'https://books.example.test/f-'+i}:{}));
  }
  return rows;
}
function wireValue(rows=fixtureRows(),coverage='independent synthetic13field coverage 😀 \udfff'){
  return {version:3,coverage,fields:[...FIELDS],columns:FIELDS.map(field=>rows.map(row=>row[field]))};
}
function rawWire(rows=fixtureRows(),coverage){return Buffer.from(JSON.stringify(wireValue(rows,coverage))+'\n','utf8');}
function input(raw=rawWire(),revision=REVISION){const bytes=raw instanceof ArrayBuffer?new Uint8Array(raw):raw;return {revision,rawV3:raw,rawV3Sha256:createHash('sha256').update(bytes).digest('hex')};}
function utf16(value){return Array.from({length:value.length},(_,i)=>value.charCodeAt(i));}
function uiUrlValue(value){return (value||'').slice(0,180);}
function renderable(row,language='ko',root='https://example.test/AI_Tech_Review/'){
  const base=new URL(root),target=new URL(language==='en'&&row.url_en?row.url_en:row.url,base);
  return row.scope==='books'?target.protocol==='https:':target.origin===base.origin&&target.pathname.startsWith(base.pathname);
}
module.exports={FIELDS,REVISION,SECOND_REVISION,fixtureRows,wireValue,rawWire,input,utf16,uiUrlValue,renderable};
