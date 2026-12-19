"""Print both complete local HTML articles to PDFs with configurable Playwright/Chrome.

Runtime and dependency locations are arguments or environment variables. Neither
the HTML nor PDF output contains host file paths, default browser print headers,
or browser-generated file URLs.
"""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

NODE_PROGRAM = r'''
import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';
const cfg=JSON.parse(process.env.REVIEW_PRINT_CONFIG);
const require=createRequire(path.join(cfg.modules,'_print.cjs'));
const {chromium}=require('playwright');
const browser=await chromium.launch({channel:'chrome',headless:true});
const pages=[];
try {
 for(const lang of cfg.languages){
  const dir=path.join(cfg.root,'dist',lang==='ko'?'':'en');
  const page=await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:1});
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  await page.goto(pathToFileURL(path.join(dir,'index.html')).href,{waitUntil:'load'});
  await page.evaluate(()=>document.fonts.ready);
  await page.evaluate(()=>{document.documentElement.style.scrollBehavior='auto'});
  await page.waitForFunction(()=>[...document.images].every(image=>image.complete&&image.naturalWidth>0));
  // Chromium otherwise expands the same WebP to a large lossless RGB stream
  // in both PDFs. Use full-resolution JPEG only while printing the cover.
  const cover=page.locator('figure.hero img');
  const source=await cover.getAttribute('src');
  if(source!=='hero.webp')throw Error('Unexpected cover source');
  const webp=fs.readFileSync(path.join(dir,source)).toString('base64');
  await cover.evaluate(async(img,bytes)=>{
    const bitmap=new Image();
    bitmap.src='data:image/webp;base64,'+bytes;
    await bitmap.decode();
    const canvas=document.createElement('canvas');
    canvas.width=bitmap.naturalWidth;
    canvas.height=bitmap.naturalHeight;
    canvas.getContext('2d').drawImage(bitmap,0,0);
    img.src=canvas.toDataURL('image/jpeg',0.96);
    await img.decode();
  },webp);
  const title=await page.title();
  const footer=`<div style="width:100%;margin:0 18mm;color:#66716f;font:8px Arial,sans-serif;border-top:1px solid #d9e1dc;padding-top:9px;display:flex;justify-content:space-between"><span>Agentic Tech Review Letters · 2026-10-21 · Rev. 2026-12-20</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>`;
  await page.pdf({path:path.join(dir,lang==='ko'?'review.pdf':'review-en.pdf'),format:'A4',preferCSSPageSize:true,printBackground:true,displayHeaderFooter:true,headerTemplate:'<span></span>',footerTemplate:footer,margin:{top:'18mm',bottom:'20mm',left:'18mm',right:'18mm'},tagged:true,outline:true});
  await cover.evaluate(async(img,src)=>{img.src=src;await img.decode();},source);
  await page.emulateMedia({media:'screen'});
  await page.screenshot({path:path.join(cfg.qa,`${lang}-desktop.png`),fullPage:false});
  for(const [index,figure] of (await page.locator('figure').all()).entries()) await figure.screenshot({path:path.join(cfg.qa,`${lang}-desktop-figure-${index+1}.png`)});
  await page.setViewportSize({width:390,height:844});
  await page.evaluate(()=>window.scrollTo({top:0,left:0,behavior:'instant'}));
  await page.screenshot({path:path.join(cfg.qa,`${lang}-mobile.png`),fullPage:false});
  for(const [index,figure] of (await page.locator('figure').all()).entries()) await figure.screenshot({path:path.join(cfg.qa,`${lang}-mobile-figure-${index+1}.png`)});
  const mobile=await page.evaluate(()=>({viewport:innerWidth,document:document.documentElement.scrollWidth,badImages:[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.getAttribute('src')),h1:document.querySelector('h1').innerText,headings:document.querySelectorAll('h2').length}));
  if(mobile.document>mobile.viewport+1)throw Error(`Mobile overflow for ${lang}: ${JSON.stringify(mobile)}`);
  if(mobile.badImages.length||errors.length)throw Error(`Browser errors: ${JSON.stringify({mobile,errors})}`);
  pages.push({language:lang,title,mobile,pdf:`dist/${lang==='ko'?'review.pdf':'en/review-en.pdf'}`});
  await page.close();
 }
} finally {await browser.close()}
fs.writeFileSync(path.join(cfg.qa,'browser-checks.json'),JSON.stringify(pages,null,2)+'\n');
for(const record of pages)console.log(JSON.stringify(record));
'''

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--node', default=os.getenv('REVIEW_NODE') or shutil.which('node'))
    parser.add_argument('--modules', default=os.getenv('CODEX_PRIMARY_RUNTIME_NODE_MODULES'))
    parser.add_argument('--language', choices=['ko','en'])
    parser.add_argument('--qa-dir', type=Path, default=ROOT / 'tmp' / 'pdfs')
    args = parser.parse_args()
    if not args.node or not args.modules:
        parser.error('Set --node and --modules, or REVIEW_NODE and CODEX_PRIMARY_RUNTIME_NODE_MODULES.')
    args.qa_dir.mkdir(parents=True, exist_ok=True)
    config = {'root':str(ROOT),'modules':str(Path(args.modules).resolve()),'qa':str(args.qa_dir.resolve()),'languages':[args.language] if args.language else ['ko','en']}
    env = {**os.environ, 'REVIEW_PRINT_CONFIG':json.dumps(config)}
    subprocess.run([args.node, '--input-type=module', '-e', NODE_PROGRAM], env=env, check=True)

if __name__ == '__main__':
    main()
