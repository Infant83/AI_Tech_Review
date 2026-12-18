/** Build a bilingual, self-contained public review with a strict asset allowlist. */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const artifacts=path.join(root,'artifacts');
const dependencyRoots=[process.env.REVIEW_NODE_MODULES,process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES,path.join(root,'node_modules'),path.join(process.cwd(),'node_modules')].filter(Boolean);
const localRequire=createRequire(import.meta.url);
function resolveDependency(spec){
  for(const directory of dependencyRoots){try{return createRequire(path.join(directory,'_build.cjs')).resolve(spec)}catch{}}
  try{return localRequire.resolve(spec)}catch{throw Error(`Missing ${spec}. Set REVIEW_NODE_MODULES and/or CODEX_PRIMARY_RUNTIME_NODE_MODULES to an installed dependency directory.`)}
}
const {marked}=await import(pathToFileURL(resolveDependency('marked')));
const requireModule=spec=>localRequire(resolveDependency(spec));
const {mathjax}=requireModule('mathjax-full/js/mathjax.js');
const {TeX}=requireModule('mathjax-full/js/input/tex.js');
const {SVG}=requireModule('mathjax-full/js/output/svg.js');
const {liteAdaptor}=requireModule('mathjax-full/js/adaptors/liteAdaptor.js');
const {RegisterHTMLHandler}=requireModule('mathjax-full/js/handlers/html.js');
const {AllPackages}=requireModule('mathjax-full/js/input/tex/AllPackages.js');
const adaptor=liteAdaptor();RegisterHTMLHandler(adaptor);
const mathDocument=mathjax.document('',{InputJax:new TeX({packages:AllPackages}),OutputJax:new SVG({fontCache:'local'})});
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const cutoff='2026-10-20';
const onlyLanguage=process.argv.find(a=>a.startsWith('--language='))?.split('=')[1];
if(onlyLanguage&&!['ko','en'].includes(onlyLanguage))throw Error('--language must be ko or en.');
const publicBase=(process.argv.find(a=>a.startsWith('--public-base='))?.split('=').slice(1).join('=')||'https://infant83.io/AI_Tech_Review/reviews/2026-10-20_quasi-riemann-ai-proof/').replace(/\/?$/,'/');
const descriptors={ko:'준리만가설이 소수 분포에 주는 오차 경계, AI 수학 연구의 작업 흐름과 수학적·형식적 검증의 조건을 원문에 근거해 검토한다.',en:'The prime-distribution bounds behind the quasi-Riemann hypothesis, AI mathematical workflows, and the conditions for mathematical and formal verification.'};
const titles={ko:'준리만가설과 AI 수학: 소수 분포의 경계와 증명의 검증',en:'The Quasi-Riemann Hypothesis and AI Mathematics: Prime Distributions and Proof Verification'};
const outputFiles=[];
// Embed openly licensed subsets so the public stylesheet has no sibling-font dependency.
let stylesheet=fs.readFileSync(path.join(artifacts,'review.css'),'utf8');
for(const weight of ['regular','bold']){
 const file=`review-${weight}.woff2`;
 const encoded=fs.readFileSync(path.join(artifacts,file)).toString('base64');
 stylesheet=stylesheet.replaceAll(`url('${file}')`,`url('data:font/woff2;base64,${encoded}')`);
}
stylesheet='/* '+fs.readFileSync(path.join(artifacts,'font-license.txt'),'utf8').replaceAll('*/','')+' */\n'+stylesheet;

