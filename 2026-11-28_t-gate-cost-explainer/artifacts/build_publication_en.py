"""Build the English companion without rewriting Korean source or assets.

Reuses the licensed font-subset bytes already preserved for the Korean edition,
checks full English character coverage, and compiles saved model provenance.
"""
from pathlib import Path
import argparse
import base64
import hashlib
import html
import json
import re
import shutil
import unicodedata
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts'
DIST = ROOT / 'dist' / 'en'
TITLE = 'Why Quantum Computers Try to Use Fewer T Gates'
SUBTITLE = 'From a 45-degree phase shift to the cost of quantum chemistry'
DATE = '2026-12-02'
SOURCE_DATE = '2026-11-28'
URLS = [
    'https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.library.TGate',
    'https://arxiv.org/abs/quant-ph/9807006',
    'https://doi.org/10.1103/PhysRevA.71.022316',
    'https://arxiv.org/abs/1403.2975v3',
    'https://arxiv.org/abs/2611.33509v1',
]

def sha(data): return hashlib.sha256(data).hexdigest()
def esc(text): return html.escape(text,quote=True)

def inline(text):
    text=esc(text.replace('–','-').replace('—',' - '))
    text=re.sub(r'e\^\(iπ/4\)', 'e<sup>iπ/4</sup>', text)
    labels=['Definition of the T gate',"Gottesman's account of stabilizer operations",'Magic states and universal quantum computation','Clifford+T synthesis of rotations','The ELOTE paper']
    for n,label in enumerate(labels,1):
        text=re.sub(r'\['+re.escape(esc(label))+r'\]\([^)]+\)',f'<a class="cite" href="#ref-{n}" role="doc-biblioref">[{n}]</a>',text)
    text=re.sub(r' (?=<a class="cite")','&nbsp;',text)
    text=text.replace('T₉₅','<span class="nowrap">T<sub>95</sub></span>')
    for term in ['85.35%','85.4%','14.6%','Clifford+T','1 kcal/mol','1.6 mHa','95%']:
        text=text.replace(term,'<span class="nowrap">'+term+'</span>')
    return text

def model_information(path):
    current=json.loads(path.read_text())
    for row in current['roles']:
        assert row['evidence_kind']=='turn_context'
    old=[]
    for name in ['ai-model-provenance-authoring.json','ai-model-provenance-source-review.json']:
        old.extend(json.loads((ART/name).read_text())['roles'])
    def settings(rows):
        return '; '.join(dict.fromkeys(f"{row['model_id']}, reasoning effort {row['reasoning_effort']}" for row in rows))
    roles={r['role'] for r in current['roles']}
    expected={'translation','figure-production','pdf-production'}
    assert roles <= expected and 'translation' in roles
    return ('Korean authoring and primary-source review (November 28): '+settings(old)+'. '
            'English translation, figure localization and PDF production (December 2): '+settings(current['roles'])+'. '
            'Model IDs and reasoning effort come from recorded conversation settings.')

