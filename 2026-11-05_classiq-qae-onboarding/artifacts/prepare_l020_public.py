# -*- coding: utf-8 -*-
"""Prepare the reviewed public L020 edition without regenerating its education.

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

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
IDENTIFIER = '2026-11-29-classiq-qae-l020-notes-ko'
TITLE = 'Hamiltonian을 유니터리의 블록에 넣으면 무엇을 얻는가'
EDITION_DATE = '2026-11-29'
BASE = 'https://infant83.io/AI_Tech_Review/'
PREVIOUS = {
    '2026-11-13_Classiq_QAE_Lecture07_KO_v1.pdf': '2026-11-13-classiq-qae-l007-notes-ko',
    '2026-11-21_Classiq_QAE_Lecture12_KO_v1.pdf': '2026-11-21-classiq-qae-l012-notes-ko',
    '2026-11-27_Classiq_QAE_Lecture18_KO_v1.pdf': '2026-11-27-classiq-qae-l018-notes-ko',
    '2026-11-28_Classiq_QAE_Lecture19_KO_v1.pdf': '2026-11-28-classiq-qae-l019-notes-ko',
}

# Only prose that points to the original package or delivery is neutralized.
# Equations, figures, exercise/answer content and bibliographic facts stay intact.
NEUTRALIZATIONS = [
    (1, [[357.25, 744.50, 416.05, 756.70]],
     [([357.49, 754.085], '원판 Python', 10.5)]),
    (16, [[400.55, 539.80, 524.80, 550.98], [70.45, 552.71, 524.80, 564.05]],
     [([400.81, 548.577], '해설은 다음 쪽에 있으며,', 9.96),
      ([70.731, 561.489], '원판 재현 자료와 공개판 검산 범위는 마지막 쪽에서 구분한다.', 9.96)]),
    (17, [[89.90, 496.90, 535.98, 509.40]],
     [([90.31, 506.516], '원 작성 검산 코드는 Python 표준 라이브러리만으로 모든 행렬과 다항식을 계산한다.', 10.4)]),
    (21, [[59.28, 109.70, 535.99, 122.00], [59.28, 124.35, 535.99, 136.65]],
     [([59.528, 119.34], '구별한다. 상세 판본·파일 SHA·접근 범위는 원 작성 출처 검토 기록에 남겼다.', 10.2),
      ([59.528, 133.973], '제3자 전체 논문·공식 notebook 원본은 로컬에 보존하며 원판 재현 자료에 넣지 않았다.', 10.2)]),
    (21, [[257.58, 632.40, 535.99, 644.50]],
     [([257.861, 641.973], '고전 검산 코드와 결과', 10.9)]),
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
            value = 'ATRLArchiveSansL020' if name.nameID == 6 else 'ATRL Archive Sans L020'
            name.string = value.encode(name.getEncoding())
    font.save(output)
    prepared = fitz.Font(fontfile=str(output))
    assert all(prepared.has_glyph(char) for char in wanted)


def appendix_text(science, original_text, archival_text):
    count = science['check_groups']
    maximum = science['maximum_dense_dimension']
    residual = format(science['maximum_identity_entry_or_vector_residual'], '.4e')
    tolerance = format(science['tolerance'], '.0e')
    return (
        'Agentic Tech Review Letters (ATRL) · 공개 보관본 · 2026-11-29\n'
        '책임 편집자 김현중 · AI 보조 OpenAI Codex\n\n'
        '자료 성격과 보존\n공개 교재·논문·공식 문서에 근거한 한국어 독립 학습 과정이다. '
        'Classiq 공식 교육·인증이나 Classiq의 감수를 받은 자료로 표시하지 않는다. '
        'QAE는 Quantum Application Engineer다. 원판 v1.0 교육22쪽의 수식·자체 도식·문제8개·해설·'
        '용어44개·문헌6개와 원래 쪽번호를 보존했다. 빈 표지에 공개판 안내를 더하고, '
        '자료 전달·내부 파일명만 일반 독자용 표현으로 정리했다. 선수 파일 링크16개는 기존 공개 PDF의 '
        '확인한 정의 목적지로 바꾸었다.\n'
        '원판의 첨부 코드·결과·ZIP·출처 검토 기록을 언급한 문장은 원 작성 자료의 기록이다. '
        '이 공개 묶음에 원판 재현 ZIP·개인 메일·수집 논문 전체·운영 파일·검수 화면을 포함하지 않는다. '
        '이번 별도 검산 코드와 결과는 시리즈의 검증 자료에서 구별해 제공한다.\n\n'
        '원 작성 수행과 이번 검산\n원판의 난수·샷 없는27개 검사 그룹, Python3.12.14·3.9.6의 결과 대조와 '
        '별도 유리수 Chebyshev·고유값 분해 대조는 원 작성자의 수행 기록이다. 이번 아카이빙에서 그 전체 '
        '프로그램이나 Classiq 예제를 다시 실행한 것으로 세지 않는다. 이번에는 별도 고전 코드의 '
        f'{count}개 명명 조건을 검산했다. 최대{maximum} x {maximum} 행렬에서 PREP·SELECT·블록·후선택·'
        f'반사 보행·Chebyshev·위상 복호와8개 해설을 대조했다. 항등식의 행렬 원소·벡터 잔차 최대{residual}는 '
        f'허용오차{tolerance}보다 작았다. 유한 부동소수 예제이며 모든 입력의 구간 보증이나 일반 복잡도 '
        '정리의 실행 검증이 아니다.\n'
        '원판22쪽과 공개판23쪽을 실제 조판으로 검수하고, 명시한 편집 영역 밖의 문자·전 페이지 픽셀 및 '
        '원래 내부 목적지·공개 URI를 대조했다. SDK import·모델 생성·합성·backend/provider simulator·'
        'QPE/QSP/QSVT 회로·QPU·새 난수 샷·실물 DFT/물성 계산·사람 감수를 실행한 것으로 표시하지 않는다.\n\n'
        '작성·검수 기록\n원판 집필 세션의 보존된 턴설정을 공개 아카이빙 때 소급 대조했다. '
        '다른 원판 감수자의 설정이나 현재 기본값으로 과거 저술 모델을 추정하지 않는다.\n'
        + original_text + '\n'
        '이번 정제·PDF 감수, 별도 과학 감수, 원문·요약·연속성 감수와 통합·등록·발행 역할은 아래 기록으로 '
        '구분한다. 원 교재·논문 전체를 이번에 재독·재현한 것으로 소급 표시하지 않는다.\n'
        + archival_text + '\n\n'
        '학습 입구와 후속 회차\ninfant83.io/AI_Tech_Review/lectures/classiq-qae-onboarding/\n'
        '회차별 공개판과 필기 링크는 같은 목록에 제공한다. 다음 L021 변분·하이브리드 알고리즘은 미발행 '
        '계획이다. 편집·출처 기준: AI Tech Review Editorial Harness 2026.08 · APS 인용 기준 · 과학 설명 준칙'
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
    args = parser.parse_args()
    assert re.fullmatch(r'[0-9a-f]{64}', args.expected_source_sha256)
    assert shared.sha256(args.source) == args.expected_source_sha256
    source_render = json.loads(args.source_render_manifest.read_text())
    visual = json.loads(args.source_visual_review.read_text())
    assert source_render['source_sha256'] == visual['source_pdf_sha256'] == args.expected_source_sha256
    assert source_render['pages'] == 22 and source_render['scale'] == 1.5
    assert visual['status'] == 'PASS' and visual['pages_individually_viewed'] == list(range(1, 23))
    assert set(source_render['image_sha256']) == {f'page-{index:02d}.png' for index in range(1, 23)}
    for name, digest in source_render['image_sha256'].items():
        assert shared.sha256(args.source_render_dir / name) == digest
    science = json.loads(args.science_report.read_text())
    assert science['lesson'] == 'L020' and science['source_author_full_suite_rerun'] is False
    assert science['check_groups'] == science['passed'] == len(science['checks']) == 64 and science['failed'] == 0
    assert all(check['passed'] for check in science['checks'])
    assert science['maximum_dense_dimension'] == 8 and science['tolerance'] == 1e-12
    assert science['random_draws'] == science['shots'] == 0
    assert science['SDK_import_model_synthesis_backend_QPU_physical_executed'] is False
    assert science['maximum_identity_entry_or_vector_residual'] < science['tolerance']
    archival_models, archival_text = shared.model_record(args.ai_provenance)
    original_models, original_text = shared.model_record(args.original_ai_provenance)
    assert {role['role'] for role in archival_models['roles']} == {
        'editing', 'independent-review', 'pdf-production', 'publication-audit', 'scientific-review', 'source-review'}
    assert {role['role'] for role in original_models['roles']} == {'authoring'}
    output = ROOT / 'output/pdf' / (IDENTIFIER + '.pdf')
    if output.exists():
        raise FileExistsError('Preserve the already frozen public PDF; use a new reviewed edition')
    args.qa_dir.mkdir(parents=True, exist_ok=False)
    disclosure = appendix_text(science, original_text, archival_text)
    cover_text = ('공개 보관본 · 2026-11-29\n책임 편집자 김현중 · AI 보조 OpenAI Codex\n'
                  'Agentic Tech Review Letters (ATRL)\n'
                  '원판 교육 내용과 이번 공개 검수의 범위는 마지막 쪽에서 구분한다.')
    assert shared.sha256(args.font) == shared.sha256(args.prose_font), 'Use the same reviewed font for all new text'
    added_font = args.qa_dir / 'added-archive-sans.ttf'
    subset_added_font(args.font,
        disclosure + cover_text + 'L020 · 공개판 안내와 확인 범위' +
        ''.join(text for _, _, inserts in NEUTRALIZATIONS for _, text, _ in inserts), added_font)
    original, document = fitz.open(args.source), fitz.open(args.source)
    assert len(original) == 22
    original_names = shared.named_destinations(original)
    original_toc = original.get_toc()
    original_internal = shared.internal_link_signature(original)
    original_uris = [link['uri'] for page in original for link in page.get_links() if 'uri' in link]
    assert len(original_names) == 235 and len(original_toc) == 18 and len(original_internal) == 88
    assert len(original_uris) == 11
    regions = {index: [] for index in range(22)}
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
            uri = BASE + 'archive/files/' + identifier + '.pdf#' + fragment
            page.delete_link(link)
            page.insert_link({'kind': fitz.LINK_URI, 'from': link['from'], 'uri': uri})
            rewritten.append({'page': index + 1, 'uri': uri, 'destination_verified': True})
    assert len(rewritten) == 16
    appendix = document.new_page(width=595.276, height=841.89)
    appendix.insert_font(fontname='PublicArchive', fontfile=str(added_font))
    assert appendix.insert_textbox(fitz.Rect(55, 58, 540, 110), 'L020 · 공개판 안내와 확인 범위',
                                  fontname='PublicArchive', fontsize=19, color=(.08, .21, .29)) >= 0
    assert appendix.insert_textbox(fitz.Rect(55, 119, 540, 785), disclosure, fontname='PublicArchive',
                                  fontsize=10.1, lineheight=1.28, color=(.12, .20, .25)) >= 0, 'Public scope page overflows'
    box = appendix.search_for('infant83.io/AI_Tech_Review/lectures/classiq-qae-onboarding/')[0]
    appendix.insert_link({'kind': fitz.LINK_URI, 'from': box, 'uri': BASE + 'lectures/classiq-qae-onboarding/'})
    document.set_metadata({'title': 'Classiq QAE L020 · ' + TITLE + ' · 공개 보관본',
                           'author': '김현중', 'creator': 'Agentic Tech Review Letters (ATRL); OpenAI Codex-assisted archive',
                           'subject': 'Independent Korean study notes; Block encoding, LCU and qubitization; public edition 2026-11-29',
                           'keywords': '', 'producer': '', 'creationDate': '', 'modDate': ''})
    document.del_xml_metadata()
    document.xref_set_key(document.pdf_catalog(), 'OpenAction', 'null')
    document.update_object(document.pdf_catalog(), re.sub(r'\s*/OpenAction\s+null\b', '', document.xref_object(document.pdf_catalog())))
    # Source font streams stay intact. Only the one newly embedded font was
    # subset above; global CFF rewriting is unnecessary for source preservation.
    candidate = args.qa_dir / 'public-candidate.pdf'
    document.save(candidate, garbage=4, deflate=True, clean=False)
    final = fitz.open(candidate)
    assert len(final) == 23
    assert shared.named_destinations(final) == original_names
    assert final.get_toc() == original_toc
    assert shared.internal_link_signature(final) == original_internal
    characters_preserved, pixels_preserved = [], []
    for index, page in enumerate(final):
        rendered = shared.raster(page, 1.5)
        rendered.save(args.qa_dir / f'L020-page-{index + 1:02d}.png')
        if index >= 22:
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
    assert not re.search(r'/(?:Users|home|private)/|mailto:|chatgpt\.com/share/|working/', objects + text)
    assert not re.search(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', objects + text)
    assert not final.metadata.get('creationDate') and not final.metadata.get('modDate')
    assert not final.metadata.get('producer') and not final.metadata.get('keywords') and not final.get_xml_metadata()
    assert '\ufffd' not in text
    # The source TeX's tall matrix delimiters include control-code mappings.
    # Preserve their original, visually checked glyphs; reject new controls.
    control = lambda pages: Counter(char for page in pages for char in page.get_text()
                                    if ord(char) < 32 and char not in '\n\r\t')
    original_controls = control(original)
    assert control([final[index] for index in range(22)]) == original_controls
    appended = final[22].get_text()
    assert not any(ord(char) < 32 and char not in '\n\r\t' for char in appended)
    assert '\u2011' not in appended and '\u00a0' not in appended
    assert '64개' in appended and '27개' in appended and '1.7764e-15' in appended and '1e-12' in appended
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
    # Keep this candidate private until all 23 rendered pages have been viewed.
    # The publication integrator freezes the exact reviewed bytes separately.
    record = {'unit': 'L020', 'date': EDITION_DATE, 'title': TITLE, 'source_pages': 22, 'public_pages': 23,
              'source_edition': 'v1.0', 'source_edition_verified_against_private_intake': True,
              'public_sha256': shared.sha256(candidate), 'public_bytes': candidate.stat().st_size, 'file': output.name,
              'redaction_and_added_regions': {str(index + 1): boxes for index, boxes in regions.items() if boxes},
              'educational_page_edits': ['Original resource and delivery pointers neutralized; mathematics, diagrams, questions, answers and bibliographic facts preserved.'],
              'original_generic_SCM_AMS_ADF_definitions_preserved': True,
              'rewritten_links': rewritten, 'unchanged_original_page_regions_pixel_equal': True,
              'original_source_renders_reused': True, 'current_build_pages_freshly_rendered': list(range(1, 24)),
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
              'original_checks_recorded': 27, 'independent_selected_classical_checks': science['check_groups'],
              'independent_classical_check_scope': science['scope'], 'source_author_model_provenance': original_models,
              'source_author_model_scope': 'Retrospective comparison of preserved authoring-turn settings; no current-default or source-reviewer inference.',
              'archival_model_provenance': archival_models,
              'public_preparation_scope': 'Explicit prose-pointer neutralization, educational preservation, metadata and link cleanup, saved-model disclosure, appended scope and full-page rendering.'}
    (args.qa_dir / 'pdf-build-qa.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'unit': 'L020', 'pages': 23, 'sha256': record['public_sha256'],
                      'public_bytes': record['public_bytes'], 'named_destinations': len(original_names),
                      'rewritten_links': len(rewritten), 'status': report['status']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
