"""Refresh the two offline indexes in an assembled DQE class folder."""
from pathlib import Path
import sys
from course import root, get
from guide import style, h

sys.path.insert(0, str(root / 'scripts'))
from dqe_directory import directory, topic_info


def nav(en=False):
    def t(a, b):
        return b if en else a

    lang = t('ko', 'en')
    name = t('index.html', 'en.html')
    heading = t('양자컴퓨팅 실습 24강', '24 quantum computing labs')
    rows = []
    for i in range(1, 25):
        u = get(i)
        key = u.issue['id']
        rows.append((key, f"""<li id="lab-{u.num}">
          <h3><span>{u.num}</span><a href="{u.num}/{name}">{h(t(u.title, u.title_en))}</a></h3>
          {topic_info(key, lang)}
          <div class="links">
            <a href="{u.num}/{name}">{t('실습 안내', 'Lab guide')} →</a>
            <a href="{u.num}/exercise.pdf">{t('문제 원문', 'Exercise')} · {u.date}</a>
            <a href="{u.num}/notes.pdf">{t('강의 PDF', 'Korean notes')}</a>
            <a download href="{u.num}/resources.zip">Qmod ZIP ↓</a>
          </div></li>"""))
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{heading} · ATRL</title>
<style>{style}
.links{{display:flex;flex-wrap:wrap;gap:0 1rem;font-size:14px}}
.links a{{padding:.4rem 0}}.links a:first-child{{font-weight:700}}
.tools{{font-size:15px}}.kicker{{margin-top:1.45rem}}.lede{{font-size:1rem;max-width:68ch}}
</style></head><body>
<nav class="lab-nav"><b>ATRL · DQE LABS</b><a hreflang="{t('en','ko')}" href="{t('en.html','index.html')}">{t('English','한국어')}</a></nav>
<main>
<p class="kicker">DAILY QUANTUM EXERCISE &nbsp; / &nbsp; 2026.11.14 – 12.28</p>
<h1>{heading}</h1>
<p class="lede">{t('관심 분야를 펼치거나 기법을 골라 다른 산업의 문제와 비교해 보세요. 문제를 푼 뒤 실습에서 측정값을 바꾸면 현장의 판단이 어떻게 달라지는지 확인할 수 있습니다.', 'Explore a field or compare how different industries use a method. Solve the exercise, then vary the measurements in the lab to see how your decision changes.')}</p>
<div class="tools"><a href="01/{name}">{t('1강 시작하기','Start with 01')} →</a>
<a href="DQE-24-Notes.pdf">{t('강의 합본 · 106쪽','Collected notes · 106 pages')}</a>
<a href="DQE-24-Notes.pdf#page=103">{t('분야별 길잡이 PDF','Field guide in Korean')}</a></div>
<section id="dqe" aria-label="{t('강의 목차','Course directory')}">{directory(rows,lang)}</section>
</main><footer class="credits">ATRL · AEDAUT · 2026.12.29</footer></body></html>"""


if __name__ == '__main__':
    out = Path(sys.argv[1])
    for language, filename in [(False, 'index.html'), (True, 'en.html')]:
        (out / filename).write_text(nav(language), encoding='utf-8')