def document(model):
    source=(ROOT/'reports/review_en.md').read_text()
    prose,bibliography=source.split('\nReferences\n',1)
    paragraphs=prose.strip().split('\n\n')
    assert paragraphs[0]=='# '+TITLE and paragraphs[1]==SUBTITLE
    headings={
      'A qubit has probabilities':'A 45-degree shift changes interference',
      'This small phase shift also':'Adding T expands the available operations',
      'The implementation cost':'The overhead of error correction',
      'Quantum chemistry amplifies':'Calculating molecular energies with rotations',
      "ELOTE's question now":'Spending T gates where precision is needed',
    }
    body=[]
    for paragraph in paragraphs[2:]:
        for prefix,heading in headings.items():
            if paragraph.startswith(prefix):body.append('<h2>'+esc(heading)+'</h2>')
        if paragraph.startswith('(|0⟩'):
            body.append('<div class="equation" aria-label="T preserves the component magnitudes and shifts the phase of the 1 component by 45 degrees">'
                        '<span class="frac"><span>|0⟩ + |1⟩</span><span>√2</span></span>'
                        '<span class="eq-arrow"> →<small>T</small> </span>'
                        '<span class="frac"><span>|0⟩ + e<sup>iπ/4</sup>|1⟩</span><span>√2</span></span></div>')
        else:body.append('<p>'+inline(paragraph)+'</p>')
        if paragraph.startswith('This small phase shift also'):
            body.append('<figure id="figure-1"><img src="t-gate-interference-en.png" alt="An H-phase-H circuit with a 45-degree phase shift gives about 85.4 percent probability of measuring 0 after the final H. The curve varies the middle phase from 0 to 180 degrees.">'
                        '<figcaption><b>Figure 1.</b> Relative phase becomes measurement probability in an H-phase-H circuit. The circle shows the relative phase of two amplitudes; the curve is '
                        'P(0)=[1+cosφ]/2. Ideal one-qubit educational calculation for this note, checked by comparing gate-matrix multiplication with the analytic formula. English labels reuse the layout and numerical data of the Korean figure.</figcaption></figure>')
    refs=[]
    for line in bibliography.strip().splitlines():
        n=int(re.match(r'\[(\d+)\]',line)[1]);content=re.sub(r'^\[\d+\]\s*','',line)
        if n==3:content=esc(content).replace('Phys. Rev. A 71, 022316 (2005).','<a href="'+URLS[n-1]+'">Phys. Rev. A <b>71</b>, 022316 (2005)</a>.')
        elif n==4:content=esc(content).replace('Quantum Information and Computation 16, 901 (2016).','<a href="'+URLS[n-1]+'">Quantum Information and Computation <b>16</b>, 901 (2016)</a>.')
        else:content='<a href="'+URLS[n-1]+'">'+esc(content)+'</a>'
        refs.append(f'<p id="ref-{n}"><span class="ref-n">[{n}]</span>{content}</p>')
    related='<aside class="related"><h2>Related reading</h2><p><a href="https://infant83.io/AI_Tech_Review/lectures/reader/?id=2026-11-28-t-gate-cost-explainer-ko">Korean edition</a> · '
    related+='<a href="https://infant83.io/AI_Tech_Review/reviews/2026-11-04_quantum-gates-phase-and-interaction/en/">Quantum gates, phase and qubit interactions</a> develops the circuit picture; '
    related+='<a href="https://infant83.io/AI_Tech_Review/reviews/2026-11-24_quantum-algorithms-principles-applications/en/">How Quantum Algorithms Reframe a Problem</a> connects these operations to applications.</p></aside>'
    disclosure='<aside class="production"><h2>Writing and verification</h2><p><b>Responsible editor</b> Hyun-Jung Kim · <b>AI assistance</b> OpenAI Codex · <b>English edition</b> December 2, 2026</p><p>'+esc(model)+'</p>'
    disclosure+='<p>This companion translates the Korean lecture note of November 28, preserving its scientific scope and five references. The editor requested the topic, writing and publication; no separate line-by-line human review is recorded. The original source-review role checked the paper and official code, while the English production role translated the prose and figure labels and checked formulas, fonts, page layout and links. The plotted probabilities were checked against gate-matrix calculations. ELOTE values are author-reported classical-validation and logical-resource estimates; its benchmark was not independently rerun.</p>'
    disclosure+='<p>Editorial method: ATRL Editorial Harness 2026.08, with scientific-explanation, reader-flow and model-provenance supplements through November 27, 2026.</p></aside>'
    return ''.join(body),''.join(refs),related,disclosure

