"""Convert the frozen first course into independent editions. Never edits the collected book."""
from __future__ import annotations

import argparse
from pathlib import Path
import json
import re

from course import get, root, here, wind
from independent_release import (archive_files, checked, digest, encoded, make_zip,
                                 read, read_registry, register, write)
from university_web import MARKDOWN, page
from intro_web import image, orientation_html
from orientation import lesson


def instructions(u, sdk, source):
    a=lesson(u)
    setup=source[source.index('## JupyterLab 열기'):source.index('두 번째부터는')]
    code='wind_reference.py' if u.i==24 else 'check.py'
    return f"""# {u.num}강　{u.title}

원호 {u.date} · Classiq SDK {sdk} · Python 3.12

## {a['area'][0]} · {a['app'][0]}

{a['background']}

- [강의노트 첫 그림](tex/main.pdf#page=1)을 보면서 생각해 보자. {a['bridge']}
- [강의 문제](tex/main.pdf#page=2)에 예상과 근거를 적고 [손풀이](tex/main.pdf#page=3)와 대조한다. [원호 PDF](exercise.pdf)는 1쪽에 문제, 2쪽부터 해설이 있다.
- [Qmod 실습](tex/main.pdf#page={5 if u.i==24 else 4})에서 검산할 범위를 확인한다. {a['scope']}
- [학생 실습 미리보기](index.html)에서 그림과 실행 결과를 살펴볼 수 있다. 값을 바꾸려면 아래 순서로 JupyterLab을 열고 **{u.num}-lab.ipynb**를 실행한다.
- 고친 결과를 기록하고 **{u.num}-solution.ipynb** 또는 [풀이 미리보기](solution.html)에서 풀이와 응용 한계를 대조한다.

{setup}
## 회전각을 고치는 실습

메뉴에서 Run → Run All Cells를 선택한다. 처음에는 ´my_z = None´을 유지한다. 어느 행의 기여분이 빠졌는지 찾은 뒤 ´None´을 0과 1 사이의 조건부확률 식으로 바꾸고 해당 셀부터 끝까지 다시 실행한다. 밝은 막대는 행을 고를 확률, 진한 막대는 그 행과 플래그 1이 함께 나타날 확률이다. 입력한 조건이 현장의 결정에 미치는 영향을 원래 단위로 설명해 보자.

´{u.num}-lab.qmod´와 ´{u.num}-solution.qmod´는 학생용과 해설용 파일에서 내보낸 소스다. 노트북에서 수정한 모델은 ´native´에 저장된다. Qmod를 직접 편집하려면 시작 파일을 ´my.qmod´로 복사하고 해당 행의 RY 각도를 라디안으로 바꾼다. 다음 명령은 이 강의의 입력과 숫자 회전각만 점검한다.

    python3 {code} my.qmod --check --shots 4096 --seed 28

노트북의 시작 시드는 29다. 같은 표본을 비교하려면 측정 횟수와 시드를 함께 맞춘다. 이 과정은 SDK로 모델을 만들고 Python에서 모의 표본을 뽑는다. 원격 합성과 실제 QPU 측정은 포함하지 않는다.

## {a['pair']}강과 연결하기

{a['transfer'][0]} 이 강의는 독립적으로 풀 수 있다. 두 사례를 비교할 때는 각자 바꾸는 입력과 비교하는 양의 단위를 표로 적어 보자.

## 강의자료 편집

´tex´ 폴더에서 ´xelatex -no-shell-escape -halt-on-error main.tex´를 두 번 실행한다. TeX Live, ko.TeX, zref 및 TikZ가 필요하다. 원본과 다른 글꼴을 사용하면 쪽 나눔과 그림을 확인한다.

## English guide

{a['background_en']}

Read the introductory diagram on page 1 and the problem on page 2 of the Korean notes. The solution starts on page 3. In the extracted folder, install the pinned dependencies using the commands above and open ´{u.num}-lab.ipynb´. Run all cells once, replace ´None´ with the missing conditional probability, then run from that cell to the end. Compare with ´{u.num}-solution.ipynb´ after recording your reasoning. The local numerical check uses the controlled rotations in this exercise only.
""".replace('´',chr(96))


