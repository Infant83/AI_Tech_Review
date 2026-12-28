"""Assemble the offline shelf from individually registered, hash-pinned teaching kits."""
import argparse
from html import escape
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from independent_release import (HERE, ROOT, archive_files, checked, digest,
                                 make_zip, read, read_registry, write)
from dqe_directory import directory, topic_info
from dqe_lecture_queue import inspect_queue, LECTURE_BUNDLES, REVIEWED_STUDY_ARCHIVES


def shelf(lessons,lang):
    def t(ko,en):
        return en if lang=='en' else ko
    style=(ROOT/'daily_research_review/2026-12-28_dqe-lecture-wind/dist/index.html').read_text().split('<style>',1)[1].split('</style>',1)[0]
    title=t('DQE 독립 강의노트','DQE lecture notes')
    rows=[]
    for n,issue,entry in lessons:
        heading=escape(entry[t('title','title_en')])
        rows.append((issue,f"""<li id="lab-{n}">
          <h3><span>{n}</span><a href="{n}/index.html">{heading}</a></h3>
          {topic_info(issue,lang)}
          <div class="tools">
          <a href="{n}/tex/main.pdf">{t('강의 PDF','Korean PDF')}</a>
          <a href="{n}/resources.zip" download="DQE-{issue[0:10]}-{n}.zip">{t('이 강의만 받기','Download lesson')} ↓</a>
          <a href="{n}/index.html">{t('실습 미리보기','Preview')}</a>
          <a href="{n}/start.html">{t('실행 안내','Setup')}</a>
          <a href="{n}/exercise.pdf">{t('원문','Exercise')} · {issue[0:10]}</a></div></li>"""))
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · ATRL</title>
<style>{style}
.tools{{font-size:14px;line-height:1.45}}.tools a{{padding:.45rem 0}}
.dq-directory .tools a:nth-child(2){{font-weight:700;color:#00695c}}
.kicker{{margin-top:1.5rem}}.lede{{font-size:1rem;max-width:68ch}}h1{{max-width:22em}}
</style></head><body><nav class="lab-nav"><b>ATRL · LECTURE NOTES</b>
<a hreflang="{t('en','ko')}" href="{t('en.html','index.html')}">{t('English','한국어')}</a></nav>
<main><p class="kicker">DAILY QUANTUM EXERCISE &nbsp; / &nbsp; {len(rows)} {t('강','LESSONS')}</p>
<h1>{title}</h1><p class="lede">{t('학습 지도에서 질문을 고르면 해당 강의의 첫 도식이 열립니다. 산업별 목록에서는 문제를 풀고 회로를 고쳐 보세요. 각 ZIP 안에 원문, 강의 PDF와 TeX, 학생용과 해설용 Jupyter 노트북, Qmod가 있습니다. 압축을 풀고 start.html을 열면 실행 방법을 볼 수 있습니다.', 'Choose a question on the study map to open the lecture PDF. Each independent ZIP includes the original problem, lecture PDF, TeX source, two Jupyter notebooks and Qmod files. Open start.html after extraction. The notes and exercises are in Korean.')}</p>
<section id="dqe" aria-label="{t('강의 목차','Course directory')}">{directory(rows,lang)}</section>
</main><footer class="credits">Agentic Tech Review Letters · AEDAUT</footer></body></html>"""


def assemble(out):
    queue=inspect_queue(ROOT,LECTURE_BUNDLES,REVIEWED_STUDY_ARCHIVES)
    checked(not queue['errors'],queue['errors'])
    status={r['issue_id']: r['state'] for r in queue['issues']}
    lessons=[]
    names={'index.html','en.html'}
    for key,spec in sorted(read_registry().items(),key=lambda item:(item[0][:10],item[0])):
        checked(status[key]=='ready',key)
        num=f"{spec['number']:02}"
        rec=json.loads(read(HERE/'independent'/key/'record.json'))
        archive=read(ROOT/spec['source']/'resources.zip')
        checked(digest(archive)==rec['resources_sha256']==spec['resources_sha256'],key)
        allowed=archive_files(num,rec['checker']=='wind',rec['checker']=='notebook')
        with ZipFile(BytesIO(archive)) as z:
            checked(set(z.namelist())==allowed and len(z.namelist())==len(allowed),key)
            for member in sorted(allowed):
                write(out/num/member,z.read(member))
                names.add(num+'/'+member)
        write(out/num/'resources.zip',archive)
        names.add(num+'/resources.zip')
        entry=json.loads(read(ROOT/'archive/entries'/(spec['lecture_id']+'.json')))
        lessons.append((num,key,entry))
    for lang,name in [('ko','index.html'),('en','en.html')]:
        write(out/name,shelf(lessons,lang).encode('utf-8'))
    bundle=out.with_suffix('.zip')
    make_zip(out,names,bundle)
    with ZipFile(bundle) as z:
        checked(z.testzip() is None and len(z.namelist())==len(names),bundle)
    print(len(lessons),len(names),bundle.stat().st_size,digest(bundle.read_bytes()))


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',type=Path,default=ROOT/'output/DQE-Lectures')
    assemble(cli.parse_args().out)