CSS = '*{box-sizing:border-box}html{color:#193f45;background:#faf9f3}body{margin:0;font-family:TGateSans,TGateSymbols,TGateMath,sans-serif;font-size:17px;line-height:1.85}.paper{max-width:850px;margin:auto;padding:44px 38px}.series{font-size:10px;letter-spacing:.12em;color:#397473;margin-bottom:17px}.title{font-size:34px;line-height:1.3;letter-spacing:-.035em;margin:0 0 12px}.dek{font-size:19px;color:#397473;margin:0 0 14px}.byline{font-size:11px;color:#5e706e;border-bottom:1px solid #ccd8d2;padding-bottom:15px;margin:0 0 25px}p{margin:0 0 17px;word-break:normal;overflow-wrap:break-word}h2{font-size:22px;line-height:1.4;margin:33px 0 13px;letter-spacing:-.02em;break-after:avoid}a{color:#236f73;text-decoration-thickness:.6px;text-underline-offset:3px}.cite{font-size:.78em;vertical-align:super;white-space:nowrap;text-decoration:none}figure{margin:24px 0 30px;break-inside:avoid}figure img{width:100%;height:auto;display:block}figcaption{font-size:11px;line-height:1.65;color:#5a6e6b;padding-top:10px}.equation{display:flex;justify-content:center;align-items:center;gap:22px;padding:19px 10px;margin:23px 0 24px;background:#eef2eb;border-top:1px solid #d1ddd4;border-bottom:1px solid #d1ddd4;font-size:21px;break-inside:avoid}.frac{display:inline-flex;flex-direction:column;align-items:center}.frac>span:first-child{border-bottom:1px solid #193f45;padding:0 7px 5px}.frac>span:last-child{padding-top:4px}.eq-arrow{position:relative}.eq-arrow small{position:absolute;left:.35em;top:-1.1em;font-size:.65em}sup{font-size:.72em}sub{font-size:.7em}.nowrap{white-space:nowrap}.references{font-size:12px;line-height:1.7}.references p{position:relative;padding-left:32px;margin-bottom:11px;break-inside:avoid}.ref-n{position:absolute;left:0;top:0}.references a{overflow-wrap:anywhere}.related{border-top:1px solid #ccd8d2;margin-top:26px;padding-top:12px;font-size:12px;line-height:1.7}.related h2{font-size:16px;margin:0 0 8px}.production{background:#eef2eb;margin-top:24px;padding:15px 18px;font-size:11px;line-height:1.65;break-inside:avoid}.production h2{font-size:15px;margin:0 0 8px}.production p{margin-bottom:7px}.production p:last-child{margin:0}\n@media(max-width:600px){.paper{padding:30px 21px}.title{font-size:29px}.dek{font-size:18px}.equation{font-size:17px;gap:14px}.references{font-size:11px}}\n@media print{@page{size:A4;margin:16mm 17mm 19mm}html,body{background:#fff}body{font-size:10pt;line-height:1.68}.paper{max-width:none;margin:0;padding:0}.series{font-size:7pt;margin-bottom:10pt}.title{font-size:25pt;line-height:1.3;margin-bottom:10pt}.dek{font-size:12pt;line-height:1.5;margin-bottom:10pt}.byline{font-size:7pt;line-height:1.6;padding-bottom:10pt;margin-bottom:17pt}p{margin-bottom:9pt;orphans:3;widows:3}h2{font-size:14.5pt;margin:18pt 0 9pt}h2+p{break-inside:avoid}.equation{font-size:15pt;padding:10pt;margin:13pt 0 16pt}.equation .frac>span:first-child{padding-bottom:2pt}.equation .frac>span:last-child{padding-top:2pt}figure{margin:12pt 0 16pt}figcaption{font-size:7.5pt;line-height:1.6;padding-top:6pt}.references{font-size:8pt;line-height:1.65}.references p{margin-bottom:7pt;padding-left:24pt}.related{font-size:8pt;line-height:1.65;margin-top:14pt;padding-top:9pt}.related h2{font-size:10pt}.production{font-size:7.4pt;line-height:1.55;margin-top:13pt;padding:10pt 12pt}.production h2{font-size:10pt}.production p{margin-bottom:5pt}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}}\n'

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--ai-provenance',type=Path,required=True)
    args=parser.parse_args()
    model=model_information(args.ai_provenance)
    body,refs,related,disclosure=document(model)
    fonts=[];coverage=set();records=[]
    for name in ['regular','bold','symbols','math']:
        path=ART/('font-'+name+'.woff2');font=TTFont(path);provided=set(font.getBestCmap());coverage |= provided
        family='TGateSans' if name in ['regular','bold'] else 'TGateSymbols' if name=='symbols' else 'TGateMath'
        weight=700 if name=='bold' else 400
        payload=base64.b64encode(path.read_bytes()).decode()
        fonts.append(f'@font-face{{font-family:{family};font-weight:{weight};src:url(data:font/woff2;base64,{payload}) format("woff2");font-display:block}}')
        records.append({'file':path.name,'sha256':sha(path.read_bytes())})
    result='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+TITLE+'</title><meta name="author" content="Hyun-Jung Kim"><style>'+ '\n'.join(fonts)+CSS+'</style></head><body><main class="paper"><div class="series">AGENTIC TECH REVIEW LETTERS · LECTURE NOTES · ENGLISH EDITION · '+DATE+'</div><h1 class="title">'+TITLE+'</h1><p class="dek">'+SUBTITLE+'</p><p class="byline">Responsible editor Hyun-Jung Kim · AI assistance OpenAI Codex · Source and calculation checks '+SOURCE_DATE+' · Translation and production '+DATE+'</p>'+body+'<h2 id="references">References</h2><div class="references">'+refs+'</div>'+related+disclosure+'</main></body></html>'
    assert '/Users/' not in result and 'file://' not in result
    visible=re.sub('<[^>]*>','',html.unescape(result.split('</style>')[1]))
    needed={ord(c) for c in visible if not unicodedata.category(c).startswith('C')}
    missing=needed-coverage;assert not missing,sorted(missing)
    DIST.mkdir(parents=True,exist_ok=True)
    shutil.copy2(ART/'t-gate-interference-en.png',DIST/'t-gate-interference-en.png')
    (DIST/'index.html').write_text(result)
    (ART/'font-coverage-en.json').write_text(json.dumps({'missing_codepoints':[],'reused_korean_subsets':records,'source_sha256':sha((ROOT/'reports/review_en.md').read_bytes())},ensure_ascii=False,indent=2)+'\n')
    (ART/'production-html-manifest-en.json').write_text(json.dumps({'title':TITLE,'language':'en','date':DATE,'source_edition_date':SOURCE_DATE,'html_sha256':sha(result.encode()),'figure_count':1,'references':5,'model_provenance_file':args.ai_provenance.name,'model_provenance_sha256':sha(args.ai_provenance.read_bytes())},ensure_ascii=False,indent=2)+'\n')
    print('Built English companion with complete font coverage; Korean files unchanged.')

if __name__=='__main__':main()
