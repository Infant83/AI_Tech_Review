# -*- coding: utf-8 -*-
"""Prepare the reviewed public L024 edition without regenerating its education.

The received source, reviewed source renders, strict model records and separate
classical-check report are explicit inputs. Source packages and QA images remain
private. No authoring, mail, SDK or scientific producer program is executed.
The candidate stays in the private QA directory until individual visual review
and the publication integrator's explicit freeze of those exact bytes.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re

import fitz
from PIL import Image, ImageChops, ImageDraw
from fontTools import subset
from fontTools.ttLib import TTFont

import prepare_l019_public as shared

ROOT = shared.ROOT
REPO = shared.REPO
IDENTIFIER = '2026-12-03-classiq-qae-l024-notes-ko'
TITLE = '표현을 바꿔도 같은 최적해를 되찾을 수 있는가'
EDITION_DATE = '2026-12-03'
BASE = 'https://infant83.io/AI_Tech_Review/'
PREVIOUS = {
    '2026-11-05_Classiq_QAE_Lecture03_KO_v1.pdf': '2026-11-05-classiq-qae-l003-notes-ko',
    '2026-11-28_Classiq_QAE_Lecture19_KO_v1.pdf': '2026-11-28-classiq-qae-l019-notes-ko',
    '2026-12-02_Classiq_QAE_Lecture23_KO_v1.pdf': '2026-12-02-classiq-qae-l023-notes-ko',
}

# Edit only four bibliographic prose lines carrying internal resource pointers.
# Keep all claims, mathematical content, links, references and navigation.
NEUTRALIZATIONS = [
    (20, [[59.25, 109.72, 535.99, 121.85], [59.25, 124.33, 535.99, 136.49],
          [59.25, 492.25, 535.99, 504.44], [59.25, 632.31, 535.99, 644.49]],
     [([59.528, 119.264], '파일 크기, 해시, 접근 한계는 원 작성자의 출처 검토 기록에 남겼다.', 10.1),
      ([59.528, 133.897], '제3자 논문과 노트북 전문은 이 공개판에 실리지 않는다.', 10.1),
      ([59.528, 501.830], '행과 파일 크기, 해시는 원 작성자의 플랫폼 자료 검토 기록에 있다. 정규화된 SDK 값, 원래 비용 단위와', 9.5),
      ([59.528, 641.898], '읽기 심사는 원 작성 당시의 기록을 따른다. 작은 유한 검사를 일반 솔버 성능, 실제 고객 최적화,', 10.1)]),
]


def subset_added_font(source, wanted_text, output):
    """Use one reviewed static TrueType subset for all newly added text.

    A distinct PostScript name prevents collisions with source-page fonts or
    another subset's glyph order. Source font programs and Unicode maps are
    untouched; no standalone modified font is published.
    """
    font = TTFont(source)
    assert 'glyf' in font, 'The reviewed added-text route requires a static TrueType font'
    wanted = {ord(char) for char in wanted_text if char not in '\n\r\t'}
    cmap = font.getBestCmap()
    assert wanted <= set(cmap), ('Unsupported added-page characters', wanted - set(cmap))
    options = subset.Options()
    options.name_IDs = ['*']
    options.name_languages = ['*']
    options.name_legacy = True
    subsetter = subset.Subsetter(options=options)
    subsetter.populate(unicodes=wanted | {32})
    subsetter.subset(font)
    for name in font['name'].names:
        if name.nameID in (1, 4, 6, 16):
            value = 'ATRLArchiveSansL024' if name.nameID == 6 else 'ATRL Archive Sans L024'
            name.string = value.encode(name.getEncoding())
    font.save(output)
    prepared = fitz.Font(fontfile=str(output))
    assert all(prepared.has_glyph(char) for char in wanted)


def appendix_text(science, science_review, original_text, archival_text):
    return (
        'Agentic Tech Review Letters (ATRL) · 공개 보관본 · 2026-12-03\n'
        '책임 편집자 김현중 · AI 보조 OpenAI Codex\n\n'
        '자료 성격과 보존\n공개 교재·논문·공식 문서에 근거한 한국어 독립 학습 과정이다. QAE는 '
        'Quantum Application Engineer다. 원판 v1.0 교육 21쪽과 원래 쪽번호, 수식·자체 도식·8개 문제와 '
        '해설·40개 용어·6개 자료군을 보존했다. 참고문헌의 내부 자료 위치는 공개 문구로 바꿨다. '
        '선수 링크 14개는 실제 공개 PDF 3개에서 원래 정의 목적지를 확인해 HTTPS 링크로 교체했다.\n'
        '본문의 미실행 SDK 예제와 실행 수·판본·해시를 언급한 문장은 원 작성 자료의 기록이다. '
        '이번 시리즈는 정제한 PDF와 별도로 작성한 검산 코드·결과를 제공한다. 원판 ZIP·개인 메일·'
        '제3자 원문 전문·운영 파일·검수 화면은 공개 범위에서 제외했다.\n\n'
        '원 작성 수행과 이번 검산\n원판의 26개 검사 그룹과 두 Python 환경 대조, Classiq 1.38.0 공식 '
        '문서·선택 배포 소스·예제의 정적 대조는 원 작성자의 수행 기록이다. 이번 검수에서는 원판의 '
        '검사 프로그램과 Classiq 예제를 실행하지 않았다. '
        f'별도로 작성해 실행한 정확 산술 검산은 {science["check_groups"]}개 조건을 통과했다. CPython 3.9.6의 정수와 정확 유리수를 썼다. '
        + science_review['pdf_disclosure_scope'] + '\n'
        '전체 교육 내용과 문제·해설·용어·참고문헌을 검토했다. 원판 21쪽과 공개판 22쪽의 실제 조판과 '
        '편집 영역 밖 문자의 보존, 원래 글꼴 프로그램·목차·내부 목적지·공개 링크를 확인했다. SDK import·'
        '모델 생성·합성·외부 솔버·공급자 시뮬레이터·QPU·산업 최적화·실물/DFT 실험·사람의 원고 감수는 '
        '이번 아카이빙에서 수행하지 않았다.\n\n'
        '작성·검수 기록\n원 작성자 모델은 실제 작성 턴 설정에서 확인했다. 이번 정제·과학 감수·발행 '
        '검수는 별도 역할과 실제 턴 설정으로 기록한다.\n' + original_text + '\n'
        + archival_text + '\n\n'
        '학습 입구\ninfant83.io/AI_Tech_Review/lectures/classiq-qae-onboarding/\n'
        '회차별 PDF와 필기 링크는 학습 목록에서 제공한다. 다음 L025 QAOA 원리와 MaxCut은 미발행 계획이다. '
        '편집·출처 기준: AI Tech Review Editorial Harness 2026.08 · APS 인용 기준 · 과학 설명 준칙'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--expected-source-sha256', required=True)
    parser.add_argument('--source-render-dir', type=Path, required=True)
    parser.add_argument('--source-render-manifest', type=Path, required=True)
    parser.add_argument('--source-visual-review', type=Path, required=True)
    parser.add_argument('--font', type=Path, required=True)
    parser.add_argument('--prose-font', type=Path, required=True)
    parser.add_argument('--qa-dir', type=Path, required=True)
    parser.add_argument('--ai-provenance', type=Path, required=True)
    parser.add_argument('--original-ai-provenance', type=Path, required=True)
    parser.add_argument('--science-report', type=Path, required=True)
    parser.add_argument('--prerequisite-proof', type=Path, required=True)
    parser.add_argument('--science-review', type=Path, required=True)
    args = parser.parse_args()
    assert re.fullmatch(r'[0-9a-f]{64}', args.expected_source_sha256)
    assert shared.sha256(args.source) == args.expected_source_sha256
    source_render = json.loads(args.source_render_manifest.read_text())
    visual = json.loads(args.source_visual_review.read_text())
    assert source_render['source_sha256'] == visual['source_pdf_sha256'] == args.expected_source_sha256
    assert source_render['pages'] == 21 and source_render['scale'] == 1.5
    assert visual['status'] == 'PASS' and visual['pages_individually_viewed'] == list(range(1, 22))
    assert set(source_render['image_sha256']) == {f'page-{index:02d}.png' for index in range(1, 22)}
    for name, digest in source_render['image_sha256'].items():
        assert shared.sha256(args.source_render_dir / name) == digest
    science = json.loads(args.science_report.read_text())
    execution = science['scope']
    assert science['lesson'] == 'L024'
    assert science['check_groups'] == science['passed'] == len(science['checks']) and science['failed'] == 0
    assert science['check_groups'] > 0 and all(check['passed'] for check in science['checks'])
    assert science['exact_rational_checks'] is True and science['arithmetic'] == 'exact integers and fractions.Fraction'
    assert science['tolerance'] is None and science['maximum_identity_residual'] == '0'
    assert science['runtime'] == {'implementation': 'CPython', 'version': '3.9.6'}
    assert execution['original_assignments'] == 8 and execution['encoded_cost_labels'] == 16
    assert execution['largest_QUBO_coefficient_matrix_dimension'] == 4
    assert not any(execution[key] for key in ('cost_Hamiltonian_dense_matrix_built', 'unitary_or_statevector_built',
        'source_author_suite_rerun', 'SDK_or_solver_executed', 'provider_backend_QPU_or_physical_experiment',
        'random_draws', 'physical_or_synthetic_shots'))
    science_review = json.loads(args.science_review.read_text())
    assert science_review['lesson'] == 'L024' and science_review['blocking_scientific_issues'] == []
    assert isinstance(science_review['pdf_disclosure_scope'], str) and science_review['pdf_disclosure_scope']
    if 'check_groups' in science_review:
        assert science_review['check_groups'] == science['check_groups']
    proof = json.loads(args.prerequisite_proof.read_text())
    assert proof['status'] == 'PASS' and proof['public_file_count'] == 3 and len(proof['links']) == 14
    archival_models, archival_text = shared.model_record(args.ai_provenance)
    original_models, original_text = shared.model_record(args.original_ai_provenance)
    assert {role['role'] for role in archival_models['roles']} == {
        'editing', 'pdf-production', 'publication-audit', 'scientific-review', 'source-review'}
    assert {role['role'] for role in original_models['roles']} == {'authoring'}
    # This edition has preserved settings for every role. Reject an incomplete
    # capture window rather than silently freezing a missing model disclosure.
    for record in (archival_models, original_models):
        assert all(role['evidence_kind'] == 'turn_context' for role in record['roles'])
        assert all(isinstance(role['model_id'], str) and role['model_id'] for role in record['roles'])
        assert all(isinstance(role['reasoning_effort'], str) and role['reasoning_effort'] for role in record['roles'])
    output = ROOT / 'output/pdf' / (IDENTIFIER + '.pdf')
    if output.exists():
        raise FileExistsError('Preserve the already frozen public PDF; use a new reviewed edition')
    args.qa_dir.mkdir(parents=True, exist_ok=False)
    disclosure = appendix_text(science, science_review, original_text, archival_text)
    cover_text = ('공개 보관본 · 2026-12-03\n책임 편집자 김현중 · AI 보조 OpenAI Codex\n'
                  'Agentic Tech Review Letters (ATRL)\n'
                  '원판 교육 내용과 이번 공개 검수의 범위는 마지막 쪽에서 구분한다.')
    assert shared.sha256(args.font) == shared.sha256(args.prose_font), 'Use the same reviewed font for all new text'
    added_font = args.qa_dir / 'added-archive-sans.ttf'
    subset_added_font(args.font,
        disclosure + cover_text + 'L024 · 공개판 안내와 확인 범위' +
        ''.join(text for _, _, inserts in NEUTRALIZATIONS for _, text, _ in inserts), added_font)
    original, document = fitz.open(args.source), fitz.open(args.source)
    assert len(original) == 21
    original_names = shared.named_destinations(original)
    original_toc = original.get_toc()
    original_internal = shared.internal_link_signature(original)
    original_uris = [link['uri'] for page in original for link in page.get_links() if 'uri' in link]
    assert len(original_names) == 183 and len(original_toc) == 18 and len(original_internal) == 82
    assert len(original_uris) == 11
    regions = {index: [] for index in range(21)}
    # Apply all masks together on each page so neighboring text is touched once.
    for index in sorted({change[0] for change in NEUTRALIZATIONS}):
        page = document[index]
        changes = [change for change in NEUTRALIZATIONS if change[0] == index]
        for _, boxes, _ in changes:
            for box in boxes:
                page.add_redact_annot(fitz.Rect(box), fill=(1, 1, 1))
                regions[index].append(box)
        page.apply_redactions(images=0, graphics=0)
        page.insert_font(fontname='PublicArchive', fontfile=str(added_font))
        for _, _, insertions in changes:
            for point, text, size in insertions:
                page.insert_text(fitz.Point(point), text, fontname='PublicArchive', fontsize=size, color=(.08, .21, .29))
    cover = fitz.Rect(59, 535, 536, 630)
    document[0].insert_font(fontname='PublicArchive', fontfile=str(added_font))
    assert document[0].insert_textbox(cover, cover_text, fontname='PublicArchive', fontsize=9.5,
                                      lineheight=1.45, color=(.10, .30, .35)) >= 0
    regions[0].append(list(cover))
    rewritten = []
    for index, page in enumerate(document):
        for link in page.get_links():
            if link['kind'] not in (fitz.LINK_LAUNCH, fitz.LINK_GOTOR):
                continue
            filename, separator, fragment = link.get('file', '').partition('#')
            assert filename in PREVIOUS and separator and fragment.startswith('nameddest=')
            identifier = PREVIOUS[filename]
            prerequisite = fitz.open(REPO / 'archive/files' / (identifier + '.pdf'))
            destination = fragment.removeprefix('nameddest=')
            assert destination in prerequisite.resolve_names()
            verified = proof['files'][identifier]
            assert verified['exact_local_public_pdf_match'] and verified['status'] == 200
            assert shared.sha256(REPO / 'archive/files' / (identifier + '.pdf')) == verified['sha256']
            assert destination in verified['named_destinations']
            uri = BASE + 'archive/files/' + identifier + '.pdf#' + fragment
            page.delete_link(link)
            page.insert_link({'kind': fitz.LINK_URI, 'from': link['from'], 'uri': uri})
            rewritten.append({'page': index + 1, 'uri': uri, 'destination_verified': True})
    assert len(rewritten) == 14
    assert [(x['page'], x['uri']) for x in rewritten] == [(x['page'], x['uri']) for x in proof['links']]
    appendix = document.new_page(width=595.276, height=841.89)
    appendix.insert_font(fontname='PublicArchive', fontfile=str(added_font))
    assert appendix.insert_textbox(fitz.Rect(55, 58, 540, 110), 'L024 · 공개판 안내와 확인 범위',
                                  fontname='PublicArchive', fontsize=19, color=(.08, .21, .29)) >= 0
    assert appendix.insert_textbox(fitz.Rect(55, 119, 540, 785), disclosure, fontname='PublicArchive',
                                  fontsize=10.1, lineheight=1.28, color=(.12, .20, .25)) >= 0, 'Public scope page overflows'
    box = appendix.search_for('infant83.io/AI_Tech_Review/lectures/classiq-qae-onboarding/')[0]
    appendix.insert_link({'kind': fitz.LINK_URI, 'from': box, 'uri': BASE + 'lectures/classiq-qae-onboarding/'})
    document.set_metadata({'title': 'Classiq QAE L024 · ' + TITLE + ' · 공개 보관본',
                           'author': '김현중', 'creator': 'Agentic Tech Review Letters (ATRL); OpenAI Codex-assisted archive',
                           'subject': 'Independent Korean study notes; QUBO, Ising, penalties and recovery of feasible optima; public edition 2026-12-03',
                           'keywords': '', 'producer': '', 'creationDate': '', 'modDate': ''})
    document.del_xml_metadata()
    document.xref_set_key(document.pdf_catalog(), 'OpenAction', 'null')
    document.update_object(document.pdf_catalog(), re.sub(r'\s*/OpenAction\s+null\b', '', document.xref_object(document.pdf_catalog())))
    # Source font streams stay intact. Only the one newly embedded font was
    # subset above; global CFF rewriting is unnecessary for source preservation.
    candidate = args.qa_dir / 'public-candidate.pdf'
    document.save(candidate, garbage=4, deflate=True, clean=False)
    final = fitz.open(candidate)
    assert len(final) == 22
    assert shared.named_destinations(final) == original_names
    assert final.get_toc() == original_toc
    assert shared.internal_link_signature(final) == original_internal
    characters_preserved, pixels_preserved = [], []
    for index, page in enumerate(final):
        rendered = shared.raster(page, 1.5)
        rendered.save(args.qa_dir / f'L024-page-{index + 1:02d}.png')
        if index >= 21:
            continue
        assert shared.outside_characters(original[index], regions[index]) == shared.outside_characters(page, regions[index]), ('Character change', index + 1)
        characters_preserved.append(index + 1)
        before = Image.open(args.source_render_dir / f'page-{index + 1:02d}.png').convert('RGB')
        assert before.size == rendered.size
        difference = ImageChops.difference(before, rendered)
        mask = ImageDraw.Draw(difference)
        for x0, y0, x1, y1 in regions[index]:
            mask.rectangle((math.floor(x0 * 1.5) - 3, math.floor(y0 * 1.5) - 3,
                            math.ceil(x1 * 1.5) + 3, math.ceil(y1 * 1.5) + 3), fill='black')
        assert difference.getbbox() is None, ('Unexpected rendering change', index + 1, difference.getbbox())
        pixels_preserved.append(index + 1)
    final_uris = Counter(link['uri'] for page in final for link in page.get_links() if 'uri' in link)
    expected_uris = Counter(original_uris) + Counter(link['uri'] for link in rewritten)
    expected_uris[BASE + 'lectures/classiq-qae-onboarding/'] += 1
    assert final_uris == expected_uris
    objects = '\n'.join(final.xref_object(number) for number in range(1, final.xref_length()))
    text = '\n'.join(page.get_text() for page in final)
    actions = {key: len(re.findall(pattern, objects)) for key, pattern in shared.ACTION_PATTERNS.items()}
    assert not any(actions.values()) and final.embfile_count() == 0
    assert not re.search(r'/(?:Users|home|private)/|mailto:|chatgpt\.com/share/|working/|raw/academic_originals|review/academic_sources\.json|raw/classiq_access_map_v1\.json', objects + text)
    assert not re.search(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', objects + text)
    assert not final.metadata.get('creationDate') and not final.metadata.get('modDate')
    assert not final.metadata.get('producer') and not final.metadata.get('keywords') and not final.get_xml_metadata()
    assert '\ufffd' not in text
    # The source TeX's tall matrix delimiters include control-code mappings.
    # Preserve their original, visually checked glyphs; reject new controls.
    control = lambda pages: Counter(char for page in pages for char in page.get_text()
                                    if ord(char) < 32 and char not in '\n\r\t')
    original_controls = control(original)
    assert control([final[index] for index in range(21)]) == original_controls
    appended = final[21].get_text()
    assert not any(ord(char) < 32 and char not in '\n\r\t' for char in appended)
    assert '\u2011' not in appended and '\u00a0' not in appended
    assert str(science['check_groups']) in appended and '26개' in appended
    fonts = []
    for xref in sorted({row[0] for page in final for row in page.get_fonts(full=True)}):
        name, extension, kind, data = final.extract_font(xref)
        assert data, ('Nonembedded font', name)
        fonts.append({'name': name, 'type': kind, 'format': extension, 'embedded_bytes': len(data)})
    font_signature = lambda doc: Counter((name, extension, kind, hashlib.sha256(data).hexdigest())
        for name, extension, kind, data in
        [doc.extract_font(xref) for xref in {row[0] for page in doc for row in page.get_fonts(full=True)}])
    original_font_signatures = font_signature(original)
    assert not original_font_signatures - font_signature(final), 'Source font stream changed'
    assert len(original_font_signatures) == 18
    assert len({name for name in original_names if name.startswith('L024-DEF-')}) == 40
    # Keep this candidate private until all 22 rendered pages have been viewed.
    # The publication integrator freezes the exact reviewed bytes separately.
    record = {'unit': 'L024', 'date': EDITION_DATE, 'title': TITLE, 'source_pages': 21, 'public_pages': 22,
              'source_edition': 'v1.0', 'source_edition_verified_against_private_intake': True,
              'public_sha256': shared.sha256(candidate), 'public_bytes': candidate.stat().st_size, 'file': output.name,
              'redaction_and_added_regions': {str(index + 1): boxes for index, boxes in regions.items() if boxes},
              'educational_page_edits': ['Internal source-resource pointers and prerequisite location wording neutralized; mathematics, diagrams, questions, answers and bibliographic facts preserved.'],
              'actual_physical_page_roles': {'exercises': 17, 'answers': 18, 'glossary': [19, 20], 'references': 21},
              'glossary_named_destinations_preserved': 40,
              'original_generic_SCM_AMS_ADF_definitions_preserved': True,
              'rewritten_links': rewritten, 'unchanged_original_page_regions_pixel_equal': True,
              'original_source_renders_reused': True, 'prerequisite_HTTPS_bytes_exact_local_public_match': True, 'current_build_pages_freshly_rendered': list(range(1, 23)),
              'original_page_characters_outside_edits_preserved': characters_preserved,
              'source_pages_pixel_compared': pixels_preserved, 'internal_named_destinations_preserved': len(original_names),
              'outline_entries_preserved': len(original_toc), 'internal_link_annotations_preserved': len(original_internal),
              'original_public_uris_preserved': len(original_uris), 'embedded_files': 0, 'launch_or_script_actions': 0,
              'action_scan': actions, 'fonts_embedded': fonts,
              'new_embedded_font_bytes': added_font.stat().st_size,
              'new_font_scope': 'One static TrueType subset, unique PostScript name, shared by all new text; no Cmap mutation.',
              'original_source_font_streams_preserved': sum(original_font_signatures.values()),
              'metadata_review': {'title': final.metadata['title'], 'source_metadata_dates_removed': True,
                                  'source_subject_genericized': True, 'source_producer_removed': True,
                                  'source_keywords_removed': True, 'xmp_removed': True, 'unsafe_actions': 0,
                                  'private_contacts_and_paths_found': False, 'new_null_glyph_characters': 0,
                                  'original_TeX_control_mappings_preserved': {str(ord(c)): n for c, n in original_controls.items()},
                                  'appended_disclosure_control_characters': 0}}
    report = {'date': EDITION_DATE, 'status': 'AWAITING_FINAL_INDIVIDUAL_VISUAL_REVIEW', 'units': [record],
              'source_zip_in_public_bundle': False, 'original_validation_suite_rerun': False,
              'original_checks_recorded': 26, 'independent_selected_classical_checks': science['check_groups'],
              'independent_classical_check_scope': execution,
              'independent_arithmetic': science['arithmetic'], 'independent_exact_rational_checks': science['exact_rational_checks'],
              'independent_maximum_identity_residual': science['maximum_identity_residual'], 'independent_tolerance': science['tolerance'], 'source_author_model_provenance': original_models,
              'source_author_model_scope': 'Retrospective comparison of preserved authoring-turn settings; no current-default or source-reviewer inference.',
              'archival_model_provenance': archival_models,
              'public_preparation_scope': 'Explicit prose-pointer neutralization, educational preservation, metadata and link cleanup, saved-model disclosure, appended scope and full-page rendering.'}
    (args.qa_dir / 'pdf-build-qa.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'unit': 'L024', 'pages': 22, 'sha256': record['public_sha256'],
                      'public_bytes': record['public_bytes'], 'named_destinations': len(original_names),
                      'rewritten_links': len(rewritten), 'status': report['status']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