def article(u, text, en, sdk, art):
    # Keep each established guide, alternate URL, exercise link and interactive solution.
    text=re.sub(r'<!-- dqe-kit -->.*?<!-- /dqe-kit -->\n?', '', text, flags=re.S)
    text=re.sub(r'<!-- dqe-origin -->.*?<!-- /dqe-origin -->\n?', '', text, flags=re.S)
    text=text.replace('PDF · 4쪽','PDF · 5쪽').replace('PDF · 7쪽','PDF · 8쪽')
    text=text.replace('PDF · 4 pages','PDF · 5 pages').replace('PDF · 7 pages','PDF · 8 pages')
    text=text.replace('강의 6쪽의 시간표','강의 7쪽의 시간표').replace('timeline on p. 6','timeline on p. 7')
    if en:
        where=('The Korean notes open with a diagram on p. 1. Try the problem on p. 2 before reading the solution on p. 3. '
               +('Edit the code on p. 5 and record estimates on p. 6.' if u.i==24 else 'Use pp. 4–5 for the lab and its solution.')
               +' The original exercise starts on p. 1 with solutions from p. 2.')
    else:
        where=('강의 1쪽 도식을 살펴보고 2쪽 문제를 푼 뒤 3쪽부터 풀이를 대조하세요. '
               +('5쪽 코드를 고치고 6쪽에 결과를 적습니다.' if u.i==24 else '4쪽 코드를 고치고 5쪽에서 검산합니다.')
               +' 원호는 1쪽에 문제, 2쪽부터 해설이 있습니다.')
    text=re.sub(r'<p class="note">((?:35|45)(?:분 수업| minutes) · )[^<]*</p>',
                lambda m:'<p class="note">'+m[1]+where+'</p>',text,count=1)
    checked(where in text, u.num+' navigation')
    text=text.replace('wind_starter.qmod',f'{u.num}-lab.qmod').replace('starter.qmod',f'{u.num}-lab.qmod')
    text=text.replace('Classiq Qmod ZIP ↓','Jupyter · Qmod · TeX ZIP ↓')
    text=text.replace('SDK 1.42.0','SDK '+sdk)
    text=text.replace('my_wind.qmod','my.qmod')
    if u.i==10 and en and '82 − 2√50' not in text:
        text=text.replace('Copy 10-lab.qmod', 'Compute the lower bound from (82 − 2√50) meV and retain full precision until the final display. Copy 10-lab.qmod')
    if u.i==10 and not en:
        text=re.sub(r'<p>0부터 센 행 1에 회전각 0이 입력됐다\..*?</p>',f'<p>{u.labtask}</p>',text)
    if en:
        intro=(f"Unzip the materials and open <code>start.html</code>. Run <code>{u.num}-lab.ipynb</code> "
               f"in JupyterLab before checking <code>{u.num}-solution.ipynb</code>. The notes, notebook text and plots are in Korean.")
    else:
        intro=(f"압축을 풀고 <code>start.html</code>에서 실행 방법을 확인하세요. "
               f"<code>{u.num}-lab.ipynb</code>에서 회전각을 고친 다음 "
               f"<code>{u.num}-solution.ipynb</code>와 비교해 보세요. 설치 전에는 <code>index.html</code>에서 그림과 실행 결과를 볼 수 있습니다.")
    marker='<p class="note">'
    checked(marker in text,u.num)
    return text.replace(marker,orientation_html(u,en,art)+'\n'+f'<!-- dqe-kit --><p class="note">{intro}</p><!-- /dqe-kit -->\n'+marker,1)