function disclosure(ko){
 const metadata=JSON.parse(fs.readFileSync(path.join(artifacts,'ai-model-provenance-20261219.json'),'utf8'));
 const models=[...new Set(metadata.roles.map(role=>role.model_id+' ('+role.reasoning_effort+')'))].map(esc).join(', ');
 const rows=ko?[
  ['개정 이력','2026년 12월 19일 개정. 긴 원고와 단축 원고에서 11/12가 맡는 역할, 뫼비우스 함수의 정의와 소원소의 조건, 산술진행 오차의 적용 범위와 밀러 판정법에 쓰인 가정을 명확히 했다. 공개 코드와 설정을 대조했고 Lean 프로젝트 재빌드와 Comparator 재실행은 하지 않았다. 원 발행일과 근거 기준일은 2026년 10월 20일이다.'],
  ['개정 참여','OpenAI Codex · '+models+' · root 한영 편집, qr_science19 독립 과학 감수, qr_edit19 독립 문체 감수. 별도 사람 독자 평가는 없었다.'],
  ['책임 편집자','김현중'],['AI 보조','OpenAI Codex · 초판 모델 식별자 미보존'],
  ['에이전트와 역할','root: 1차 자료 종합·한국어 집필·개념 표지·과학 편집·게시 통합 및 공개 페이지 검증; academic_sources: 수학 원전 조사·정리와 수식 감수·증명 범위 및 Mathlib 극점 관례 확인; applications_sources: AI 연구 절차·응용 조사·영어 번역·설명 도표·독립 교육용 계산; review_format: 한영 수식·글꼴 조판·반응형 도표·HTML/PDF 제작 및 게시 출력 검사; publish_audit: 공개 메타데이터·링크·자산·작성 공개 정보 감사.'],
  ['입력과 산출물','공유 기사, 공개 원문·공식 자료 → 한영 기술 리뷰, 개념 표지, 설명용 도표·수식과 PDF.'],
  ['제작 요청 요약','공유 기사에서 출발해 준리만가설과 소수 분포의 관계를 설명하고 AI 수학의 연구 과정과 증명 검증 조건을 학술 자료로 보강한 기술 리뷰를 작성·공개.'],
  ['하네스','<a href="https://infant83.io/AI_Tech_Review/methods/">AI Tech Review Editorial Harness 2026.08</a>'],
  ['검증 범위','공개 1차 출처·서지·수학적 명제의 조건과 해석, 한영 수치·기호·도표 및 HTML/PDF 출력 대조. Lean 프로젝트 재빌드나 증명의 독립 검증은 수행하지 않았다.'],
  ['사람 검토 수준','주제·작성·공개 게시 요청 확인; 문장 단위 사람 승인 없음.'],['근거 기준일',cutoff]
 ]:[
  ['Revision','Revised 19 December 2026. We clarified the role of 11/12 in each manuscript, the definition of the Möbius function, the choice of prime elements, the scope of the error bound for arithmetic progressions and the assumption in Miller’s analysis. We inspected code and settings without rebuilding the Lean project or running Comparator. Publication date and evidence cutoff remain 20 October 2026.'],
  ['Revision team','OpenAI Codex · '+models+' · root edited both languages. qr_science19 and qr_edit19 independently reviewed the science and prose. No human reader study was conducted.'],
  ['Responsible editor','Hyun-Jung Kim'],['AI assistance','OpenAI Codex; original model identifier not retained.'],
  ['Agents and roles','root: primary-source synthesis, Korean writing, conceptual cover, scientific editing, publication integration and live verification; academic_sources: mathematical source research, theorem and formula audit, proof-scope and Mathlib pole-semantics checking; applications_sources: AI-workflow and applications research, English translation, original figures and independent teaching calculations; review_format: bilingual equation/font typesetting, responsive figures, full HTML/PDF production and publication-output checks; publish_audit: publication metadata, link, asset and disclosure audit.'],
  ['Inputs and outputs','Shared article and public original/official sources → bilingual review, conceptual cover, explanatory figures/equations and PDFs.'],
  ['Production request','Explain the relationship between the quasi-Riemann hypothesis and prime distributions, and produce a public technical review of AI mathematical research and proof verification using scholarly sources.'],
  ['Harness','<a href="https://infant83.io/AI_Tech_Review/methods/">AI Tech Review Editorial Harness 2026.08</a>'],
  ['Verification scope','Public primary sources, bibliographic records, hypotheses and interpretation boundaries; bilingual values, symbols, figures and HTML/PDF output. The Lean project was not independently rebuilt and the proof was not independently verified.'],
  ['Human review','Topic, writing and public posting explicitly requested; no line-by-line human approval.'],['Evidence cutoff',cutoff]
 ];
 return `<!-- AI Tech Review Authoring Disclosure --><section class="authoring-disclosure" id="authoring-disclosure" aria-labelledby="disclosure-heading"><h2 id="disclosure-heading">${ko?'작성·검증 정보':'How this review was made'}</h2><dl>${rows.map(([a,b])=>`<div><dt>${a}</dt><dd>${b}</dd></div>`).join('')}</dl><p>${ko?'원문의 보고 내용, 리뷰의 설명용 재구성과 해석을 구분한다. 표지는 AI로 만든 개념 그림이며 수학적 증거가 아니다.':'Reported claims, teaching reconstructions and review interpretations are distinguished. The AI-generated cover is conceptual and is not mathematical evidence.'}</p></section><!-- End AI Tech Review Authoring Disclosure -->`;
}

