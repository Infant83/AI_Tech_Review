"""Normalize only English PDF metadata and verify the final companion.

Preserves the Korean publication bytes. QA images stay in a caller-selected,
nonpublic directory; the public manifest contains relative artifact paths only.
"""
from pathlib import Path
import argparse
import hashlib
import io
import json
import re
import subprocess
import tempfile
import fitz
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'artifacts'
TITLE='Why Quantum Computers Try to Use Fewer T Gates'
BASELINES={
 'dist/t-gate-explainer-ko.pdf':'1f015dbf63121fea3852356b1df6d88d869ad265e5edae904566d2baa64d8552',
 'reports/review_ko.md':'584efcc3c99ffc57adf69dcc9bc5d322bac9f514a658cac3a1763edc93f1bb34',
 'dist/index.html':'1b7c14920775ce9911fe9d3dd4f587b87fab7873e252b2ac350d2a7ea579b71e',
}
def sha(data):return hashlib.sha256(data).hexdigest()
def pages(doc):return [sha(p.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).samples) for p in doc]
def poppler(path):
 with tempfile.TemporaryDirectory(prefix='atrl-t-gate-en-') as temp:
  subprocess.run(['pdftoppm','-r','72','-png',str(path),str(Path(temp)/'page')],check=True,capture_output=True)
  return [sha(Image.open(p).convert('RGB').tobytes()) for p in sorted(Path(temp).glob('page-*.png'))]

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--qa-dir',type=Path,required=True);args=parser.parse_args()
 for rel,expected in BASELINES.items():assert sha((ROOT/rel).read_bytes())==expected,rel
 path=ROOT/'dist/en/t-gate-explainer-en.pdf';doc=fitz.open(path)
 before=pages(doc);poppler_before=poppler(path);metadata=doc.metadata
 metadata.update({'title':TITLE,'author':'Hyun-Jung Kim','subject':'From a 45-degree phase shift to the cost of quantum chemistry','creator':'Agentic Tech Review Letters','producer':'ATRL - Chrome print and verified metadata normalization'})
 doc.set_metadata(metadata);doc.saveIncr();doc.close()
 doc=fitz.open(path);after=pages(doc);assert before==after
 assert poppler_before==poppler(path)
 text='\n'.join(p.get_text() for p in doc);assert not any(x in text for x in ['\x00','\ufffd','/Users/','file://'])
 links=[link for p in doc for link in p.get_links()];external=[x['uri'] for x in links if x['kind']==2]
 assert all(uri.startswith('https://') and '/Users/' not in uri and 'file:' not in uri for uri in external)
 internal=[x for x in links if x['kind']==4];names=doc.resolve_names()
 assert {x['nameddest'] for x in internal}=={f'ref-{i}' for i in range(1,6)}
 assert all(0<=x['page']<len(doc) and x['nameddest'] in names for x in internal)
 assert doc.embfile_count()==0
 js=[i for i in range(1,doc.xref_length()) if re.search(r'/JavaScript\b',doc.xref_object(i))];assert not js
 figure=Image.open(ART/'t-gate-interference-en.png').convert('RGB');images=[]
 for i,page in enumerate(doc):
  for record in page.get_images():
   data=doc.extract_image(record[0]);im=Image.open(io.BytesIO(data['image'])).convert('RGB')
   if im.size==figure.size:
    assert im.tobytes()==figure.tobytes();images.append({'page':i+1,'size':list(im.size),'pixels_match_source':True})
 assert len(images)==1
 args.qa_dir.mkdir(parents=True,exist_ok=True)
 subprocess.run(['pdftoppm','-r','120','-png',str(path),str(args.qa_dir/'page')],check=True,capture_output=True)
 for rel,expected in BASELINES.items():assert sha((ROOT/rel).read_bytes())==expected,rel
 result={'title':TITLE,'language':'en','date':'2026-12-02','source_edition_date':'2026-11-28','file':path.relative_to(ROOT).as_posix(),'pages':len(doc),'bytes':path.stat().st_size,'sha256':sha(path.read_bytes()),'source_sha256':sha((ROOT/'reports/review_en.md').read_bytes()),'korean_baselines_preserved':BASELINES,'metadata':doc.metadata,'references':5,'internal_reference_links':len(internal),'all_internal_reference_targets_valid':True,'external_link_annotations':len(external),'unique_external_urls':sorted(set(external)),'nul_characters':0,'replacement_characters':0,'private_uri_count':0,'embedded_files':0,'javascript_objects':0,'figure_pixels':images,'metadata_normalization_mupdf_pixels_unchanged':True,'metadata_normalization_poppler_pixels_unchanged':True,'page_pixel_sha256':after,'poppler_final_pages_rendered':len(doc),'body_font_points':10,'references_font_points':8,'authoring_info_font_points':7.4}
 (ART/'production-pdf-manifest-en.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:result[k] for k in ['file','pages','bytes','sha256','nul_characters','internal_reference_links']},ensure_ascii=False))

if __name__=='__main__':main()