def make_lesson(u, book, out, stage, proof, replay):
    folder=out/u.num
    key=u.issue['id']
    saved=book/'notebooks'/u.num
    spec=read_registry()[key]
    checked(proof['issue']==key==replay['issue'] and spec['number']==u.i,key)
    checked(proof['exercise_sha256']==digest(read(u.pdf))==replay['exercise_sha256'],key)
    checked(digest(read(folder/'tex/main.tex'))==proof['tex_sha256'],key)
    pdf=read(folder/'tex/main.pdf')
    checked(digest(pdf)==proof['pdf_sha256'],key)
    checked(u.issue['public_reviewed'] is True,key)
    sdk=replay['lab']['sdk']
    for role in ('lab','solution'):
        stem=u.num+'-'+role
        run=replay[role]
        checked(run['sdk']==sdk and run['tested']==(['answer'] if role=='solution' else ['starter','wrong','correct']),stem)
        for ext,field in [('.ipynb','sha256'),('.qmod','qmod_sha256')]:
            name=stem+ext
            data=read(saved/name)
            checked(digest(data)==run[field],name)
            if ext=='.qmod':
                checked(proof[role+'_qmod_sha256']==run[field],name)
            write(folder/name,data)
        html=read(saved/(stem+'.html')).decode()
        html=html.replace(f'../../index.html#lab-{u.num}">전체 강의','start.html">강의 안내')
        html=re.sub(r'../../tex/main.pdf#page=\d+">강의노트 \d+쪽', 'tex/main.pdf">강의노트 PDF',html)
        html=html.replace('../../start.html','start.html')
        html=html.replace(u.num+'-lab.html','index.html').replace(u.num+'-solution.html','solution.html')
        write(folder/('solution.html' if role=='solution' else 'index.html'),html.encode())
    write(folder/'exercise.pdf',read(u.pdf))
    write(folder/'requirements.txt',read(book/'requirements.txt'))
    if u.i==24:
        write(folder/'wind_reference.py',read(wind/'lab/wind_reference.py'))
    else:
        write(folder/'check.py',read(here/'university/check.py').replace(b"'solution.qmod'",f"'{u.num}-solution.qmod'".encode()))
        write(folder/'model.py',read(here/'models'/(u.num+'.py')))
    guide=instructions(u,sdk,read(here/'university/README.md').decode())
    write(folder/'README.md',guide.encode())
    write(folder/'start.html',page('ko',u.title,'<a href="index.html">실습 미리보기</a>',MARKDOWN(guide),'read').encode())
    make_zip(folder,archive_files(u.num,u.i==24),folder/'resources.zip')
    dist=stage/key/'dist'
    write(dist/'resources.zip',read(folder/'resources.zip'))
    write(dist/'notes.pdf',pdf)
    art=image(pdf,proof['diagram_bbox'])
    for en, file in [(False,'index.html'),(True,'en/index.html')]:
        text=read(root/spec['source']/file).decode()
        write(dist/file,article(u,text,en,sdk,art).encode())
    record=dict(issue_id=key,issue_date=u.date,issue_sha256=digest(read(u.pdf)),
                entry_sha256=digest(read(root/'archive/entries'/(key+'.json'))),
                number=u.i,lecture_id=spec['lecture_id'],href=spec['href'],source=spec['source'],
                sdk=sdk,checker='wind' if u.i==24 else 'rows',pages=proof['pages'],
                notes_sha256=digest(pdf),resources_sha256=digest(read(dist/'resources.zip')),
                guide_ko_sha256=digest(read(dist/'index.html')),guide_en_sha256=digest(read(dist/'en/index.html')))
    write(stage/key/'record.json',encoded(record))
    return register(stage/key)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--book',type=Path,default=root/'output/DQE-University')
    cli.add_argument('--out',type=Path,default=root/'output/DQE-Lectures')
    cli.add_argument('--stage',type=Path,required=True)
    cli.add_argument('--proof',type=Path,required=True)
    cli.add_argument('--unit',type=int,action='append')
    args=cli.parse_args()
    results={r['num']:r for r in json.loads(read(args.book/'execution.json'))}
    tex={r['num']:r for r in json.loads(read(args.proof))}
    for i in args.unit or range(1,25):
        u=get(i)
        print(u.issue['id'],make_lesson(u,args.book,args.out,args.stage,tex[u.num],results[u.num]))
