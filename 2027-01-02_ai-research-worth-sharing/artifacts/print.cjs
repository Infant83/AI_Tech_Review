// Playwright with a local Chrome installation and sharp. Run after build_review.py.
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url')
const {chromium}=require('playwright'), sharp=require('sharp')
const root=path.dirname(__dirname)
;(async()=>{
const chrome=await chromium.launch({channel:"chrome", headless:true})
try{
for(const lang of ["ko","en"]){
 const dir=path.join(root,"dist",lang==="en"?"en":"")
 const p=await chrome.newPage({viewport:{width:1040,height:980}})
 await p.route(/^https?:/, route=>route.abort())
 await p.emulateMedia({media:"print"})
 await p.goto(pathToFileURL(path.join(dir,"index.html")).href)
 const cover=await sharp(path.join(dir,"hero.webp")).jpeg({quality:86,mozjpeg:true}).toBuffer()
 const metrics=await p.evaluate(async b64=>{
   document.querySelector('.hero img').src='data:image/jpeg;base64,'+b64
   await Promise.all([...document.images].map(i=>i.decode()))
   const url=document.querySelector('[rel=canonical]').href
   for(const a of document.links)if(!a.getAttribute('href').startsWith('#'))a.href=new URL(a.getAttribute('href'),url).href
   document.querySelectorAll('details').forEach(e=>e.open=true)
   await document.fonts.ready
   return Array.from(document.querySelectorAll('.leaf')).map((s,i)=>{
     const end=s.classList.contains('end')
     const lim=256*96/25.4
     const hi=end?10.3:11.5
     for(let n=hi;n>=7.3;n-=.1){
       s.style.fontSize=n.toFixed(1)+'pt'
       if(s.offsetHeight<lim)break
     }
     if(s.offsetHeight>lim||parseFloat(s.style.fontSize)<(end?8.4:9.4))throw Error([i,s.style.fontSize,s.offsetHeight])
     return [i+1,s.style.fontSize,s.offsetHeight]
   })
 },cover.toString('base64'))
 console.log(lang,metrics)
 const color='color:#36535a;font-family:Arial,sans-serif;font-size:8px;display:flex;justify-content:space-between;width:100%;margin:0 17mm'
 await p.pdf({path:path.join(dir,'review_'+lang+'.pdf'),format:'A4',preferCSSPageSize:true,printBackground:true,displayHeaderFooter:true,headerTemplate:'<span></span>',footerTemplate:'<div style="'+color+'"><span>AGENTIC TECH REVIEW LETTERS &nbsp; / &nbsp; 2 JAN 2027</span><span>NEW YEAR ESSAY &nbsp; &nbsp; <span class="pageNumber"></span> / <span class="totalPages"></span></span></div>'})
 await p.close()
}
}finally{await chrome.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