// MathJax numbers glyph IDs by render order. Each external SVG has its own
// namespace, so keep the existing file when only this counter has changed.
function writeEquation(file,svg){
 const normalize=s=>s.replace(/MJX-\d+-/g,'MJX-');
 if(fs.existsSync(file)&&normalize(fs.readFileSync(file,'utf8'))===normalize(svg))return;
 fs.writeFileSync(file,svg);
}

function mathImage(tex,display){
 const id=crypto.createHash('sha256').update((display?'display:':'inline:')+tex).digest('hex').slice(0,14);
 const filename=`math_${id}.svg`;
 const rendered=adaptor.outerHTML(mathDocument.convert(tex,{display,em:16,ex:8,containerWidth:760}));
 const svg=rendered.match(/<svg[\s\S]*<\/svg>/)?.[0];
 if(!svg||/data-mjx-error|merror/.test(svg))throw Error(`Math typesetting failed: ${tex}`);
 const clean=svg.replace(/<title>[\s\S]*?<\/title>/,'');
 writeEquation(path.join(artifacts,filename),clean);
 const width=svg.match(/\bwidth="([\d.]+)ex"/)?.[1]||'1';
 const height=svg.match(/\bheight="([\d.]+)ex"/)?.[1]||'1';
 const valign=svg.match(/vertical-align:\s*([^;" ]+)/)?.[1]||'0';
 return {filename,html:display?`<div class="math-block"><img src="${filename}" alt="${esc(tex)}" style="width:${width}ex;height:auto"></div>`:`<img class="math-inline" src="${filename}" alt="${esc(tex)}" style="width:${width}ex;height:${height}ex;vertical-align:${valign}">`};
}

for(const lang of onlyLanguage?[onlyLanguage]:['ko','en']){
 const ko=lang==='ko';
 const source=fs.readFileSync(path.join(root,'reports',`review_${lang}.md`),'utf8');
 const title=source.match(/^#\s+(.+)$/m)?.[1]?.trim()||titles[lang];
 const description=(source.match(/<p class=["']dek["']>([\s\S]*?)<\/p>/)?.[1]||descriptors[lang]).replace(/<[^>]*>/g,'').trim();
 const math=[];
 const safe=source.replace(/\$\$([\s\S]*?)\$\$|\\\(([\s\S]*?)\\\)/g,(_,a,b)=>{
  const result=mathImage((a||b).trim(),a!==undefined);math.push(result);
  return a!==undefined?`\n\nMATHBLOCK${math.length-1}END\n\n`:`MATHINLINE${math.length-1}END`;
 });
 let body=marked.parse(safe,{gfm:true});
 if(publicBase){
  const links={'en/index.html':publicBase+'en/','en/review_en.pdf':publicBase+'en/review_en.pdf','../index.html':publicBase,'../review_ko.pdf':publicBase+'review_ko.pdf'};
  body=body.replace(/href="([^"]+)"/g,(match,href)=>links[href]?`href="${links[href]}"`:match);
 }
 body=body.replace(/<p>MATHBLOCK(\d+)END<\/p>/g,(_,i)=>math[+i].html).replace(/MATHINLINE(\d+)END/g,(_,i)=>math[+i].html);
 body=body.replace(/<img\b[^>]*\bsrc="((?:zero_regions|prime_error|proof_path)_(?:ko|en)\.svg)"[^>]*>/g,(tag,filename)=>{
  const mobile=filename.replace(/_(ko|en)\.svg$/,'_mobile_$1.svg');
  return tag.replace('<img ','<img class="figure-desktop" ')+tag.replace(filename,mobile).replace('<img ','<img class="figure-mobile" ');
 });
 // A single ordered bibliography supplies targets for body and caption citations.
 const firstUse=new Set();
 body=body.replace(/\[(\d+(?:,\d+)*)\]/g,(_,numbers)=>{
  const anchors=numbers.split(',').map(n=>{
   firstUse.add(n);
   return '<a href="#ref-'+n+'">'+n+'</a>';
  });
  return '<span class="citation">['+anchors.join(', ')+']</span>';
 });
 let count=0;const toc=[];
 body=body.replace(/<h2(?:\s[^>]*)?>(.*?)<\/h2>/g,(_,text)=>{const id=`section-${++count}`;toc.push(`<li><a href="#${id}">${text}</a></li>`);return `<h2 id="${id}">${text}</h2>`});
 body=body.replaceAll('<table>',`<div class="table-scroll" role="region" tabindex="0" aria-label="${ko?'비교와 응용 표':'Comparison and applications table'}"><table>`).replaceAll('</table>','</table></div>');
 const editor=`<p class="byline-disclosure">${ko?'책임 편집: 김현중 · AI 보조 작성: Codex · 근거 기준일: 2026년 10월 20일':'Responsible editor: Hyun-Jung Kim · AI assistance: Codex · Evidence cutoff: 20 October 2026'} · <a href="#authoring-disclosure">${ko?'작성·검증 범위':'Production and verification'}</a></p>`;
 const heroEnd=body.indexOf('</figure>');
 const tocHTML=`<details class="toc"><summary>${ko?'내용 살펴보기':'Contents'}</summary><ol>${toc.join('')}</ol></details>`;
 if(heroEnd>=0){
  const heroStart=body.lastIndexOf('<figure',heroEnd);
  body=body.slice(0,heroStart)+editor+body.slice(heroStart,heroEnd+9)+tocHTML+body.slice(heroEnd+9);
 }else{body=body.replace(/<\/h1>/,'</h1>'+editor+tocHTML)}
 body=body.replace(/(<h2[^>]*>(?:참고문헌[^<]*|References[^<]*)<\/h2>)([\s\S]*?)(?=<h2|$)/,(_,heading,content)=>heading+`<div class="references">${content}</div>`);
 let refCount=0;
 body=body.replace(/<div class="references">[\s\S]*?<\/div>/,part=>
  part.replace(/<li>/g,()=>'<li id="ref-'+(++refCount)+'">'));
 if(!refCount||firstUse.size!==refCount||[...firstUse].some((n,i)=>Number(n)!==i+1))
  throw Error('Citation order does not match the bibliography in '+lang);
 const dir=path.join(root,'dist',ko?'':'en');fs.mkdirSync(dir,{recursive:true});
 const other=publicBase?publicBase+(ko?'en/':''):(ko?'en/index.html':'../index.html');
 const url=publicBase?publicBase+(ko?'':'en/'):'';
 const metadata=publicBase?`<link rel="canonical" href="${esc(url)}"><link rel="alternate" hreflang="ko" href="${esc(publicBase)}"><link rel="alternate" hreflang="en" href="${esc(publicBase)}en/"><link rel="alternate" hreflang="x-default" href="${esc(publicBase)}"><meta property="og:url" content="${esc(url)}"><meta property="og:image" content="${esc(publicBase)}hero-v2.webp">`:'';
 const localBadge=publicBase?'':`<span class="local-status">${ko?'로컬 검토본':'Local review copy'}</span>`;
 const html=`<!doctype html>
<html lang="${lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(title)}</title><meta name="description" content="${esc(description)}"><meta name="author" content="${ko?'김현중':'Hyun-Jung Kim'}"><meta property="og:title" content="${esc(title)}"><meta property="og:description" content="${esc(description)}"><meta property="og:type" content="article"><meta name="twitter:card" content="summary_large_image">${metadata}<link rel="stylesheet" href="review.css"></head><body>
<header><a class="brand" href="https://infant83.io/AI_Tech_Review/">AGENTIC TECH REVIEW LETTERS</a><div class="topline-actions">${localBadge}<nav class="language-switcher" aria-label="${ko?'언어 선택':'Language'}"><span class="language-current" aria-current="page" lang="${lang}">${ko?'한국어':'English'}</span><a href="${other}" lang="${ko?'en':'ko'}" hreflang="${ko?'en':'ko'}">${ko?'English':'한국어'}</a></nav><a class="download" href="review_${lang}.pdf">PDF ↓</a></div></header>
<main class="paper"><div class="issue-meta"><span>RESEARCH LETTER</span><span>2026.10.20</span><span>${ko?'수학 · AI 연구 · 증명 검증':'MATHEMATICS · AI RESEARCH · PROOF VERIFICATION'}</span></div><article>${body}${disclosure(ko)}</article><div class="downloads"><a href="review_${lang}.pdf">${ko?'한국어 PDF 내려받기':'Download English PDF'}</a><a href="${other}">${ko?'English version':'한국어판'}</a></div><footer class="footer">Agentic Tech Review Letters · ${cutoff}<br>${ko?'소수 분포의 수학과 AI 증명 검증을 연결하는 해설.':'Prime-distribution mathematics and the verification of AI-assisted proofs.'}</footer></main></body></html>\n`;
 fs.writeFileSync(path.join(dir,'index.html'),html.split('\n').map(line=>line.trimEnd()).join('\n'));
 fs.writeFileSync(path.join(dir,'review.css'),stylesheet);
 const allowedFigures=new Set(['hero-v2.webp',`zero_regions_${lang}.svg`,`prime_error_${lang}.svg`,`proof_path_${lang}.svg`,`zero_regions_mobile_${lang}.svg`,`prime_error_mobile_${lang}.svg`,`proof_path_mobile_${lang}.svg`]);
 const assetNames=new Set(math.map(x=>x.filename));
 for(const match of html.matchAll(/\bsrc="([^"#]+)"/g)){
  if(!/^(?:https?:|data:|\/)/.test(match[1])){
   if(!allowedFigures.has(match[1])&&!/^math_[0-9a-f]+\.svg$/.test(match[1]))throw Error(`Asset is outside the explicit figure allowlist: ${match[1]}`);
   assetNames.add(match[1]);
  }
 }
 for(const filename of assetNames){
  if(path.basename(filename)!==filename)throw Error(`Only flat local assets are allowed: ${filename}`);
  const asset=path.join(artifacts,filename);if(!fs.existsSync(asset))throw Error(`Missing asset: ${filename}`);
  if(filename.startsWith('math_'))writeEquation(path.join(dir,filename),fs.readFileSync(asset,'utf8'));
  else fs.copyFileSync(asset,path.join(dir,filename));
 }
 for(const filename of fs.readdirSync(dir)){
  if(fs.statSync(path.join(dir,filename)).isFile()&&!assetNames.has(filename)&&!new Set(['index.html','review.css',`review_${lang}.pdf`]).has(filename))fs.unlinkSync(path.join(dir,filename));
 }
 outputFiles.push({language:lang,sections:count,equations:math.length,assets:assetNames.size,file:path.relative(root,path.join(dir,'index.html'))});
}
for(const result of outputFiles)console.log(JSON.stringify(result));
