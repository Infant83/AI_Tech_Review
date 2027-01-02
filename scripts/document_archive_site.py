"""Build a public library from reviewed PDFs and official external book links."""
from __future__ import annotations

import hashlib
import html
import json
import posixpath
import re
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlencode

try:
    from .dqe_lab_registry import DQE_BUNDLES
    from .dqe_topics import CARD_TITLES
    from .dqe_directory import byline, deferred_asset, directory as dqe_directory, topic_info
    from .briefing_site import render_briefings, validate_briefings, calendar_data_bytes, calendar_assets
    from .archive_documents import project_briefing_documents, briefing_pdf_variants
    from .briefing_routes import BRIEFING_SERIES
    from .site_search import search_head, search_form, search_results, search_script
    from .listing_pagination import page_count, page_path, page_prefix, page_directory, page_slice, pagination, pagination_script
    from .site_brand import SITE_NAME, SITE_STYLES_VERSION, render_brand_link, current_source_title
except ImportError:
    from dqe_lab_registry import DQE_BUNDLES
    from dqe_topics import CARD_TITLES
    from dqe_directory import byline, deferred_asset, directory as dqe_directory, topic_info
    from briefing_site import render_briefings, validate_briefings, calendar_data_bytes, calendar_assets
    from archive_documents import project_briefing_documents, briefing_pdf_variants
    from briefing_routes import BRIEFING_SERIES
    from site_search import search_head, search_form, search_results, search_script
    from listing_pagination import page_count, page_path, page_prefix, page_directory, page_slice, pagination, pagination_script
    from site_brand import SITE_NAME, SITE_STYLES_VERSION, render_brand_link, current_source_title

SERIES = {
    "daily-quantum": ("Daily Quantum Review", "Daily Quantum Review"),
    "daily-research": ("Daily Research Brief", "Daily Research Brief"),
    "daily-quantum-exercise": ("Daily Quantum Exercise", "Daily Quantum Exercise"),
    "weekly-review": ("주간 리뷰", "Weekly reviews"),
    "article": ("수시 아티클", "Articles"),
    "lecture-notes": ("렉처 노트", "Lecture notes"),
    "external-book": ("외부 서적", "External books"),
}
LIBRARY_ASSET_VERSION = "20261114-exercises"

# The shared reader is application code, not a course or an article. Never copy
# a source directory recursively: it may also contain tests or private notes.
LECTURE_READER_SOURCE = Path(__file__).resolve().parents[1] / ".automation/lecture-reader"
LECTURE_READER_HREF = "lectures/reader/"
LECTURE_READER_FILES = (
    "index.html", "reader.css", "reader.mjs", "ink-core.mjs", "storage.mjs",
    "cloud.mjs", "cloud-core.mjs", "cloud.css", "editions.mjs", "pdf-navigation.mjs",
)

# Reviewed, self-contained study sites. Never discover or copy a topic folder.
LECTURE_BUNDLES = {
    **DQE_BUNDLES,
    "2026-12-21-color-code-pipe-diagrams-ko": {
        "source": "2026-12-21_color-code-pipe-diagrams/dist",
        "href": "lectures/color-code-pipe-diagrams/",
        "standalone_translation": "2026-12-21-color-code-pipe-diagrams-en",
        "files": (
            "index.html", "en/index.html", "notes.pdf", "en/notes.pdf", "hero.webp", "review.css",
            "figures/codes-ko.svg", "figures/codes-en.svg", "figures/merge-ko.svg", "figures/merge-en.svg",
            "figures/move-ko.svg", "figures/move-en.svg", "figures/zx-ko.svg", "figures/zx-en.svg",
            "figures/cost-ko.svg", "figures/cost-en.svg",
        ),
    },
    "2026-11-27-photonic-fault-tolerant-computing-notes-ko": {
        "source": "2026-11-27_photonic-fault-tolerant-computing/dist",
        "href": "lectures/photonic-fault-tolerant-computing/",
        "unit_registry": "unit-registry.json",
        "start_anchor": "study-guide",
        "navigation": (("study-guide", "학습 안내"), ("units", "단계별 학습"), ("references", "출처와 검토 범위")),
        "publication_note": (
            "2026-11-27 · 책임 편집자 김현중 · AI 보조 OpenAI Codex. "
            "편집부(AEDAUT)의 root가 수신·등록·발행을 통합하고, ftqc_pdf가 통합본과 단계별 공개 PDF의 보존·전체 조판·링크·메타데이터를 검수했다. "
            "ftqc_science가 전체 원고의 유도·문제·참고문헌과 선택한 고전 계산을 별도 검토했다. "
            "원판 제작의 94개 검사를 이번 아카이빙에서 재실행하지 않았으며 SDK·QPU·실물 실험과 사람의 문장별 감수도 수행하지 않았다. "
            "영문 입구는 한국어 PDF의 안내다."
        ),
        "files": (
            "index.html", "en/index.html", "notes.css", "notes.pdf", "unit-registry.json",
            "2026-11-27-photonic-fault-tolerant-computing-l001-notes-ko.pdf",
            "2026-11-27-photonic-fault-tolerant-computing-l002-notes-ko.pdf",
            "2026-11-27-photonic-fault-tolerant-computing-l003-notes-ko.pdf",
            "2026-11-27-photonic-fault-tolerant-computing-l004-notes-ko.pdf",
            "2026-11-27-photonic-fault-tolerant-computing-l005-notes-ko.pdf",
            "2026-11-27-photonic-fault-tolerant-computing-l006-notes-ko.pdf",
            "2026-11-27-photonic-fault-tolerant-computing-l007-notes-ko.pdf",
        ),
    },
    "2026-11-05-classiq-qae-l003-notes-ko": {
        "source": "2026-11-05_classiq-qae-onboarding/dist",
        "href": "lectures/classiq-qae-onboarding/",
        "unit_registry": "unit-registry.json",
        "start_anchor": "study-guide",
        "navigation": (("study-guide", "학습 안내"), ("units", "회차별 학습"), ("practice", "별도 재계산"), ("references", "출처")),
        "publication_note": (
            "2026-12-21 · 책임 편집자 김현중 · AI 보조 OpenAI Codex. "
            "L001–L003의 공개판 정제·20조건 부분검산은 public_pdf_qa/auth_audit의 기존 작업이다. "
            "L004의 공개판 보존·개인정보·링크·전체 조판 검수는 qae_l004_public이, 등록·발행 통합은 root가 담당했다. "
            "L005의 같은 공개판 검수는 qae_l005_public이, 핵심 통계 유도·일부 수치의 별도 검토는 qae_l005_science가 맡았다. "
            "L006의 공개판 검수는 qae_l006_public이, 변분·최적화·선택 편향의 유도와 일부 고전 계산 검토는 qae_l006_science가 맡았다. "
            "L007의 공개판 검수는 qae_l007_public이, 오라클·Grover·전체 비용의 논증과 일부 고전 계산 검토는 qae_l007_science가 맡았다. "
            "L008의 공개판 검수는 qae_l008_public이, Bell 상태·출력 검증의 유도와 일부 고전 계산·공식 SDK 문서 대조는 qae_l008_science가 맡았다. "
            "L009의 공개판 검수는 qae_l009_public이, 자료형·수 표현·오차 예산의 유도와 일부 고전 계산·공식 문서 대조는 qae_l009_science가 맡았다. "
            "L010의 공개판 검수는 qae_l010_public이, 가역 산술·역계산·비교·정밀도의 논증과 일부 고전 계산·공식 문서 대조는 qae_l010_science가 맡았다. "
            "L011의 공개판 검수는 qae_l011_public이, 중첩 제어·위상·역연산·작업공간 정리의 논증과 일부 고전 계산·공식 문서 대조는 qae_l011_science가 맡았다. "
            "L012의 공개판 검수는 qae_l012_public이, 상태 준비·진폭·혼합상태·오차 예산의 논증과 일부 고전 계산·공식 문서 대조는 qae_l012_science가 맡았다. "
            "L013의 공개판 검수는 qae_l013_public이, 함수 조합·입출력 조건과 일부 고전 계산·공식 응용 예제 대조는 qae_l012_science가 맡았다. "
            "L014의 공개판 검수는 qae_l014_public이, 합성·제약·회로 자원의 논증과 일부 고전 계산·공식 문서 대조는 qae_l014_science가 맡았다. "
            "L015 v1.1의 공개판 검수는 qae_l015_public이, 이상 상태·잡음·유한 샷·재현성의 논증과 별도 고전 계산·공식 문서 대조는 qae_l015_science가 맡았다. "
            "L016의 공개판 검수는 l016_pdf가, 오라클·진폭 증폭·반복 수·비용의 논증과 별도 고전 계산·공식 출처 대조는 l016_science가 맡았다. "
            "L017의 공개판 검수는 l017_pdf가, 진폭 추정·신뢰구간·전체 비용의 논증과 별도33조건 고전 계산·공식 출처 대조는 l017_science가 맡았다. "
            "L018의 공개판 검수는 l018_pdf가, QFT·위상 추정·에너지 복원의 논증과 별도38조건 고전 계산·공식 출처 대조는 l018_science가 맡았다. "
            "L019의 공개판 검수는 qae_l019_pdf가, 시간발전·Trotter 분해·보존량과 별도40조건 고전 계산·공식 출처 대조는 qae_l019_science가 맡았다. "
            "L020의 공개판 검수는 qae_l020_pdf가, LCU·반사 보행·코사인 복호와 별도64조건 고전 계산·원출처 대조는 qae_l020_science가 맡았다. "
            "L021의 이번 공개판 검수는 qae_l020_pdf가, 변분 에너지·기울기·선택 편향과 별도101조건 고전 계산·원출처 대조는 qae_l020_science가 맡았다. "
            "L022의 공개판 검수는 qae_l022_pdf가, HHL 해 상태·Poisson 선형계와 별도 고전 검산·원출처 대조는 qae_l022_science가 맡았다. "
            "L023의 공개판 검수는 qae_l022_pdf가, 고객 요구 정식화·가능해·품질 경계와 별도91조건의 정확 유리수·정수 검산은 qae_l022_science가 맡았다. "
            "L023 입구·bundle 코드는 qae_poll_delta가 작성하고 root가 별도 검토와 등록·발행 통합을 담당한다. "
            "L024의 공개판 준비와 전체 조판 검수는 qae_l024_pdf가, QUBO·Ising 에너지·벌점·복호의 논증과 별도 고전 검산은 qae_l024_science가 맡았다. "
            "qae_l024_bundle은 한영 소개와 회차 선택 화면을 준비하고 root가 등록·발행을 통합한다. "
            "L025의 공개판 검수는 qae_l024_pdf가, 한영 소개와 등록 원본은 qae_l024_bundle이 담당했다. root는 단일 간선·삼각형·경로·정사각형의 QAOA 결과를 별도 검산하고 등록·발행을 통합했다. 별도 텍스트 감수에서 문제와 해설 8쌍, 수식 표기, 그림 두 점과 각각의 출처를 대조했다. "
            "L026 원고 감수에서 문제와 해설 8쌍, 용어 47개와 두 그림을 대조했다. 편집부는 공개판과 선수 링크를 검수하고 한영 소개를 정리했다. 원 작성자의 25개 검사와 별도로 Python 표준 라이브러리의 75개 조건을 검산했다. "
            "L027 원고 감수에서 문제·해설 8쌍과 두 그림의 원본을 대조했다. 편집부는 공개판과 선수 링크를 검수하고 한영 소개를 정리했다. 원 작성자의 25개 검사와 별도로 네 비트 확률·기록된 횟수의 집계·신뢰구간·성공 예산 30개 조건을 확인했다. "
            "L028 공개판과 선수 링크를 검수하고 공급망 예제의 한영 소개를 정리했다. 정수·유리수 32개 조건을 별도로 검산해 원 작성자의 26개 검사와 구분했다. "
            "L029 공개판과 선수 링크를 검수하고 한영 소개를 정리했다. 차량 경로와 상차 일정, 최적성 하한·상한, 이진 벌점에서 정확한 정수·유리수 조건 33개를 별도로 검산해 원 작성자의 검사 26개와 구분했다. "
            "L030은 가격과 배송 서비스 시간이 달라지는 네 시나리오에서 재고 선구매와 초과근무 허가 예약이 평균비용과 꼬리비용에 미치는 영향을 살핀다. "
            "L031은 두 기간 이항모형의 복제로 위험중립 확률과 옵션 가격을 구하고, 고전 Monte Carlo와 제어변량의 표본 오차를 비교한다. "
            "L032는 네 상태의 지급액을 측정 확률로 인코딩하고, 유한 위상 격자에서 얻는 추정값을 원래 금액으로 복원한다. "
            "L033은 로그정규 모형의 콜 가격을 유도하고, 분포 절단·확률표 정규화·진폭 추정 확률의 금액 복원과 오차 예산을 살핀다. "
            "L034는 손실 분위수와 임계 원자 일부를 포함하는 기대초과손실, 볼록 목적함수와 금액 오차 예산을 다루며 한국어·영어 PDF를 제공한다. "
            "L035는 세 자산의 등식 제약과 공매도 금지 모형을 비교하고, HHL 상태에서 비중의 부호·크기를 복원해 원래 예산과 수익률을 검증한다. "
            "L036은 가상 금융 고객의 정수 주문·손실 확률·가격 계산을 다루고, 벌점·사건 경계·확률 법칙·오차와 전체 비용을 인수 조건에 연결한다. "
            "L037은 최소 기저 수소 분자의 RHF·FCI와 궤도·총에너지를 비교하고, 전자수·대칭·해밀토니안·상수항이 일치하는 비교 기준을 살핀다. "
            "L038은 고정핵 HeH⁺의 궤도 겹침을 반영해 전자 수를 복원하고 Classiq에 넘길 적분의 계수와 순서를 살핀다. "
            "L039는 고정핵 HeH⁺의 네 행렬식으로 에너지 고유상태를 구하고 총스핀으로 두 번째 준위의 삼중항과 첫 들뜬 단일항을 구별한다. "
            "L040은 요르단–비그너 변환으로 전자 수별 최저 에너지를 비교하고 두 스핀 패리티를 고정해 목표 공간의 네 준위를 두 큐비트에 남긴다. "
            "Agentic Tech Review Letters(ATRL)가 독립적으로 집필한 학습 자료다. 공개판을 준비할 때 원판의 검증 절차 전체를 다시 실행하지는 않았다. "
            "L034는 한국어·영어 PDF를 선택할 수 있으며 나머지 회차는 한국어 PDF다."
        ),
        "files": (
            "index.html", "en/index.html", "notes.css", "notes.pdf", "unit-registry.json",
            "2026-11-01-classiq-qae-l001-notes-ko.pdf",
            "2026-11-03-classiq-qae-l002-notes-ko.pdf",
            "2026-11-05-classiq-qae-l003-notes-ko.pdf",
            "2026-11-07-classiq-qae-l004-notes-ko.pdf",
            "2026-11-09-classiq-qae-l005-notes-ko.pdf",
            "2026-11-11-classiq-qae-l006-notes-ko.pdf",
            "2026-11-13-classiq-qae-l007-notes-ko.pdf",
            "2026-11-16-classiq-qae-l008-notes-ko.pdf",
            "2026-11-17-classiq-qae-l009-notes-ko.pdf",
            "2026-11-19-classiq-qae-l010-notes-ko.pdf",
            "2026-11-20-classiq-qae-l011-notes-ko.pdf",
            "2026-11-21-classiq-qae-l012-notes-ko.pdf",
            "2026-11-22-classiq-qae-l013-notes-ko.pdf",
            "2026-11-23-classiq-qae-l014-notes-ko.pdf",
            "2026-11-24-classiq-qae-l015-notes-ko.pdf",
            "2026-11-25-classiq-qae-l016-notes-ko.pdf",
            "2026-11-26-classiq-qae-l017-notes-ko.pdf",
            "2026-11-27-classiq-qae-l018-notes-ko.pdf",
            "2026-11-28-classiq-qae-l019-notes-ko.pdf",
            "2026-11-29-classiq-qae-l020-notes-ko.pdf",
            "2026-11-30-classiq-qae-l021-notes-ko.pdf",
            "2026-12-01-classiq-qae-l022-notes-ko.pdf",
            "2026-12-02-classiq-qae-l023-notes-ko.pdf",
            "2026-12-03-classiq-qae-l024-notes-ko.pdf",
            "2026-12-04-classiq-qae-l025-notes-ko.pdf",
            "2026-12-05-classiq-qae-l026-notes-ko.pdf",
            "2026-12-06-classiq-qae-l027-notes-ko.pdf",
            "2026-12-07-classiq-qae-l028-notes-ko.pdf",
            "2026-12-08-classiq-qae-l029-notes-ko.pdf",
            "2026-12-14-classiq-qae-l030-notes-ko.pdf",
            "2026-12-15-classiq-qae-l031-notes-ko.pdf",
            "2026-12-16-classiq-qae-l032-notes-ko.pdf",
            "2026-12-17-classiq-qae-l033-notes-ko.pdf",
            "2026-12-18-classiq-qae-l034-notes-ko.pdf",
            "2026-12-18-classiq-qae-l034-notes-en.pdf",
            "2026-12-19-classiq-qae-l035-notes-ko.pdf",
            "2026-12-20-classiq-qae-l036-notes-ko.pdf",
            "2026-12-21-classiq-qae-l037-notes-ko.pdf",
            "2026-12-22-classiq-qae-l038-notes-ko.pdf",
            "2026-12-23-classiq-qae-l039-notes-ko.pdf",
            "2026-12-24-classiq-qae-l040-notes-ko.pdf",
            "2026-12-25-classiq-qae-l041-notes-ko.pdf",
            "2026-12-26-classiq-qae-l042-notes-ko.pdf",
            "2026-12-27-classiq-qae-l043-notes-ko.pdf",
            "2026-12-28-classiq-qae-l044-notes-ko.pdf",
            "2026-12-29-classiq-qae-l045-notes-ko.pdf",
            "2026-12-30-classiq-qae-l046-notes-ko.pdf",
            "2026-12-31-classiq-qae-l047-notes-ko.pdf",
            "2027-01-01-classiq-qae-l048-notes-ko.pdf",
            "2027-01-02-classiq-qae-l049-notes-ko.pdf",
            "labs/reference_checks.py", "labs/results/reference-checks.json",
            "labs/recompute_l020.py", "labs/results/l020-independent-classical-checks.json",
            "labs/recompute_l021.py", "labs/results/l021-independent-classical-checks.json",
            "labs/recompute_l022.py", "labs/results/l022-independent-classical-checks.json",
            "labs/recompute_l023.py", "labs/results/l023-independent-classical-checks.json",
            "labs/recompute_l024.py", "labs/results/l024-independent-classical-checks.json",
            "labs/recompute_l025.py", "labs/results/l025-independent-classical-checks.json",
            "labs/recompute_l026.py", "labs/results/l026-independent-classical-checks.json",
            "labs/recompute_l027.py", "labs/recompute_l027_input.json",
            "labs/results/l027-independent-classical-checks.json",
            "labs/recompute_l028.py", "labs/results/l028-independent-classical-checks.json",
            "labs/recompute_l029.py", "labs/results/l029-independent-classical-checks.json",
            "labs/recompute_l030.py", "labs/results/l030-independent-classical-checks.json",
            "labs/recompute_l031.py", "labs/results/l031-independent-classical-checks.json",
            "labs/recompute_l032.py", "labs/results/l032-independent-classical-checks.json",
            "labs/recompute_l033.py", "labs/results/l033-independent-classical-checks.json",
            "labs/recompute_l034.py", "labs/results/l034-independent-classical-checks.json",
            "labs/recompute_l035.py", "labs/results/l035-independent-classical-checks.json",
            "labs/recompute_l036.py", "labs/results/l036-independent-classical-checks.json",
            "labs/recompute_l037.py", "labs/results/l037-independent-classical-checks.json",
            "labs/recompute_l038.py", "labs/results/l038-independent-classical-checks.json",
            "labs/recompute_l039.py", "labs/results/l039-independent-classical-checks.json",
            "labs/recompute_l040.py", "labs/results/l040-independent-classical-checks.json",
            "labs/recompute_l041.py", "labs/results/l041-independent-classical-checks.json",
            "labs/recompute_l042.py", "labs/results/l042-independent-classical-checks.json",
        ),
    },
    "2026-11-04-quantum-computing-applications-lecture-notes-ko": {
        "source": "2026-11-04_quantum-computing-applications-lecture/dist",
        "href": "lectures/quantum-computing-applications/",
        "catalog_online": False,
        "start_anchor": "book-toc",
        "navigation": (("book-toc", "목차"), ("answers", "문제 해설"), ("references", "출처")),
        "publication_note": (
            "2026-11-04 · 책임 편집자 김현중 · AI 보조 OpenAI Codex. "
            "root가 공개판 정제·게재를, public_pdf_qa가 별도의 원본 114쪽 출력·출처·대표 식 검토를 담당했다. "
            "내부 대화와 전달 경위를 제외하고 과학 내용·수식·문제·해설을 보존했다. "
            "원판의 소스 ZIP 전체와 188개 검증 조건을 이번 등록에서 독립 재실행한 것은 아니다. "
            "실제 QPU·분자 실험이나 사람의 문장별 심사를 수행한 것으로 표시하지 않는다. "
            "영문 목록은 이 한국어 자료의 안내다."
        ),
        "files": ("index.html", "notes.pdf"),
    },
    "2026-10-20-quantum-machine-learning-lecture-notes-ko": {
        "source": "2026-10-20_quantum-machine-learning-lecture-series/dist",
        "href": "lectures/quantum-machine-learning/",
        "chapter_pages": True,
        "supplement_registry": "supplement-registry.json",
        "files": (
            "index.html", "notes.css", "notes.pdf",
            "assets/qml-sans-regular.woff2", "assets/qml-sans-bold.woff2",
            "assets/font-OFL.txt", "assets/figure-manifest.json",
            "gradient-variance.svg", "shot-error.svg", "signal-attenuation.svg",
            "labs/qml_labs.py", "labs/pennylane_compare.py", "labs/requirements.txt",
            "labs/requirements-pennylane.txt", "labs/sdk-lock.txt",
            "labs/qpu_submission_template.json", "labs/results/reference-results.json",
            "labs/results/pennylane-results.json",
            "supplement-registry.json",
            "supplements/faryad-qml-v1/index.html",
            "supplements/faryad-qml-v1/style.css",
            "supplements/faryad-qml-v1/supplement.pdf",
            "supplements/faryad-qml-v1/resources.zip",
            "supplements/faryad-qml-v1/notebook-catalog.csv",
        ),
    },
    "2026-10-22-classiq-talk-series-notes-ko": {
        "source": "2026-10-22_classiq-talk-series/dist",
        "href": "lectures/classiq-talk-series/",
        "start_anchor": "chapter-0",
        "navigation": (
            ("chapter-0", "학습 시작 안내"),
            ("chapter-6", "한영 용어집"),
            ("chapter-7", "복습 질문과 풀이"),
        ),
        "publication_note": (
            "2026-10-22 · OpenAI Codex의 root가 웹 게재를 통합하고, "
            "publish_audit가 공개 자산과 아카이브 연결을 독립 검토했다. "
            "다시보기 정리·수학 대조·도식과 발표 화면 검토의 역할과 범위는 본문 작성 공개를 따른다. "
            "독립 보충 해설과 손계산은 원발표와 구분해 수록했다. "
            "영문 목록은 한국어 학습 자료의 안내이며 영어 번역본이 아니다."
        ),
        "files": (
            "index.html", "notes.css", "notes.pdf", "font-OFL.txt",
            "assets/qml-sans-regular.woff2", "assets/qml-sans-bold.woff2",
            "figures/manifest.json",
            "figures/concepts/01-platform-workflow.svg",
            "figures/concepts/02-grover-geometry.svg",
            "figures/concepts/03-qaoa-feasible-subspace.svg",
            "figures/concepts/04-payoff-probability-encoding.svg",
            "figures/concepts/05-iqae-adaptive-loop.svg",
            "figures/concepts/06-resource-scope-tradeoffs.svg",
            "figures/screens/platform-skills.png",
            "figures/screens/platform-grover-histogram.png",
            "figures/screens/platform-qaoa-standard.png",
            "figures/screens/platform-qaoa-comparison.png",
            "figures/screens/platform-hardware.png",
            "figures/screens/platform-ft-layout.png",
            "figures/screens/platform-encoding-table.png",
            "figures/screens/finance-pyomo-model.png",
            "figures/screens/finance-qaoa-settings.png",
            "figures/screens/finance-cudaq-cpu.png",
            "figures/screens/finance-qaoa-output.png",
            "figures/screens/finance-option-payoff.png",
            "figures/screens/finance-iqae-output.png",
        ),
    },
}


def escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def lecture_reader_href(document_id: str | None = None, *, prefix: str = "", language: str = "ko") -> str:
    query = {"id": document_id} if document_id else {"library": "1"}
    if language == "en":
        query["lang"] = "en"
    return prefix + LECTURE_READER_HREF + "?" + urlencode(query)


def lecture_reader_asset_hashes() -> dict[str, str | None]:
    """Return application paths and the exact, checksum-pinned vendor map."""
    manifest_path = LECTURE_READER_SOURCE / "vendor/manifest.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValueError("Missing or symlinked lecture reader vendor manifest")
    try:
        payload = manifest_path.read_bytes()
        manifest = json.loads(payload)
    except (OSError, ValueError) as exc:
        raise ValueError("Invalid lecture reader vendor manifest") from exc
    if (not isinstance(manifest, dict) or set(manifest) != {"pdfjs_dist", "pdf_lib", "simplewebauthn_browser", "source_registry", "integrity", "files"}
            or any(not isinstance(manifest.get(key), str) or not manifest[key].strip()
                   for key in ("pdfjs_dist", "pdf_lib", "simplewebauthn_browser", "source_registry", "integrity"))
            or manifest["source_registry"] != "https://registry.npmjs.org/"
            or not isinstance(manifest["files"], dict) or not 1 <= len(manifest["files"]) <= 400):
        raise ValueError("Invalid lecture reader vendor manifest")
    assets = {name: None for name in LECTURE_READER_FILES}
    assets["vendor/manifest.json"] = hashlib.sha256(payload).hexdigest()
    for name, checksum in manifest["files"].items():
        if (not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]+(?:[./-][A-Za-z0-9_-]+)*", name)
                or any(part in {".", ".."} for part in name.split("/"))
                or Path(name).suffix not in {".mjs", ".js", ".txt", ".bcmap", ".bin", ".pfb", ".ttf", ".wasm"}
                or not isinstance(checksum, str) or not re.fullmatch(r"[0-9a-f]{64}", checksum)):
            raise ValueError("Invalid lecture reader vendor path or checksum")
        assets["vendor/" + name] = checksum
    return assets


def stage_lecture_reader(staging: Path) -> Path:
    source = LECTURE_READER_SOURCE
    destination = staging / LECTURE_READER_HREF
    if source.is_symlink() or not source.is_dir():
        raise ValueError("Missing or symlinked lecture reader source")
    for name, checksum in lecture_reader_asset_hashes().items():
        path = source / name
        if (path.is_symlink() or not path.is_file()
                or any(parent.is_symlink() for parent in path.parents if parent != source and source in parent.parents)
                or not path.resolve().is_relative_to(source.resolve())):
            raise ValueError(f"Missing or symlinked lecture reader asset: {name}")
        if checksum and hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
            raise ValueError(f"Lecture reader vendor checksum mismatch: {name}")
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    return destination


def validate_lecture_reader(site_dir: Path, *, required: bool = True,
                            verify_app_source: bool = True) -> list[str]:
    root = site_dir / LECTURE_READER_HREF
    if not root.exists():
        return ["missing shared lecture reader"] if required else []
    if root.is_symlink():
        return ["symlinked shared lecture reader"]
    try:
        assets = lecture_reader_asset_hashes()
    except ValueError as exc:
        return [str(exc)]
    actual = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
    errors = []
    # A source site is a previously published seed, so its known application
    # files may predate this build and newly introduced app paths may be absent.
    # Vendor bytes and the vendor manifest remain exactly pinned in both modes.
    vendors = {name for name, checksum in assets.items() if checksum is not None}
    if ((verify_app_source and actual != set(assets))
            or (not verify_app_source and (not actual.issubset(assets) or not vendors.issubset(actual)))):
        errors.append("shared lecture reader output differs from allowlist")
    for name in actual & set(assets):
        path, source = root / name, LECTURE_READER_SOURCE / name
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents if parent != root and root in parent.parents):
            errors.append(f"symlinked lecture reader asset: {name}")
        elif (verify_app_source or assets[name] is not None) and (not source.is_file() or path.read_bytes() != source.read_bytes()):
            errors.append(f"lecture reader asset differs from approved source: {name}")
        elif assets[name] and hashlib.sha256(path.read_bytes()).hexdigest() != assets[name]:
            errors.append(f"lecture reader vendor checksum mismatch: {name}")
    return errors


def lecture_series_metadata(registry: dict, documents: list[dict], primary_id: str) -> dict:
    """Derive a series display without changing PDF or publication identities."""
    if registry.get("format") != "ai-tech-review-course-registry":
        raise ValueError("Invalid lecture unit registry")
    fields = ("series_id", "title", "title_en", "summary", "summary_en")
    if not all(isinstance(registry.get(key), str) and registry[key].strip() for key in fields):
        raise ValueError("Missing lecture series display metadata")
    indexed = {doc["id"]: doc for doc in documents if doc["series"] == "lecture-notes"}
    units, seen = [], set()
    for unit in registry.get("units", []):
        identifier = unit.get("archive_id")
        document = indexed.get(identifier)
        if (not document or identifier in seen or unit.get("sha256") != document["sha256"]
                or unit.get("pdf") != Path(document["href"]).name
                or not re.fullmatch(r"L[0-9]+", unit.get("id", ""))
                or not isinstance(unit.get("public_pages"), int) or unit["public_pages"] < 1):
            raise ValueError("Lecture series unit differs from its registered PDF")
        seen.add(identifier)
        units.append({"number": unit["id"], "document_id": identifier, "title": unit["title"],
                      "title_en": unit["title_en"], "date": document["date"],
                      "summary": unit.get("summary") or document["summary"],
                      "summary_en": unit.get("summary_en") or document.get("summary_en") or document["summary"],
                      "pages": unit["public_pages"], "href": document["href"]})
        translations = unit.get("translations", [])
        if not isinstance(translations, list) or len(translations) > 1:
            raise ValueError("Invalid lecture unit translations")
        for translated in translations:
            if not isinstance(translated, dict):
                raise ValueError("Invalid lecture unit translation")
            translated_id = translated.get("archive_id")
            edition = indexed.get(translated_id)
            if (not edition or translated_id in seen or translated.get("language") != "en"
                    or document.get("language") != "ko" or edition.get("language") != "en"
                    or edition.get("translation_of") != identifier
                    or translated.get("sha256") != edition["sha256"]
                    or translated.get("pdf") != Path(edition["href"]).name
                    or type(translated.get("public_pages")) is not int or translated["public_pages"] < 1
                    or not isinstance(translated.get("title"), str) or not translated["title"].strip()):
                raise ValueError("Lecture unit translation differs from its registered PDF")
            seen.add(translated_id)
            units[-1].setdefault("translations", []).append({
                "language": "en", "document_id": translated_id, "title": translated["title"],
                "date": edition["date"], "summary": translated.get("summary") or edition["summary"],
                "pages": translated["public_pages"], "href": edition["href"]})
    compilation = None
    if "compilation_archive_id" in registry:
        primary = indexed.get(primary_id)
        pages = registry.get("compilation_public_pages")
        if (registry["compilation_archive_id"] != primary_id or not primary
                or primary_id in seen or type(pages) is not int or pages < 1):
            raise ValueError("Invalid lecture series compilation binding")
        compilation = {"document_id": primary_id, "title": primary["title"],
                       "title_en": primary.get("title_en") or primary["title"],
                       "pages": pages, "sha256": primary["sha256"], "href": primary["href"]}
    elif "compilation_public_pages" in registry:
        raise ValueError("Invalid lecture series compilation binding")
    if (primary_id not in seen and compilation is None) or not units:
        raise ValueError("Lecture series is missing its registered primary PDF")
    latest = next((unit for unit in units if unit["number"] == registry.get("latest_unit")), None)
    if latest is None:
        raise ValueError("Lecture series is missing its latest unit")
    metadata = {**{key: registry[key] for key in fields}, "units": units,
                "latest_unit": latest["number"], "latest_date": latest["date"]}
    if compilation is not None:
        metadata["compilation"] = compilation
    return metadata


def series_latest_pdf(root: Path, registry: dict) -> Path:
    """Check every explicit unit copy and select the latest immutable PDF."""
    latest = None
    for unit in registry.get("units", []):
        translations = unit.get("translations", [])
        if not isinstance(translations, list) or len(translations) > 1:
            raise ValueError("Invalid lecture unit translations")
        for edition in [unit, *translations]:
            if not isinstance(edition, dict):
                raise ValueError("Invalid lecture unit translation")
            name = edition.get("pdf", "")
            if not re.fullmatch(r"[a-z0-9-]+\.pdf", name) or name != edition.get("archive_id", "") + ".pdf":
                raise ValueError("Invalid lecture unit PDF path")
            path = root / name
            if path.is_symlink() or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != edition.get("sha256"):
                raise ValueError("Lecture unit PDF differs from its registry hash")
            if edition is unit and unit.get("id") == registry.get("latest_unit"):
                latest = path
    if latest is None:
        raise ValueError("Missing latest lecture unit PDF")
    return latest


def lecture_supplement_metadata(root: Path, registry: dict, documents: list[dict], primary_id: str,
                                spec: dict) -> list[dict]:
    """Bind explicit course supplements to distinct, registered PDF identities."""
    if (not isinstance(registry, dict) or set(registry) != {"version", "parent_id", "supplements"}
            or registry.get("version") != 1 or registry.get("parent_id") != primary_id
            or not isinstance(registry.get("supplements"), list) or not registry["supplements"]):
        raise ValueError("Invalid lecture supplement registry")
    try:
        from .archive_documents import _check_text, _reject_symlink_components
        from .lecture_chapters import chapter_files
    except ImportError:
        from archive_documents import _check_text, _reject_symlink_components
        from lecture_chapters import chapter_files
    indexed = {doc["id"]: doc for doc in documents if doc["series"] == "lecture-notes"}
    if primary_id not in indexed:
        raise ValueError("Missing supplement parent PDF")
    allowed = set(spec["files"])
    authored = Path(__file__).resolve().parents[1] / spec["source"] / "index.html"
    chapters = set(chapter_files(authored.read_text(encoding="utf-8"))) if spec.get("chapter_pages") else set()
    result, seen, locations = [], set(), set()
    fields = {"document_id", "href", "pdf", "summary", "summary_en", "sha256", "related_chapters"}
    for item in registry["supplements"]:
        if not isinstance(item, dict) or set(item) != fields:
            raise ValueError("Invalid lecture supplement fields")
        identifier, href, pdf = item["document_id"], item["href"], item["pdf"]
        child = indexed.get(identifier) if isinstance(identifier, str) else None
        if (not child or identifier == primary_id or identifier in seen or identifier in LECTURE_BUNDLES
                or not isinstance(href, str) or not re.fullmatch(r"supplements/[a-z0-9]+(?:-[a-z0-9]+)*/", href)
                or href in locations or pdf != href + "supplement.pdf"
                or not {href + "index.html", pdf, href + "resources.zip"}.issubset(allowed)
                or not isinstance(item["sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", item["sha256"])
                or item["sha256"] != child["sha256"]):
            raise ValueError("Lecture supplement differs from its registered PDF or allowlist")
        related = item["related_chapters"]
        if (not isinstance(related, list)
                or any(not isinstance(name, str) or not name.endswith(".html") or name not in chapters for name in related)
                or len(related) != len(set(related))):
            raise ValueError("Invalid lecture supplement chapter links")
        for field in ("summary", "summary_en"):
            _check_text(item[field], "supplement " + field, 1600)
        path = root / pdf
        _reject_symlink_components(path)
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != child["sha256"]:
            raise ValueError("Lecture supplement PDF differs from archive hash")
        result.append({**item, "title": child["title"], "title_en": child.get("title_en") or child["title"],
                       "date": child["date"], "archive_href": child["href"], "study_href": spec["href"] + href})
        seen.add(identifier)
        locations.add(href)
    return result


def lecture_listing_date(document: dict) -> str:
    if document.get("study_series"):
        return document["study_series"]["latest_date"]
    translation = document.get("lecture_translation")
    return max(document["date"], translation["date"]) if translation else document["date"]


def grouped_lectures(documents: list[dict]) -> list[dict]:
    lectures = [doc for doc in documents if doc["series"] == "lecture-notes"]
    members = {unit["document_id"] for doc in lectures for unit in doc.get("study_series", {}).get("units", [])}
    course_translations = {(unit["document_id"], translated["document_id"])
                           for doc in lectures for unit in doc.get("study_series", {}).get("units", [])
                           for translated in unit.get("translations", [])}
    members.update(translated for _original, translated in course_translations)
    members.update(supplement["document_id"] for doc in lectures for supplement in doc.get("study_supplements", []))
    translations = {doc["translation_of"]: doc for doc in lectures if doc.get("translation_of")}
    bundled = members | {doc["id"] for doc in lectures if doc.get("study_href")}
    web_pairs = {(doc["id"], spec["standalone_translation"]) for doc in lectures
                 if (spec := LECTURE_BUNDLES.get(doc["id"])) and spec.get("standalone_translation")
                 and doc.get("study_href") == spec["href"] and doc["id"] not in members
                 and spec["standalone_translation"] not in bundled}
    if any((original in bundled or translated["id"] in bundled)
           and (original, translated["id"]) not in course_translations
           and (original, translated["id"]) not in web_pairs
           for original, translated in translations.items()):
        raise ValueError("Translation pairs must be standalone PDF lecture notes")
    grouped = []
    for doc in lectures:
        if doc.get("translation_of") or (doc["id"] in members and not doc.get("study_series")):
            continue
        translation = translations.get(doc["id"])
        grouped.append({**doc, "lecture_translation": translation} if translation else doc)
    return sorted(grouped, key=lambda doc: (lecture_listing_date(doc), doc["id"]), reverse=True)


def render_library_navigation(documents: list[dict], area: str, language: str = "ko", prefix: str = "") -> str:
    en = language == "en"
    count = len(grouped_lectures(documents))
    briefing_count = sum(doc["series"] in BRIEFING_SERIES for doc in project_briefing_documents(documents))
    current = lambda key: ' aria-current="page"' if area == key else ""
    return (f'<nav class="hub-nav" aria-label="{"Site sections" if en else "콘텐츠 메뉴"}">'
            '<div class="hub-primary">'
            f'<a href="{prefix}index.html"{current("reviews")}>{"Review hub" if en else "리뷰허브"}</a>'
            f'<a href="{prefix}lectures/{"en/" if en else ""}"{current("lectures")}>{"Lecture notes" if en else "렉처 노트"}<span>{count}</span></a>'
            f'<a href="{prefix}briefings/{"en/" if en else ""}"{current("briefings")}>{"Briefings" if en else "브리핑"}<span>{briefing_count}</span></a>'
            '</div>'
            f'<a class="hub-utility" href="{prefix}archive/{"en/" if en else ""}"{current("archive")}>'
            f'{"All-document archive" if en else "전체 자료 아카이브"}<span>{len(documents)} PDF</span></a></nav>')


def render_learning_teaser(documents: list[dict]) -> str:
    lectures = grouped_lectures(documents)
    recent = "".join(
        f'<li><time datetime="{escape(lecture_listing_date(doc))}">{escape(lecture_listing_date(doc))}</time>'
        f'<a href="{escape(doc.get("study_href") or ("lectures/#" + doc["id"] if doc.get("lecture_translation") else doc["href"]))}">'
        f'{escape(doc.get("study_series", {}).get("title") or doc["title"])}</a></li>'
        for doc in lectures[:2]
    )
    return f'''<section class="archive-preview" aria-labelledby="learning-preview-title">
      <div><p class="section-kicker">Learn &amp; practice</p>
      <h2 id="learning-preview-title">읽은 개념을 직접 계산해 보세요.</h2>
      <p>단계별 설명과 수식, 예제와 실습으로 공부하는 렉처 노트입니다. 주제와 학습 방식에 맞춰 시작하세요.</p>
      <a class="archive-cta" href="lectures/">렉처 노트 <span>{len(lectures)}개 자료 →</span></a></div>
      <ul class="archive-recent">{recent}</ul>
    </section>'''


def render_archive(documents: list[dict], base_url: str, language: str = "ko", external_resources: list[dict] | None = None, page_number: int = 1) -> str:
    en = language == "en"
    catalog = sorted(project_briefing_documents(documents) + (external_resources or []),
                     key=lambda doc: (doc["date"], doc["id"]), reverse=True)
    prefix = page_prefix("archive", language, page_number)
    pdf_prefix = prefix + "archive/files/"
    current_url = base_url + page_directory("archive", language, page_number)
    alternate_ko = prefix + page_directory("archive", "ko", page_number)
    alternate_en = prefix + page_directory("archive", "en", page_number)
    title = "All-document archive" if en else "전체 자료 아카이브"
    description = ("Find preserved PDFs and official book resources by title, topic and date. Explore the Briefings calendar or study with Lecture notes."
                   if en else "발행한 PDF와 외부 서적의 공식 안내를 제목·주제·날짜로 찾습니다. 날짜별 소식은 브리핑에서, 주제별 학습은 렉처 노트에서 시작하세요.")
    counts = {key: sum(doc["series"] == key for doc in catalog) for key in SERIES}
    buttons = f'<button type="button" class="collection-button active" data-series="" aria-pressed="true">{"All resources" if en else "전체 자료"}<span>{len(catalog)}</span></button>'
    buttons += "".join(
        f'<button type="button" class="collection-button" data-series="{key}" aria-pressed="false">{labels[int(en)]}<span>{counts[key]}</span></button>'
        for key, labels in SERIES.items()
    )
    months = sorted({doc["date"][:7] for doc in catalog}, reverse=True)
    month_options = "".join(f'<option value="{month}">{month}</option>' for month in months)
    cards = []
    for doc in page_slice(catalog, "archive", page_number):
        doc_title = doc.get("title_en") if en else doc["title"]
        doc_summary = doc.get("summary_en") if en else doc["summary"]
        doc_title = doc_title or doc["title"]
        doc_summary = doc_summary or doc["summary"]
        text_language = "en" if en and doc.get("title_en") else doc["language"]
        summary_language = "en" if en and doc.get("summary_en") else doc["language"]
        searchable = " ".join(str(current_source_title(doc.get(key, "")) if key == "source_title" else doc.get(key, "")) for key in ("title", "title_en", "summary", "summary_en", "source_title")) + " " + " ".join(doc["tags"])
        if doc.get("author"):
            searchable += " " + doc["author"]
        tags = "".join(f'<span>{escape(tag)}</span>' for tag in doc["tags"])
        if doc["series"] == "external-book":
            native = ({"ko": "Korean book", "en": "English book"} if en else {"ko": "한국어 서적", "en": "영어 서적"})[doc["language"]]
            cards.append(f'''<article id="{escape(doc['id'])}" class="document-card" data-document-id="{escape(doc['id'])}" data-series="external-book" data-date="{escape(doc['date'])}" data-search="{escape(searchable)}">
              <div class="document-meta"><span>{SERIES['external-book'][int(en)]}</span><time datetime="{escape(doc['date'])}">{'Added' if en else '등록'} {escape(doc['date'])}</time></div>
              <h2 lang="{text_language}"><a href="{escape(doc['book_url'])}" target="_blank" rel="noopener">{escape(doc_title)}</a></h2>
              <p class="document-author">{escape(doc['author'])} · {native}</p>
              <p class="document-summary" lang="{'en' if en else 'ko'}">{escape(doc_summary)}</p>
              <div class="tags">{tags}</div>
              <p class="external-book-note">{'Get the PDF from the author’s site. This archive does not redistribute it.' if en else 'PDF는 저자 사이트에서 받으세요. 이 아카이브에서는 재배포하지 않습니다.'}</p>
              <div class="document-footer"><div><a href="{escape(doc['author_url'])}" target="_blank" rel="noopener">{'Author page' if en else '저자 페이지'} ↗</a><a href="{escape(doc['book_url'])}" target="_blank" rel="noopener">{'Book & download information' if en else '책·다운로드 안내'} ↗</a></div></div>
            </article>''')
            continue
        pdf = f'{pdf_prefix}{escape(doc["id"])}.pdf'
        variants = (sorted(briefing_pdf_variants(doc), key=lambda item: item["language"] != language)
                    if doc.get("pdf_variants") else [])
        if variants:
            pdf = prefix + escape(variants[0]["href"])
        study_path = (doc.get("study_en_href") if en else None) or doc.get("study_href")
        study = prefix + escape(study_path) if study_path else ""
        title_link = f'<a href="{study}">{escape(doc_title)}</a>' if study else f'<a href="{pdf}" target="_blank" rel="noopener">{escape(doc_title)}</a>'
        study_label = "Korean study notes" if en else "강의 노트 읽기"
        if doc.get("study_en_href"):
            study_label = "Lab guide" if en else "실습 안내"
        study_link = f'<a href="{study}">{study_label} →</a>' if study else ""
        annotate_link = (f'<a href="{escape(lecture_reader_href(doc["id"], prefix=prefix, language=language))}">'
                         f'{"Read &amp; annotate" if en else "필기하며 읽기"} →</a>') if doc["series"] == "lecture-notes" else ""
        native_language = ({"ko": "Korean PDF", "en": "English PDF"} if en else {"ko": "한국어 PDF", "en": "영어 PDF"})[doc["language"]]
        pdf_actions = (f'<a href="{pdf}" target="_blank" rel="noopener">'
                       f'{"Open PDF" if en else "PDF 열기"} ↗</a><a href="{pdf}" download>'
                       f'{"Download" if en else "다운로드"} ↓</a>')
        pdf_size = doc["size_bytes"]
        if variants:
            labels = {"ko": "Korean PDF", "en": "English PDF"} if en else {"ko": "한국어 PDF", "en": "영어 PDF"}
            native_language = " · ".join(labels[item["language"]] for item in variants)
            pdf_size = variants[0].get("size_bytes", pdf_size)
            pdf_actions = "".join(
                f'<a href="{prefix}{escape(item["href"])}" hreflang="{item["language"]}" target="_blank" rel="noopener">'
                f'{labels[item["language"]]} ↗</a><a href="{prefix}{escape(item["href"])}" hreflang="{item["language"]}" download>'
                f'{("Download " + labels[item["language"]]) if en else (labels[item["language"]] + " 다운로드")} ↓</a>'
                for item in variants)
        cards.append(f'''<article class="document-card" data-document-id="{escape(doc['id'])}" data-series="{escape(doc['series'])}" data-date="{escape(doc['date'])}" data-search="{escape(searchable)}">
          <div class="document-meta"><span>{SERIES[doc['series']][int(en)]}</span><time datetime="{escape(doc['date'])}">{escape(doc['date'])}</time></div>
          <h2 lang="{text_language}">{title_link}</h2>
          <p class="document-summary" lang="{summary_language}">{escape(doc_summary)}</p>
          <div class="tags">{tags}</div>
          <div class="document-footer"><span>{native_language} · {pdf_size / 1024:.0f} KB</span>
          <div>{annotate_link}{study_link}{pdf_actions}</div></div>
        </article>''')
    latest = catalog[0]["date"] if catalog else "—"
    return f'''<!doctype html>
<html lang="{language}"><head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} | {SITE_NAME}</title>
  <meta name="description" content="{description}">
  <link rel="canonical" href="{current_url}">
  <link rel="alternate" hreflang="ko" href="{base_url}{page_directory('archive', 'ko', page_number)}">
  <link rel="alternate" hreflang="en" href="{base_url}{page_directory('archive', 'en', page_number)}">
  <link rel="alternate" hreflang="x-default" href="{base_url}{page_directory('archive', 'ko', page_number)}">
  <meta property="og:type" content="website"><meta property="og:title" content="{title}">
  <meta property="og:description" content="{description}"><meta property="og:url" content="{current_url}">
  <link rel="stylesheet" href="{prefix}assets/site.css?v={SITE_STYLES_VERSION}"><link rel="stylesheet" href="{prefix}assets/archive.css?v={LIBRARY_ASSET_VERSION}">
  {search_head(prefix)}
</head><body class="archive-page">
  <header class="site-header">
    <nav class="topbar" aria-label="{'Main navigation' if en else '주요 링크'}">
      {render_brand_link(prefix)}
      <span class="topbar-links"><a href="{prefix}methods/">{'Editorial methods' if en else '작성·검증 원칙'}</a><a href="{alternate_ko if en else alternate_en}" lang="{'ko' if en else 'en'}" hreflang="{'ko' if en else 'en'}">{'한국어' if en else 'English'}</a></span>
    </nav>
    {render_library_navigation(documents, "archive", language, prefix)}
    {search_form(prefix, language)}
    <section class="hero archive-hero"><p class="eyebrow">Reference library</p><h1>{title}</h1><p class="lead">{description}</p>
      <p class="archive-caption">{'Latest addition' if en else '최근 등록'} <time>{latest}</time> <span>·</span> {'Preserved PDFs & official book links' if en else 'PDF 보관본 · 서적 공식 링크'}</p>
    </section>
  </header>
  <main>
    {search_results(language)}
    <section class="archive-browser" aria-label="{'Find documents' if en else '문서 찾기'}">
      <div class="collection-filters legacy-search-hidden" aria-label="{'Collections' if en else '문서 분류'}">{buttons}</div>
      <p class="collection-description" id="collection-description">{'Daily Quantum Brief, Daily Research Brief and Daily Quantum Exercise are preserved alongside weekly reviews, articles and lecture notes. External books link to their authors and official book pages; their dates indicate catalog registration.' if en else 'Daily Quantum Brief·Daily Research Brief·Daily Quantum Exercise와 주간 리뷰, 수시 PDF·렉처 노트를 보관합니다. 외부 서적은 저자·책 공식 안내로 연결하며 날짜는 아카이브 등록일입니다.'}</p>
      <div class="archive-controls">
        <label class="archive-search legacy-search-hidden"><span>{'Search documents' if en else '문서 검색'}</span><input id="archive-search" type="search" placeholder="{'Title, topic, keyword…' if en else '제목, 주제, 키워드로 검색…'}" autocomplete="off"></label>
        <label><span>{'Month' if en else '발행·등록 월'}</span><select id="archive-month"><option value="">{'All months' if en else '전체 기간'}</option>{month_options}</select></label>
        <label><span>{'Sort' if en else '정렬'}</span><select id="archive-sort"><option value="newest">{'Newest first' if en else '최신순'}</option><option value="oldest">{'Oldest first' if en else '오래된순'}</option></select></label>
      </div>
      <div class="archive-results-bar"><p id="archive-result-count" role="status">{len(catalog)} {'resources' if en else '건의 자료'}</p><button type="button" id="archive-reset">{'Reset filters' if en else '필터 초기화'}</button></div>
      <div class="document-grid" id="document-grid">{''.join(cards)}</div>
      <div id="archive-empty" class="archive-empty" hidden><h2>{'No matching documents' if en else '조건에 맞는 문서가 없습니다'}</h2><p>{'Try another keyword or clear the filters. Empty collections will appear here when documents are added.' if en else '검색어나 기간을 바꾸거나 필터를 초기화해 보세요. 아직 비어 있는 분류는 문서가 등록되면 이곳에 표시됩니다.'}</p></div>
      {pagination("archive", language, page_number, len(catalog))}
      <button type="button" class="archive-more" id="archive-more" hidden>{'Show more documents' if en else '문서 더 보기'} ↓</button>
      <noscript><p>{'All documents are shown below. Enable JavaScript to search and filter.' if en else '전체 문서를 표시합니다. 검색과 필터는 JavaScript를 켜면 사용할 수 있습니다.'}</p></noscript>
    </section>
    <footer class="archive-note"><p>{'Archived PDFs are preserved in their original language. The English catalog describes the collection; it does not imply an English PDF translation.' if en else '문서는 발행 당시의 언어와 내용으로 보관합니다. 아카이브 등록은 본문의 연구 결과를 새로 검증하거나 독립 재현했다는 뜻이 아닙니다.'}</p><a href="{prefix}archive-manifest.json">{'Archive data (JSON)' if en else '아카이브 데이터 (JSON)'} ↗</a></footer>
  </main>
  {pagination_script(prefix)}
  <script src="{prefix}assets/archive.js?v={LIBRARY_ASSET_VERSION}" defer></script>
  {search_script(prefix)}
</body></html>'''


def lecture_series_toggle(en: bool) -> str:
    return f'''<span class="lecture-series-toggle"><span class="series-show">{'View units' if en else '회차 보기'}</span><span class="series-hide">{'Hide units' if en else '회차 접기'}</span><span class="series-chevron" aria-hidden="true"></span></span>'''


def render_lecture_series(doc: dict, prefix: str, language: str) -> str:
    en = language == "en"
    series = doc["study_series"]
    title = series["title_en" if en else "title"]
    summary = series["summary_en" if en else "summary"]
    course = prefix + doc["study_href"] + ("en/" if en else "")
    compilation = ""
    if combined := series.get("compilation"):
        reader = escape(lecture_reader_href(combined["document_id"], prefix=prefix, language=language))
        pdf = escape(prefix + combined["href"])
        label = "Combined edition" if en else "통합본"
        combined_title = escape(combined["title_en" if en else "title"])
        pages_label = f"{combined['pages']} pages" if en else f"{combined['pages']}쪽"
        compilation = f'''<div class="lecture-compilation" data-lecture-compilation="{escape(combined['document_id'])}">
        <h3>{label}</h3><p class="lecture-unit-meta">PDF {pages_label}</p>
        <div class="lecture-actions"><a class="lecture-primary" href="{reader}" aria-label="{label}: {combined_title} {'Read and annotate' if en else '필기하며 읽기'}">{'Annotate' if en else '필기'} →</a>
        <a class="lecture-secondary" href="{pdf}" target="_blank" rel="noopener" aria-label="{label} {'Open PDF' if en else 'PDF 열기'}">PDF ↗</a>
        <a class="lecture-secondary" href="{pdf}" download aria-label="{label} {'Download PDF' if en else 'PDF 다운로드'}">{'Download' if en else '다운로드'} ↓</a></div>
      </div>
      '''
    units = []
    for unit in series["units"]:
        number = escape(unit["number"])
        reader = escape(lecture_reader_href(unit["document_id"], prefix=prefix, language=language))
        pdf = escape(prefix + unit["href"])
        pages_label = f"{unit['pages']} pages" if en else f"{unit['pages']}쪽"
        actions = f'''<div class="lecture-actions"><a class="lecture-primary" href="{reader}" aria-label="{number} {'Read and annotate' if en else '필기하며 읽기'}">{'Annotate' if en else '필기'} →</a>
          <a class="lecture-secondary" href="{pdf}" target="_blank" rel="noopener" aria-label="{number} {'Open PDF' if en else 'PDF 열기'}">PDF ↗</a>
          <a class="lecture-secondary" href="{pdf}" download aria-label="{number} {'Download PDF' if en else 'PDF 다운로드'}">{'Download' if en else '다운로드'} ↓</a></div>'''
        if unit.get("translations"):
            editions = {"ko": unit, **{row["language"]: row for row in unit["translations"]}}
            selected = editions[language]
            pages_label = f"{selected['pages']} pages" if en else f"{selected['pages']}쪽"
            rows = []
            for code in (("en", "ko") if en else ("ko", "en")):
                edition = editions[code]
                label = "English" if code == "en" else "한국어"
                read = "Read in English" if code == "en" else "한국어로 읽기"
                reader = escape(lecture_reader_href(edition["document_id"], prefix=prefix, language=code))
                pdf = escape(prefix + edition["href"])
                pages = f"{edition['pages']} pages" if en else f"{edition['pages']}쪽"
                rows.append(f'''<div class="lecture-actions" role="group" aria-label="{number} {label} PDF">
          <a class="lecture-primary" href="{reader}" lang="{code}">{read} →</a>
          <a class="lecture-secondary" href="{pdf}" lang="{code}" target="_blank" rel="noopener" aria-label="{number} {label} PDF">PDF ↗</a>
          <a class="lecture-secondary" href="{pdf}" download aria-label="{number} {label} {'Download PDF' if en else 'PDF 다운로드'}">{'Download' if en else '다운로드'} ↓</a>
          <span class="lecture-unit-meta">{pages}</span></div>''')
            actions = "\n".join(rows)
        units.append(f'''<li data-lecture-unit="{number}">
          <h3><span>{number}</span> {escape(unit['title_en' if en else 'title'])}</h3>
          <p class="lecture-unit-meta"><time datetime="{escape(unit['date'])}">{escape(unit['date'])}</time> · PDF {pages_label}</p>
          <p class="lecture-unit-summary">{escape(unit['summary_en' if en else 'summary'])}</p>
          {actions}
        </li>''')
    page_count = sum(u['pages'] for u in series['units'])
    facts = f"{len(units)} units · PDF {page_count} pages" if en else f"{len(units)}회차 · PDF {page_count}쪽"
    native = 'Korean' if en else '한국어'
    if any(unit.get("translations") for unit in series["units"]):
        facts = f"{len(units)} units · Korean PDFs {page_count} pages" if en else f"{len(units)}회차 · 한국어 PDF {page_count}쪽"
        native = 'Korean + selected English editions' if en else '한국어 · 일부 영어판'
    return f'''<article class="lecture-card lecture-featured lecture-series" data-lecture-series="{escape(series['series_id'])}">
      <details class="lecture-series-disclosure"><summary>
      <div class="lecture-meta"><span class="lecture-format">{'PDF lecture series' if en else 'PDF 강의 시리즈'}</span><span>{native}</span><time datetime="{escape(series['latest_date'])}">{escape(series['latest_date'])}</time></div>
      <h2>{escape(title)}</h2>
      <p class="lecture-summary">{escape(summary)}</p>
      <div class="lecture-series-summary"><span class="lecture-facts">{facts}</span>{lecture_series_toggle(en)}</div>
      </summary>
      {compilation}<ol class="lecture-units" aria-label="{'Series units' if en else '시리즈 회차'}">{''.join(units)}</ol>
      <a class="lecture-series-index" href="{escape(course)}">{'Series guide' if en else '자료 안내'} →</a></details>
    </article>'''


def render_lecture_supplements(supplements: list[dict], prefix: str, language: str) -> str:
    if not supplements:
        return ""
    en = language == "en"
    items = []
    for item in supplements:
        title = item["title_en" if en else "title"]
        summary = item["summary_en" if en else "summary"]
        reader = lecture_reader_href(item["document_id"], prefix=prefix, language=language)
        pdf = prefix + item["archive_href"]
        items.append(f'''<li data-lecture-supplement="{escape(item['document_id'])}">
          <h4><a href="{escape(prefix + item['study_href'])}">{escape(title)}</a></h4>
          <p class="lecture-unit-meta"><time datetime="{escape(item['date'])}">{escape(item['date'])}</time></p>
          <p class="lecture-unit-summary">{escape(summary)}</p>
          <div class="lecture-actions"><a class="lecture-primary" href="{escape(reader)}">{'Annotate' if en else '필기'} →</a>
          <a class="lecture-secondary" href="{escape(pdf)}" target="_blank" rel="noopener">PDF ↗</a>
          <a class="lecture-secondary" href="{escape(pdf)}" download>{'Download' if en else '다운로드'} ↓</a></div>
        </li>''')
    return ('<section class="lecture-supplements" aria-label="' + ('Supplementary lessons' if en else '보충 강의')
            + '"><h3>' + ('Supplementary lessons' if en else '보충 강의') + '</h3><ul>' + ''.join(items) + '</ul></section>')


def render_translated_lecture(doc: dict, prefix: str, language: str) -> str:
    en = language == "en"
    editions = {edition["language"]: edition for edition in (doc, doc["lecture_translation"])}
    selected = editions[language]
    study = prefix + doc["study_href"] if doc.get("study_href") else ""
    format_label = "PDF lecture notes" if en else "PDF 강의 노트"
    if study:
        format_label = "Interactive notes &amp; PDF" if en else "실습 웹판 · PDF"
    rows = []
    for code in (language, "ko" if en else "en"):
        edition = editions[code]
        label = "Read in English" if code == "en" else "한국어로 읽기"
        language_name = "English" if code == "en" else "한국어"
        pdf = escape(prefix + edition["href"])
        href = escape(lecture_reader_href(edition["id"], prefix=prefix, language=code))
        primary = escape(study + ("en/" if code == "en" else "")) if study else href
        if code == language:
            title_href = primary
        annotate = (f'<a class="lecture-secondary" href="{href}" aria-label="{language_name} PDF '
                    f'{"annotation" if en else "필기"}">{"Annotate" if en else "필기"}</a>') if study else ""
        download = "Download" if en else "다운로드"
        rows.append(f'''<div class="lecture-actions">
          <a class="lecture-primary" href="{primary}" lang="{code}">{label} →</a>{annotate}
          <a class="lecture-secondary" href="{pdf}" lang="{code}" target="_blank" rel="noopener" aria-label="{language_name} PDF">PDF ↗</a>
          <a class="lecture-secondary" href="{pdf}" download aria-label="{language_name} PDF {download}">{download} ↓</a></div>''')
    return f'''<article class="lecture-card" id="{escape(doc['id'])}">
      <div class="lecture-meta"><span class="lecture-format">{format_label}</span><time datetime="{escape(selected['date'])}">{escape(selected['date'])}</time></div>
      <h2><a href="{title_href}">{escape(selected['title'])}</a></h2>
      <p class="lecture-summary">{escape(selected['summary'])}</p>
      {''.join(rows)}
    </article>'''


def dqe_lab_issue(spec: dict, documents: list[dict]) -> dict:
    issue = next((item for item in documents if item["id"] == spec["dqe_issue"]), None)
    if (not issue or issue["series"] != "daily-quantum-exercise"
            or not issue.get("editorial_href") or not issue.get("editorial_en_href")):
        raise ValueError("DQE lab requires a registered bilingual Daily Quantum Exercise")
    return issue


def render_dqe_labs(labs: list[dict], documents: list[dict], prefix: str, language: str, *, deferred=False) -> str:
    en = language == "en"
    units = []
    # The release date of a teaching note can be much later than its exercise.
    pairs = [(dqe_lab_issue(LECTURE_BUNDLES[doc["id"]], documents), doc) for doc in labs]
    pairs.sort(key=lambda pair: (pair[0]["date"], pair[0]["id"]))
    if len({issue["id"] for issue, _ in pairs}) != len(pairs):
        raise ValueError("Duplicate DQE lecture for the same original")
    for issue, doc in pairs:
        number = LECTURE_BUNDLES[doc["id"]]["number"]
        exercise = prefix + issue["editorial_en_href" if en else "editorial_href"]
        guide = prefix + doc["study_en_href" if en else "study_href"]
        reader = lecture_reader_href(doc["id"], prefix=prefix, language=language)
        title = CARD_TITLES.get(issue["id"], (doc["title"], doc["title_en"]))[en]
        date = escape(issue["date"])
        context = (f'<p class="lecture-unit-meta">{byline(issue["id"], language)}</p>' if deferred
                   else topic_info(issue["id"], language))
        number_label = f"Lab {number:02}" if en else f"{number:02}회차"
        actions = (
            (guide, "Guide" if en else "실습", "Lab guide" if en else "실습 안내", ""),
            (exercise, "Problem" if en else "문제", "Original problem" if en else "문제 원문", ""),
            (prefix + doc["href"], "PDF ↗", "Korean lecture PDF" if en else "강의 노트 PDF",
             ' hreflang="ko" target="_blank" rel="noopener"'),
            (reader, "Annotate" if en else "필기", "Annotate Korean PDF" if en else "필기하며 읽기", ""),
            (prefix + doc["study_href"] + "resources.zip", "ZIP ↓",
             "Download ZIP with Korean notebooks, Qmod and TeX" if en else "실습 노트북·Qmod·TeX ZIP 다운로드",
             " download"),
        )
        links = "".join(f'<a href="{escape(url)}"{attrs} aria-label="{number_label} · {label}">{text}</a>'
                        for url, text, label, attrs in actions)
        units.append((issue["id"], f'''<li id="{escape(doc['id'])}">
          <h3><span>{number:02}</span><a href="{escape(guide)}">{escape(title)}</a></h3>
          <div class="dq-info">{context}<time datetime="{date}">{date}</time></div>
          <div class="lecture-actions dq-links">{links}</div></li>'''))
    latest = escape(max(doc["date"] for doc in labs))
    summary = ("Plan delivery routes and compare catalyst reaction rates. Use Qmod to check the calculations behind each decision."
               if en else "배송 경로를 짜고 촉매의 반응 속도를 비교합니다. 각 문제에서 양자 알고리즘이 맡는 계산을 Qmod로 확인해 보세요.")
    facts = (f"{len(units)} labs · Korean PDFs &amp; notebooks" if en else f"{len(units)}회차 · PDF와 노트북은 한국어")
    return f'''<section id="dqe" class="lecture-card lecture-featured lecture-series" aria-labelledby="dqe-title">
      <details class="lecture-series-disclosure"><summary>
        <div class="lecture-meta"><span class="lecture-format">Daily Quantum Exercise</span><span>{'EN / KO' if en else '한영 웹판'}</span><time datetime="{latest}">{latest}</time></div>
        <h2 id="dqe-title">{'DQE Labs' if en else 'DQE 실습 시리즈'}</h2>
        <p class="lecture-summary">{summary}</p>
        <div class="lecture-series-summary"><span class="lecture-facts">{facts}</span>{lecture_series_toggle(en)}</div>
      </summary>
      {dqe_directory(units, language, prefix=prefix if deferred else None)}
      </details>
    </section>'''


def render_lectures(documents: list[dict], base_url: str, language: str = "ko") -> str:
    en = language == "en"
    prefix = "../../" if en else "../"
    lectures = grouped_lectures(documents)
    pdf_count = sum(doc["series"] == "lecture-notes" for doc in documents)
    title = "Lecture notes" if en else "렉처 노트"
    description = ("Study concepts, work through derivations and practice with examples. Choose a series to begin."
                   if en else "개념을 읽고, 수식을 풀고, 예제와 실습으로 이해를 확인합니다. 공부할 주제를 골라 시작하세요.")
    canonical = base_url + "lectures/" + ("en/" if en else "")
    count_label = (f"{len(lectures)} resources · {pdf_count} PDFs" if en
                   else f"{len(lectures)}개 자료 · PDF {pdf_count}편")
    intros = {
        "2026-10-22-classiq-talk-series-notes-ko": (
            "Classiq의 다시보기 네 회를 따라 모델링·회로 합성·실행·결과 해석을 공부합니다. 실제 질의응답과 복습 풀이, 발표 화면과 개념 도식을 함께 수록했습니다.",
            "Study modeling, circuit synthesis, execution and interpretation through four Classiq replays, with the original Q&A, worked review questions, presentation screenshots and explanatory diagrams."),
        "2026-10-20-quantum-machine-learning-lecture-notes-ko": (
            "양자정보의 기초부터 모델 훈련과 최신 연구 읽기까지, 18개의 80분 단원으로 공부합니다. 수학 준비편과 단계별 유도, 예제·풀이·실습을 함께 제공합니다.",
            "Work from quantum-information foundations to model training and current research in 18 units of 80 minutes, with a mathematics primer, derivations, worked examples and labs."),
        "2026-10-16-zi-yang-meng-lecture-4": (
            "스핀 기저와 정확대각화, 벌집 격자 Hubbard 모형과 평균장 임계 현상을 다룹니다. 27쪽 최종 주석판이며, 강의 초반 13분이 누락된 기록을 바탕으로 재구성했습니다.",
            "Study spin bases, exact diagonalization and mean-field criticality in the honeycomb Hubbard model. This 27-page annotated reconstruction omits the first 13 minutes of the lecture."),
    }
    cards, labs = [], []
    for doc in lectures:
        if LECTURE_BUNDLES.get(doc["id"], {}).get("dqe_issue"):
            labs.append(doc)
            continue
        if doc.get("lecture_translation"):
            cards.append(render_translated_lecture(doc, prefix, language))
            continue
        if doc.get("study_series"):
            cards.append(render_lecture_series(doc, prefix, language))
            continue
        study = prefix + doc["study_href"] if doc.get("study_href") else ""
        online = bool(study) and LECTURE_BUNDLES.get(doc["id"], {}).get("catalog_online", True)
        pdf = prefix + doc["href"]
        reader = escape(lecture_reader_href(doc["id"], prefix=prefix, language=language))
        doc_title = doc.get("title_en") if en else doc["title"]
        doc_title = doc_title or doc["title"]
        summary = intros.get(doc["id"], (doc["summary"], doc.get("summary_en") or doc["summary"]))[int(en)]
        title_language = "en" if en and doc.get("title_en") else doc["language"]
        summary_language = "en" if en and (doc.get("summary_en") or doc["id"] in intros) else doc["language"]
        format_label = ("Online notes + labs" if en else "온라인 노트 · 실습") if online else ("PDF lecture notes" if en else "PDF 강의 노트")
        if doc["id"] == "2026-10-22-classiq-talk-series-notes-ko" and study:
            format_label = "Illustrated online notes" if en else "온라인 노트 · 그림 해설"
        native = ({"ko": "Korean", "en": "English"} if en else {"ko": "한국어", "en": "영어"})[doc["language"]]
        stats = quick_links = ""
        if doc["id"] == "2026-10-20-quantum-machine-learning-lecture-notes-ko":
            metrics = ["18 units", "72 problems", "5 labs", "147-page PDF"] if en else ["18강", "풀이 72문제", "실습 5개", "PDF 147쪽"]
            stats = '<ul class="lecture-facts" aria-label="' + ("Learning materials" if en else "학습 자료 구성") + '">' + ''.join(f'<li>{escape(item)}</li>' for item in metrics) + '</ul>'
            if study:
                quick_links = '<div class="lecture-resources">' + ''.join(
                    f'<a href="{escape(study)}#{anchor}">{label} →</a>'
                    for anchor, label in [("doc-math-primer", "Mathematics primer" if en else "수학 준비편"),
                                          ("doc-glossary", "Bilingual glossary" if en else "한영 용어집"),
                                          ("doc-labs-readme", "Labs and code" if en else "실습과 코드")]) + '</div>'
        elif doc["id"] == "2026-10-22-classiq-talk-series-notes-ko":
            metrics = ["4 replays", "61-page PDF", "19 figures"] if en else ["다시보기 4회", "PDF 61쪽", "그림 19개"]
            stats = '<ul class="lecture-facts" aria-label="' + ("Learning materials" if en else "학습 자료 구성") + '">' + ''.join(f'<li>{escape(item)}</li>' for item in metrics) + '</ul>'
            if study:
                quick_links = '<div class="lecture-resources">' + ''.join(
                    f'<a href="{escape(study)}#{anchor}">{label} →</a>'
                    for anchor, label in [("chapter-1", "New Classiq platform" if en else "새 플랫폼"),
                                          ("chapter-2", "CUDA-Q finance" if en else "CUDA-Q 금융 응용"),
                                          ("chapter-3", "AI agents" if en else "AI 에이전트"),
                                          ("chapter-4", "Finance foundations" if en else "금융 기초"),
                                          ("chapter-7", "Review questions and solutions" if en else "복습 질문과 풀이")]) + '</div>'
        actions = f'<a class="lecture-primary" href="{reader}">{"Read &amp; annotate" if en else "필기하며 읽기"} →</a>'
        if online:
            start_anchor = LECTURE_BUNDLES.get(doc["id"], {}).get("start_anchor", "doc-study-guide")
            actions += f'<a class="lecture-secondary" href="{escape(study)}#{escape(start_anchor)}">{"Online notes" if en else "온라인 노트"} →</a>'
        actions += (f'<a class="lecture-secondary" href="{escape(pdf)}" target="_blank" rel="noopener">{"Read PDF" if en else "PDF 읽기"} ↗</a>'
                    f'<a class="lecture-secondary" href="{escape(pdf)}" download>{"Download" if en else "다운로드"} ↓</a>')
        cards.append(f'''<article class="lecture-card{' lecture-featured' if online else ''}">
          <div class="lecture-meta"><span class="lecture-format">{format_label}</span><span>{native}</span><time datetime="{escape(doc['date'])}">{escape(doc['date'])}</time></div>
          <h2 lang="{title_language}"><a href="{reader}">{escape(doc_title)}</a></h2>
          <p class="lecture-summary" lang="{summary_language}">{escape(summary)}</p>
          {stats}<div class="lecture-actions">{actions}</div>{quick_links}
          {render_lecture_supplements(doc.get('study_supplements', []), prefix, language)}
        </article>''')
    dqe_style = ""
    if labs:
        dqe_style = "<style>" + Path(__file__).with_name("dqe_shelf.css").read_text(encoding="utf-8") + "</style>"
        cards.insert(0, render_dqe_labs(labs, documents, prefix, language, deferred=True))
    if not cards:
        cards.append('<p class="lecture-empty">' + ("Lecture notes will appear here when a series is published." if en else "새 렉처 시리즈가 발행되면 이곳에서 공부를 시작할 수 있습니다.") + '</p>')
    return f'''<!doctype html><html lang="{language}"><head>
      <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
      <title>{title} | {SITE_NAME}</title><meta name="description" content="{description}">
      <link rel="canonical" href="{canonical}">
      <link rel="alternate" hreflang="ko" href="{base_url}lectures/">
      <link rel="alternate" hreflang="en" href="{base_url}lectures/en/">
      <link rel="alternate" hreflang="x-default" href="{base_url}lectures/">
      <meta property="og:type" content="website"><meta property="og:title" content="{title}">
      <meta property="og:description" content="{description}"><meta property="og:url" content="{canonical}">
      <link rel="stylesheet" href="{prefix}assets/site.css?v={SITE_STYLES_VERSION}"><link rel="stylesheet" href="{prefix}assets/archive.css?v={LIBRARY_ASSET_VERSION}">
      {dqe_style}
  {search_head(prefix)}
      </head><body class="lectures-page">
      <header class="site-header">
        <nav class="topbar" aria-label="{'Main navigation' if en else '주요 링크'}">
          {render_brand_link(prefix)}
          <span class="topbar-links"><a href="{escape(lecture_reader_href(prefix=prefix, language=language))}">{'My study notes' if en else '내 학습 노트'}</a><a href="{prefix}methods/">{'Editorial methods' if en else '작성·검증 원칙'}</a><a href="{'../' if en else 'en/'}" lang="{'ko' if en else 'en'}" hreflang="{'ko' if en else 'en'}">{'한국어' if en else 'English'}</a></span>
        </nav>
        {render_library_navigation(documents, 'lectures', language, prefix)}
        {search_form(prefix, language, 'lectures')}
        <section class="lecture-hero"><p class="section-kicker">Study &amp; practice</p><h1>{title}</h1><p>{description}</p>
          <span class="lecture-count">{count_label}</span>
        </section>
      </header>
      <main>{search_results(language)}<section class="lecture-list" aria-label="{'Choose learning material' if en else '학습 자료 선택'}">{''.join(cards)}</section>
        <footer class="lecture-note"><p>{'Each card links to the available editions. See the notes for their sources and scope.' if en else '회차별 PDF를 읽거나 필기하며 공부할 수 있습니다. 각 자료의 작성 범위와 출처는 PDF와 자료 안내에 남깁니다.'}</p>
        <a href="{prefix}archive/{'en/' if en else ''}">{'Find all preserved PDFs in the archive' if en else '전체 PDF 보관본 찾기'} →</a></footer>
      </main>{search_script(prefix)}</body></html>'''


def validate_standalone_translation(root: Path, document: dict, spec: dict, documents: list[dict]) -> None:
    """Bind the second web edition to its registered English PDF, independent of the bundle hashes."""
    translated = next((d for d in documents if d["id"] == spec["standalone_translation"]), None)
    if (not translated or document["series"] != "lecture-notes" or document["language"] != "ko"
            or document.get("translation_of") or translated.get("translation_of") != document["id"]
            or translated["series"] != "lecture-notes" or translated["language"] != "en"
            or translated.get("study_href") or translated["id"] in LECTURE_BUNDLES
            or any(spec.get(key) for key in ("unit_registry", "supplement_registry", "chapter_pages"))
            or not {"en/index.html", "en/notes.pdf"}.issubset(spec["files"])):
        raise ValueError("Invalid standalone lecture translation")
    if hashlib.sha256((root / "en/notes.pdf").read_bytes()).hexdigest() != translated["sha256"]:
        raise ValueError("English lecture PDF differs from registered archive PDF")


def stage_lecture_bundle(archive_dir: Path, staging: Path, document: dict, spec: dict,
                         base_url: str, decorate, documents: list[dict] | None = None) -> Path:
    """Copy only reviewed assets, validating everything before replacing output."""
    try:
        from .archive_documents import _reject_symlink_components
    except ImportError:
        from archive_documents import _reject_symlink_components
    href = spec["href"]
    if not re.fullmatch(r"lectures/[a-z0-9]+(?:-[a-z0-9]+)*/", href):
        raise ValueError("Invalid lecture destination")
    source = archive_dir.parent / spec["source"]
    files = spec["files"]
    if not {"index.html", "notes.pdf"}.issubset(files) or len(set(files)) != len(files):
        raise ValueError("Lecture allowlist must contain index.html and notes.pdf without duplicates")
    if spec.get("dqe_issue"):
        dqe_lab_issue(spec, documents or [])
        if (document["language"] != "ko" or not document.get("title_en") or not document.get("summary_en")
                or not {"en/index.html", "resources.zip"}.issubset(files)):
            raise ValueError("DQE lab requires a Korean PDF, bilingual guides and a lab archive")
    destination = staging / href
    for name in files:
        if Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError("Invalid lecture asset path")
        asset = source / name
        _reject_symlink_components(asset)
        if not asset.is_file():
            raise ValueError(f"Missing lecture asset: {name}")
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(asset, target)
    series = json.loads((destination / spec["unit_registry"]).read_text(encoding="utf-8")) if spec.get("unit_registry") else {}
    supplements = []
    if spec.get("supplement_registry"):
        if spec["supplement_registry"] not in files:
            raise ValueError("Lecture supplement registry is missing from allowlist")
        supplements = lecture_supplement_metadata(destination,
            json.loads((destination / spec["supplement_registry"]).read_text(encoding="utf-8")),
            documents or [document], document["id"], spec)
    expected_pdf = series_latest_pdf(destination, series) if series else archive_dir / document["file"]
    if (destination / "notes.pdf").read_bytes() != expected_pdf.read_bytes():
        raise ValueError("Lecture PDF differs from registered archive PDF")
    prefix = posixpath.relpath(".", href.rstrip("/")) + "/"
    if spec.get("standalone_translation"):
        validate_standalone_translation(destination, document, spec, documents or [])
    if spec.get("standalone_translation") or spec.get("dqe_issue"):
        # Both web guides carry their own canonical URL, navigation and credits.
        for name, relative in (("index.html", prefix), ("en/index.html", prefix + "../")):
            page = destination / name
            page.write_text(decorate(page.read_text(encoding="utf-8"), relative), encoding="utf-8")
        return destination
    index = destination / "index.html"
    text = index.read_text(encoding="utf-8")
    canonical = base_url + href
    display_title = series.get("title") or document["title"]
    display_summary = series.get("summary") or document["summary"]
    metadata = (f'<link rel="canonical" href="{escape(canonical)}">'
                f'<meta property="og:type" content="article">'
                f'<meta property="og:title" content="{escape(display_title)}">'
                f'<meta property="og:description" content="{escape(display_summary)}">'
                f'<meta property="og:url" content="{escape(canonical)}">')
    navigation_links = spec.get("navigation", (
        ("doc-study-guide", "학습 시작 안내"),
        ("doc-glossary", "한영 용어집"),
        ("doc-labs-readme", "실습과 코드"),
    ))
    if "navigation" in spec:
        anchors = {anchor for anchor, _label in navigation_links} | {spec.get("start_anchor", "doc-study-guide")}
        for anchor in anchors:
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", anchor) or f'id="{anchor}"' not in text:
                raise ValueError(f"Missing lecture navigation anchor: {anchor}")
    navigation = (f'<nav aria-label="테크리뷰 바로가기"><a href="{prefix}lectures/">← 렉처 노트 목록</a>'
                  + ''.join(f'<a href="#{escape(anchor)}">{escape(label)}</a>' for anchor, label in navigation_links)
                  + '</nav>')
    text = text.replace("</head>", metadata + "</head>", 1)
    sidebar = re.search(r'<aside\b[^>]*class="sidebar"[^>]*>', text)
    if sidebar:
        text = text[:sidebar.end()] + navigation + text[sidebar.end():]
    else:
        text = text.replace("<body>", "<body>" + navigation, 1)
    publication_text = spec.get("publication_note", (
        '2026-10-20 · OpenAI Codex의 root가 웹 게재를 통합하고, '
        'lecture_publish_audit가 공개 자산과 아카이브 연결을 독립 검토했다. '
        '강의 집필·수학 검토·실습 실행의 역할과 범위는 본문 작성 공개를 따른다. '
        '영문 목록은 한국어 학습 자료의 안내이며 영어 번역본이 아니다.'
    ))
    publication_note = ('<section class="document publication-note" aria-label="웹 게재 기록">'
                        f'<h2>웹 게재 기록</h2><p>{escape(publication_text)}</p></section>')
    text = text.replace("</main>", publication_note + "</main>", 1)
    text = decorate(text, prefix)
    if spec.get("chapter_pages"):
        try:
            from .lecture_chapters import build_chapters
        except ImportError:
            from lecture_chapters import build_chapters
        build_chapters(destination, (source / "index.html").read_text(encoding="utf-8"), text, canonical,
                       supplements=supplements)
    else:
        index.write_text(text, encoding="utf-8")
    return destination


def lecture_bundle_files(spec: dict, source_dir: Path) -> tuple[str, ...]:
    """Exact static inputs plus source-derived chapter outputs for QML only."""
    files = tuple(spec["files"])
    if spec.get("chapter_pages"):
        try:
            from .lecture_chapters import chapter_files
        except ImportError:
            from lecture_chapters import chapter_files
        files += chapter_files((source_dir / "index.html").read_text(encoding="utf-8"))
    return files


def publish_archive(archive_dir: Path, site_dir: Path, base_url: str, decorate) -> list[dict]:
    try:
        from .archive_documents import load_documents
        from .external_resources import load_external_resources
    except ImportError:
        from archive_documents import load_documents
        from external_resources import load_external_resources
    try:
        from .briefing_editorials import stage_editorials
    except ImportError:
        from briefing_editorials import stage_editorials
    source_documents = load_documents(archive_dir)
    external_resources = load_external_resources(archive_dir)
    if {doc["id"] for doc in source_documents} & {item["id"] for item in external_resources}:
        raise ValueError("External resource id duplicates a PDF document")
    external_resources = [{key: value for key, value in item.items() if key != "public_reviewed"} for item in external_resources]
    documents = []
    for source in source_documents:
        payload = (archive_dir / source["file"]).read_bytes()
        doc = {key: value for key, value in source.items() if key not in {"file", "public_reviewed"}}
        doc.update(href=f'archive/files/{source["id"]}.pdf', size_bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())
        documents.append(doc)
    # Stage the complete allowlist before replacing the generated archive.
    with tempfile.TemporaryDirectory(prefix="document-archive-", dir=site_dir.parent) as temporary:
        temporary_root = Path(temporary)
        stage_editorials(archive_dir.parent, temporary_root, documents, base_url, decorate)
        lecture_outputs = [(stage_lecture_reader(temporary_root), site_dir / LECTURE_READER_HREF)]
        for source, document in zip(source_documents, documents):
            spec = LECTURE_BUNDLES.get(source["id"])
            if spec:
                if source["series"] != "lecture-notes":
                    raise ValueError("Study bundles must belong to lecture-notes")
                staged = stage_lecture_bundle(archive_dir, temporary_root, source, spec, base_url, decorate,
                                              documents=documents)
                # Only derived, public fields leave the source registry.
                document["study_href"] = spec["href"]
                if spec.get("dqe_issue"):
                    document["study_en_href"] = spec["href"] + "en/"
                bundle_files = lecture_bundle_files(spec, archive_dir.parent / spec["source"])
                document["study_assets"] = {name: hashlib.sha256((staged / name).read_bytes()).hexdigest() for name in bundle_files}
                if spec.get("unit_registry"):
                    registry = json.loads((staged / spec["unit_registry"]).read_text(encoding="utf-8"))
                    document["study_series"] = lecture_series_metadata(registry, documents, source["id"])
                if spec.get("supplement_registry"):
                    registry = json.loads((staged / spec["supplement_registry"]).read_text(encoding="utf-8"))
                    document["study_supplements"] = lecture_supplement_metadata(staged, registry, documents, source["id"], spec)
                lecture_outputs.append((staged, site_dir / spec["href"]))
        supplement_members = [item["document_id"] for doc in documents for item in doc.get("study_supplements", [])]
        if len(supplement_members) != len(set(supplement_members)):
            raise ValueError("Lecture supplement belongs to more than one parent")
        calendar_data = calendar_data_bytes(documents)
        public_calendar_assets = calendar_assets(documents)
        logical_documents = project_briefing_documents(documents)
        for lang, prefix in (("ko", "../"), ("en", "../../")):
            page = temporary_root / "lectures" / ("en/index.html" if lang == "en" else "index.html")
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text(decorate(render_lectures(documents, base_url, lang), prefix), encoding="utf-8")
            count = sum(document["series"] in BRIEFING_SERIES for document in logical_documents)
            for number in range(1, page_count(count, "briefings") + 1):
                page = temporary_root / page_path("briefings", lang, number)
                page.parent.mkdir(parents=True, exist_ok=True)
                page_root = page_prefix("briefings", lang, number)
                navigation = render_library_navigation(documents, "briefings", lang, page_root)
                page.write_text(decorate(render_briefings(documents, base_url, lang, navigation, LIBRARY_ASSET_VERSION, number, calendar_data=calendar_data), page_root), encoding="utf-8")
        # Read all source assets before replacing any published output.
        briefing_assets = {name: (Path(__file__).parent / "assets" / name).read_text(encoding="utf-8") for name in ("briefings.css", "briefings.js")}
        staging = Path(temporary) / "archive"
        (staging / "files").mkdir(parents=True)
        (staging / "en").mkdir()
        try:
            from .pdf_editions import stage_editions
        except ImportError:
            from pdf_editions import stage_editions
        stage_editions(archive_dir, staging, documents)
        for source in source_documents:
            shutil.copyfile(archive_dir / source["file"], staging / "files" / f'{source["id"]}.pdf')
        for lang in ("ko", "en"):
            for number in range(1, page_count(len(logical_documents) + len(external_resources), "archive") + 1):
                relative = page_path("archive", lang, number).removeprefix("archive/")
                target = staging / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(decorate(render_archive(documents, base_url, lang, external_resources, number), page_prefix("archive", lang, number)), encoding="utf-8")
        target = site_dir / "archive"
        if target.exists():
            shutil.rmtree(target)
        shutil.move(str(staging), str(target))
        for staged, target in lecture_outputs:
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                shutil.rmtree(target)
            shutil.move(str(staged), str(target))
        for relative in ("index.html", "en/index.html"):
            target = site_dir / "lectures" / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(temporary_root / "lectures" / relative, target)
        target = site_dir / "briefings"
        if target.exists():
            shutil.rmtree(target)
        shutil.move(str(temporary_root / "briefings"), str(target))
    (site_dir / "archive-manifest.json").write_text(json.dumps({"version": 1, "documents": documents, "external_resources": external_resources}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assets = site_dir / "assets"
    issues = sorted(LECTURE_BUNDLES[doc["id"]]["dqe_issue"] for doc in documents
                    if LECTURE_BUNDLES.get(doc["id"], {}).get("dqe_issue"))
    if issues:
        for lang in ("ko", "en"):
            relative, content = deferred_asset(issues, lang)
            (site_dir / relative).write_text(content, encoding="utf-8")
    for relative, payload in public_calendar_assets.items():
        (site_dir / relative).write_bytes(payload)
    (assets / "archive.css").write_text(ARCHIVE_CSS.strip() + "\n", encoding="utf-8")
    (assets / "archive.js").write_text(ARCHIVE_JS.strip() + "\n", encoding="utf-8")
    for name, text in briefing_assets.items():
        (assets / name).write_text(text, encoding="utf-8")
    return documents


def validate_lecture_bundles(site_dir: Path, documents: list[dict]) -> list[str]:
    errors = []
    for document in documents:
        spec = LECTURE_BUNDLES.get(document["id"])
        if not spec:
            if document.get("study_href") or document.get("study_en_href"):
                errors.append(f"unregistered study site: {document['id']}")
            if document.get("study_supplements"):
                errors.append(f"unregistered lecture supplements: {document['id']}")
            continue
        if document.get("study_href") != spec["href"]:
            errors.append(f"missing lecture link: {document['id']}")
            continue
        expected_en = spec["href"] + "en/" if spec.get("dqe_issue") else None
        if document.get("study_en_href") != expected_en:
            errors.append(f"invalid English study link: {document['id']}")
        if spec.get("dqe_issue"):
            try:
                dqe_lab_issue(spec, documents)
            except ValueError as error:
                errors.append(f"invalid lecture issue: {document['id']}: {error}")
        root = site_dir / spec["href"]
        source_dir = Path(__file__).resolve().parents[1] / spec["source"]
        try:
            expected = set(lecture_bundle_files(spec, source_dir))
        except (OSError, ValueError) as error:
            errors.append(f"invalid lecture source: {document['id']}: {error}")
            continue
        actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
        if actual != expected:
            errors.append(f"lecture output differs from allowlist: {document['id']}")
        hashes = document.get("study_assets", {})
        if set(hashes) != expected:
            errors.append(f"lecture asset hashes differ from allowlist: {document['id']}")
        for name in actual & expected:
            if hashlib.sha256((root / name).read_bytes()).hexdigest() != hashes.get(name):
                errors.append(f"lecture asset checksum mismatch: {name}")
        if not spec.get("unit_registry") and (root / "notes.pdf").is_file() and hashlib.sha256((root / "notes.pdf").read_bytes()).hexdigest() != document["sha256"]:
            errors.append(f"lecture PDF differs from archive: {document['id']}")
        if spec.get("standalone_translation"):
            try:
                validate_standalone_translation(root, document, spec, documents)
            except (OSError, ValueError, KeyError, TypeError) as error:
                errors.append(f"invalid lecture translation: {document['id']}: {error}")
        supplements = []
        if spec.get("supplement_registry"):
            try:
                registry = json.loads((root / spec["supplement_registry"]).read_text(encoding="utf-8"))
                supplements = lecture_supplement_metadata(root, registry, documents, document["id"], spec)
                if document.get("study_supplements") != supplements:
                    errors.append(f"lecture supplement metadata differs from registry: {document['id']}")
            except (OSError, ValueError, KeyError, TypeError):
                errors.append(f"invalid lecture supplement registry: {document['id']}")
        if spec.get("chapter_pages"):
            try:
                from .lecture_chapters import validate_chapters
            except ImportError:
                from lecture_chapters import validate_chapters
            errors.extend(validate_chapters(root, (source_dir / "index.html").read_text(encoding="utf-8"),
                                            supplements=supplements))
        if spec.get("unit_registry"):
            try:
                registry = json.loads((root / spec["unit_registry"]).read_text(encoding="utf-8"))
                if (root / "notes.pdf").read_bytes() != series_latest_pdf(root, registry).read_bytes():
                    errors.append(f"latest lecture PDF alias differs from registry: {document['id']}")
                if document.get("study_series") != lecture_series_metadata(registry, documents, document["id"]):
                    errors.append(f"lecture series metadata differs from registry: {document['id']}")
            except (OSError, ValueError, KeyError, TypeError):
                errors.append(f"invalid lecture series registry: {document['id']}")
    return errors


def validate_archive(site_dir: Path) -> list[str]:
    try:
        from .external_resources import validate_resources
    except ImportError:
        from external_resources import validate_resources
    errors = validate_lecture_reader(site_dir)
    manifest_path = site_dir / "archive-manifest.json"
    if not manifest_path.exists():
        return ["missing public archive manifest"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    external_resources = manifest.get("external_resources", [])
    try:
        external_resources = validate_resources([{**item, "public_reviewed": True} for item in external_resources])
        if {doc["id"] for doc in manifest["documents"]} & {item["id"] for item in external_resources}:
            raise ValueError("External resource id duplicates a PDF document")
    except (ValueError, TypeError) as exc:
        errors.append(f"invalid public external resources: {exc}")
        external_resources = []
    errors.extend(validate_lecture_bundles(site_dir, manifest["documents"]))
    errors.extend(validate_briefings(site_dir, manifest["documents"]))
    for relative in ("index.html", "en/index.html"):
        if not (site_dir / "lectures" / relative).is_file():
            errors.append(f"missing lecture catalog: {relative}")
    first_archive = site_dir / "archive/index.html"
    paginated = first_archive.is_file() and 'data-list-pagination' in first_archive.read_text(encoding="utf-8")
    try:
        logical_documents = project_briefing_documents(manifest["documents"])
    except (ValueError, TypeError, KeyError) as exc:
        errors.append(f"invalid public briefing pairs: {exc}")
        return errors
    count = len(logical_documents) + len(external_resources)
    expected_files = {page_path("archive", lang, number).removeprefix("archive/")
                      for lang in ("ko", "en") for number in range(1, (page_count(count, "archive") if paginated else 1) + 1)}
    for doc in manifest["documents"]:
        try:
            from .pdf_editions import validate_editions
        except ImportError:
            from pdf_editions import validate_editions
        edition_errors = validate_editions(site_dir, doc)
        errors.extend(edition_errors)
        if not edition_errors:
            expected_files.update(row["href"].removeprefix("archive/") for row in doc.get("editions", []))
        path = site_dir / doc["href"]
        if not path.is_file():
            errors.append(f"missing archive PDF: {doc['id']}")
            continue
        payload = path.read_bytes()
        if len(payload) != doc["size_bytes"] or hashlib.sha256(payload).hexdigest() != doc["sha256"]:
            errors.append(f"archive PDF checksum mismatch: {doc['id']}")
        expected_files.add(f"files/{doc['id']}.pdf")
    actual_files = {path.relative_to(site_dir / "archive").as_posix() for path in (site_dir / "archive").rglob("*") if path.is_file()}
    if actual_files != expected_files:
        errors.append(f"archive output differs from allowlist: {sorted(actual_files ^ expected_files)}")
    catalog = sorted(logical_documents + external_resources, key=lambda row: (row["date"], row["id"]), reverse=True)
    for lang in ("ko", "en"):
        for number in range(1, (page_count(count, "archive") if paginated else 1) + 1):
            relative = page_path("archive", lang, number).removeprefix("archive/")
            path = site_dir / "archive" / relative
            if not path.is_file():
                errors.append(f"missing archive page: {relative}"); continue
            page = path.read_text(encoding="utf-8")
            expected_cards = page_slice(catalog, "archive", number) if paginated else catalog
            if paginated:
                actual_ids = re.findall(r'class="document-card" data-document-id="([^"]+)"', page)
                if actual_ids != [row["id"] for row in expected_cards]:
                    errors.append(f"archive page cards differ from registered slice: {relative}")
            for doc in expected_cards:
                if doc["series"] != "external-book":
                    if f"files/{doc['id']}.pdf" not in page:
                        errors.append(f"archive PDF absent from {relative}: {doc['id']}")
                    for variant in doc.get("pdf_variants", []):
                        expected = page_prefix("archive", lang, number) + variant["href"]
                        if f'href="{escape(expected)}"' not in page:
                            errors.append(f"archive PDF language absent from {relative}: {variant['id']}")
                else:
                    for expected in (f'id="{escape(doc["id"])}"', f'href="{escape(doc["author_url"])}"', f'href="{escape(doc["book_url"])}"'):
                        if expected not in page:
                            errors.append(f"external book link absent from {relative}: {doc['id']}")
    return errors


ARCHIVE_CSS = '''
.hub-nav { display:flex; align-items:center; justify-content:space-between; gap:14px; padding:12px 0 20px; flex-wrap:wrap; border-bottom:1px solid var(--line); }
.hub-primary { display:flex; gap:6px; flex-wrap:wrap; }
.hub-primary a { display:inline-flex; align-items:center; min-height:44px; text-decoration:none; padding:10px 18px; border-radius:9px; color:var(--muted); font-weight:700; }
.hub-primary a[aria-current="page"] { color:white; background:var(--deep); }
.hub-nav .hub-utility { display:inline-flex; align-items:center; min-height:44px; margin-left:auto; padding:8px 0 8px 18px; border-left:1px solid var(--line); color:var(--muted); font-size:12px; text-decoration:none; }
.hub-nav .hub-utility:hover { color:var(--green); }
.hub-nav .hub-utility[aria-current="page"] { color:var(--ink); font-weight:700; text-decoration:underline; text-underline-offset:5px; }
.hub-nav span { margin-left:7px; font-size:12px; opacity:.75; }
.archive-preview { display:grid; grid-template-columns:1fr 1.1fr; gap:40px; padding:32px; background:#eaf0e9; border:1px solid var(--line); border-radius:18px; margin:30px 0 40px; }
.archive-preview h2 { font-size:26px; line-height:1.35; margin:0 0 12px; }
.archive-preview p { color:var(--muted); max-width:460px; }
.archive-cta { display:inline-flex; gap:22px; align-items:center; background:var(--green); color:white; padding:11px 18px; border-radius:8px; text-decoration:none; font-weight:700; }
.archive-cta span { font-size:13px; font-weight:500; }
.archive-recent { list-style:none; padding:0; margin:0; }
.archive-recent li { border-bottom:1px solid #ced9ce; padding:12px 0; }
.archive-recent li:last-child { border:0; }
.archive-recent time { display:block; font-size:12px; color:var(--muted); margin-bottom:4px; }
.archive-recent a { display:block; text-decoration:none; line-height:1.5; font-weight:650; }
.archive-recent a:hover { color:var(--green); }
.archive-hero { padding:28px 0 24px; }
.archive-hero h1 { font-size:clamp(34px,5vw,56px); }
.archive-caption { color:var(--muted); font-size:13px; margin:24px 0 0; }
.archive-caption time { font-weight:700; margin-left:6px; color:var(--ink); }
.archive-caption > span { margin:0 12px; }
.archive-browser { padding:18px 0 16px; }
.lecture-hero { padding:28px 0 24px; max-width:760px; }
.lecture-hero h1 { margin:6px 0 12px; font-size:clamp(32px,4.5vw,48px); letter-spacing:-.04em; line-height:1.25; }
.lecture-hero>p:not(.section-kicker) { color:var(--muted); font-size:16px; line-height:1.75; margin:0 0 12px; max-width:660px; }
.lecture-count { color:var(--muted); font-size:12px; }
.lecture-list { display:grid; gap:22px; padding:6px 0 24px; }
.lecture-card { background:white; border:1px solid var(--line); border-radius:14px; padding:30px 34px; }
.lecture-featured { border-top:3px solid var(--green); }
.lecture-meta { display:flex; flex-wrap:wrap; align-items:center; gap:10px; color:var(--muted); font-size:12px; }
.lecture-format { color:var(--green); font-weight:750; }
.lecture-meta time { margin-left:auto; font-variant-numeric:tabular-nums; }
.lecture-card h2 { font-size:25px; line-height:1.45; letter-spacing:-.025em; margin:15px 0 12px; max-width:860px; }
.lecture-card h2 a { text-decoration:none; }
.lecture-card h2 a:hover { color:var(--green); text-decoration:underline; text-underline-offset:4px; }
.lecture-summary { max-width:820px; color:var(--muted); font-size:15px; line-height:1.8; margin:0 0 18px; word-break:keep-all; overflow-wrap:anywhere; }
.lecture-facts { display:flex; flex-wrap:wrap; list-style:none; gap:8px 18px; padding:0; margin:0 0 20px; color:var(--ink); font-size:13px; font-weight:650; }
#dqe summary { cursor:pointer; padding:12px 0; font-size:14px; overflow-wrap:anywhere; }
#dqe summary strong { color:var(--green); }
#dqe details+details { border-top:1px solid var(--line); }
.lecture-units { list-style:none; padding:0; margin:0; }
.lecture-units>li { border-top:1px solid var(--line); padding:12px 0; }
.lecture-units>li:last-child { padding-bottom:0; }
.lecture-units h3 { margin:0 0 3px; font-size:16px; line-height:1.55; overflow-wrap:anywhere; }
.lecture-units h3 span { color:var(--green); margin-right:7px; font-size:14px; }
.lecture-unit-meta { margin:0 0 3px; color:var(--muted); font-size:11px; }
.lecture-unit-summary { max-width:760px; margin:6px 0 4px; color:var(--muted); font-size:13px; line-height:1.75; word-break:keep-all; overflow-wrap:anywhere; }
.lecture-actions { display:flex; flex-wrap:wrap; align-items:center; gap:0 16px; }
.lecture-actions a { display:inline-flex; align-items:center; justify-content:flex-start; min-height:44px; min-width:44px; padding:2px 0; text-decoration:none; font-size:13px; font-weight:650; }
.lecture-primary { background:transparent; color:var(--green); }
.lecture-primary:hover { background:transparent; color:var(--deep); text-decoration:underline; text-underline-offset:4px; }
.lecture-secondary { border:0; color:var(--ink); }
.lecture-secondary:hover { color:var(--green); text-decoration:underline; text-underline-offset:4px; }
.lecture-series-disclosure>summary { cursor:pointer; list-style:none; border-radius:4px; }
.lecture-series-disclosure>summary::-webkit-details-marker { display:none; }
.lecture-series-disclosure>summary::marker { content:""; }
.lecture-series-summary { display:flex; align-items:center; justify-content:space-between; gap:12px; }
.lecture-series-summary .lecture-facts { margin:0; }
.lecture-series-toggle { display:inline-flex; align-items:center; gap:10px; color:var(--green); font-size:12px; white-space:nowrap; }
.series-chevron { width:7px; height:7px; border-right:1.5px solid currentColor; border-bottom:1.5px solid currentColor; transform:rotate(45deg); margin:0 2px 4px; }
.series-hide,.lecture-series-disclosure[open] .series-show { display:none; }
.lecture-series-disclosure[open] .series-hide { display:inline; }
.lecture-series-disclosure[open] .series-chevron { transform:rotate(225deg); margin-top:6px; }
.lecture-series-disclosure[open]>summary { margin-bottom:16px; }
.lecture-series-index { display:inline-flex; align-items:center; min-height:44px; margin-top:5px; font-size:12px; color:var(--muted); text-decoration:none; }
.lecture-resources { display:flex; flex-wrap:wrap; gap:2px 22px; margin-top:15px; padding-top:12px; border-top:1px solid #edf0eb; }
.lecture-resources a { display:inline-flex; align-items:center; min-height:44px; font-size:13px; color:var(--muted); text-decoration:none; }
.lecture-resources a:hover { color:var(--green); text-decoration:underline; }
.lecture-supplements { border-top:1px solid #d9dedc; margin-top:18px; padding-top:16px; }
.lecture-supplements h3 { font-size:15px; margin:0 0 12px; }
.lecture-supplements ul { list-style:none; padding:0; margin:0; }
.lecture-supplements h4 { font-size:16px; line-height:1.5; margin:0 0 6px; }
.lecture-supplements h4 a { color:inherit; text-decoration:none; }
.lecture-supplements h4 a:hover { text-decoration:underline; }
.lecture-note { border-top:1px solid var(--line); padding:20px 0 36px; color:var(--muted); font-size:12px; line-height:1.8; }
.lecture-note p { max-width:800px; }
.lecture-note a { display:inline-flex; align-items:center; min-height:44px; }
.lectures-page :is(a,button,summary):focus-visible { outline:3px solid #86b6a8; outline-offset:4px; }
.lectures-page .topbar { min-height:76px; }
.collection-filters { display:flex; gap:10px; flex-wrap:wrap; }
.collection-button { display:inline-flex; align-items:center; gap:10px; cursor:pointer; font:inherit; font-size:14px; font-weight:700; color:var(--muted); border:1px solid var(--line); border-radius:10px; background:white; padding:12px 17px; }
.collection-button span { font-size:12px; padding:0 6px; background:#f0f2ef; color:var(--muted); border-radius:4px; }
.collection-button.active { background:var(--green); border-color:var(--green); color:white; }
.collection-button.active span { background:#ffffff25; color:white; }
.collection-description { color:var(--muted); font-size:13px; margin:17px 0 26px; max-width:880px; }
.archive-controls { display:grid; grid-template-columns:minmax(0,1fr) 170px 150px; gap:16px; padding:22px; background:white; border:1px solid var(--line); border-radius:12px; }
.archive-controls label { display:grid; gap:8px; font-size:12px; font-weight:700; color:var(--muted); min-width:0; }
.archive-controls input,.archive-controls select { width:100%; min-width:0; font:inherit; font-size:14px; font-weight:400; padding:11px 12px; color:var(--ink); background:var(--bg); border:1px solid var(--line); border-radius:6px; }
.archive-controls :is(input,select):focus-visible,.archive-page button:focus-visible,.hub-nav a:focus-visible { outline:3px solid #86b6a8; outline-offset:3px; }
.archive-results-bar { display:flex; align-items:center; justify-content:space-between; padding:15px 0; font-size:13px; color:var(--muted); }
#archive-reset { background:none; border:0; cursor:pointer; font:inherit; color:var(--green); text-decoration:underline; text-underline-offset:4px; padding:10px 0 10px 10px; }
.document-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:20px; }
.document-card { display:flex; flex-direction:column; border:1px solid var(--line); border-radius:14px; padding:26px; background:white; min-width:0; }
.document-card[hidden],#archive-empty[hidden],#archive-more[hidden] { display:none; }
.document-meta { display:flex; align-items:center; justify-content:space-between; gap:12px; font-size:12px; color:var(--muted); }
.document-meta > span { color:var(--green); font-weight:750; }
.document-meta time { white-space:nowrap; font-variant-numeric:tabular-nums; }
.document-card h2 { font-size:20px; line-height:1.5; margin:17px 0 10px; letter-spacing:-.02em; word-break:keep-all; overflow-wrap:anywhere; }
.document-card h2 a { text-decoration:none; }
.document-card h2 a:hover { color:var(--green); text-decoration:underline; text-underline-offset:5px; }
.document-author { margin:0 0 12px; color:var(--muted); font-size:13px; }
.external-book-note { color:var(--muted); font-size:12px; line-height:1.7; margin:0 0 16px; }
.document-summary { color:var(--muted); font-size:14px; margin:0 0 18px; word-break:keep-all; overflow-wrap:anywhere; }
.document-card .tags { margin-top:auto; margin-bottom:22px; }
.document-footer { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; padding-top:17px; border-top:1px solid #edf0eb; font-size:12px; color:var(--muted); }
.document-footer > div { display:flex; gap:18px; flex-wrap:wrap; }
.document-footer a { font-weight:700; color:var(--ink); text-decoration:none; }
.archive-empty { text-align:center; padding:64px 24px; border:1px dashed var(--line); border-radius:12px; background:white; }
.archive-empty h2 { font-size:21px; margin:0 0 12px; }
.archive-empty p { color:var(--muted); font-size:14px; }
.archive-more { display:block; margin:30px auto 0; padding:13px 26px; cursor:pointer; background:white; border:1px solid var(--line); border-radius:8px; font:inherit; font-weight:700; }
.archive-note { padding:24px 0 48px; margin-top:20px; border-top:1px solid var(--line); color:var(--muted); font-size:12px; }
.archive-note p { max-width:800px; }
@media(max-width:760px) { .archive-preview { grid-template-columns:1fr; gap:20px; padding:24px; } .archive-controls { grid-template-columns:1fr 1fr; padding:16px; gap:12px; } .archive-search { grid-column:1 / -1; } .document-grid { grid-template-columns:1fr; } .document-card { padding:22px; } .collection-button { padding:10px 12px; font-size:13px; } .archive-page .topbar { align-items:flex-start; flex-wrap:wrap; gap:10px; } .archive-page .topbar-links { font-size:12px; } }
@media(max-width:600px) { .hub-nav { gap:4px 10px; padding:8px 0 12px; } .hub-primary { gap:4px; width:100%; } .hub-primary a { padding:10px 11px; font-size:14px; } .hub-primary span { font-size:11px; margin-left:5px; } .hub-nav .hub-utility { border-left:0; font-size:11px; padding:6px 0; } .lecture-hero { padding:22px 0 18px; } .lecture-hero h1 { font-size:32px; margin-bottom:10px; } .lecture-hero>p:not(.section-kicker) { font-size:14px; line-height:1.7; } .lecture-list { gap:16px; } .lecture-card { padding:22px; border-radius:11px; } .lecture-card h2 { font-size:21px; line-height:1.45; margin:13px 0 10px; } .lecture-summary { font-size:14px; line-height:1.75; margin-bottom:14px; } .lecture-facts { gap:7px 14px; font-size:12px; margin-bottom:17px; } .lecture-actions a { font-size:13px; padding:2px 0; } .lecture-resources { gap:0 18px; margin-top:12px; padding-top:8px; } .lecture-resources a { font-size:12px; } .lectures-page .topbar { align-items:flex-start; flex-wrap:wrap; gap:10px; padding-top:20px; padding-bottom:15px; min-height:0; } .lectures-page .topbar-links { font-size:12px; } }
@media(prefers-reduced-motion:reduce) { html { scroll-behavior:auto; } }
'''

ARCHIVE_JS = r'''
(() => {
  const en = document.documentElement.lang === 'en';
  const params = new URLSearchParams(location.search);
  const shared = document.querySelector('[data-site-search]');
  const base = shared ? new URL(shared.dataset.root || '../', location.href) : null;
  if (params.get('series') === 'lecture-notes' && !['q', 'month', 'sort'].some(key => params.has(key))) {
    location.replace(base ? new URL(en ? 'lectures/en/' : 'lectures/', base).href : en ? '../../lectures/en/' : '../lectures/'); return;
  }
  if (['daily-quantum', 'daily-research', 'daily-quantum-exercise', 'weekly-review'].includes(params.get('series')) && !['q', 'month', 'sort'].some(key => params.has(key))) {
    location.replace(base ? new URL(en ? 'briefings/en/' : 'briefings/', base).href : en ? '../../briefings/en/' : '../briefings/'); return;
  }
  const search = document.querySelector('#archive-search'); if (!search) return;
  const month = document.querySelector('#archive-month'), sort = document.querySelector('#archive-sort');
  const grid = document.querySelector('#document-grid'), cards = [...grid.querySelectorAll('.document-card')];
  const pagination = window.ListingPages?.create(grid, '.document-card');
  const buttons = [...document.querySelectorAll('[data-series].collection-button')];
  const count = document.querySelector('#archive-result-count'), empty = document.querySelector('#archive-empty'), more = document.querySelector('#archive-more');
  let series = buttons.some(button => button.dataset.series === params.get('series')) ? params.get('series') : '', limit = 12, pending;
  search.value = shared ? '' : params.get('q') || '';
  if ([...month.options].some(option => option.value === params.get('month'))) month.value = params.get('month');
  if (params.get('sort') === 'oldest') sort.value = 'oldest';
  const normalize = value => String(value || '').normalize('NFKC').toLocaleLowerCase().replace(/\s+/g, ' ').trim();
  const text = new Map(cards.map(card => [card, normalize(card.dataset.search + ' ' + card.dataset.date)]));
  function absorb(nodes) {
    const ids = new Set(cards.map(card => card.dataset.documentId));
    for (const card of nodes) if (!ids.has(card.dataset.documentId)) {
      ids.add(card.dataset.documentId); cards.push(card); text.set(card, normalize(card.dataset.search + ' ' + card.dataset.date));
    }
  }
  async function all() {
    if (!pagination || pagination.complete()) return;
    if (!pending) pending = pagination.all().then(absorb).finally(() => { pending = null; });
    await pending;
  }
  const filtered = () => Boolean(series || month.value || search.value.trim() || sort.value !== 'newest');
  function apply(updateUrl = true) {
    if (filtered() && pagination && !pagination.complete()) return;
    const words = normalize(search.value).split(' ').filter(Boolean);
    const ordered = [...cards].sort((a, b) => sort.value === 'oldest' ? a.dataset.date.localeCompare(b.dataset.date) : b.dataset.date.localeCompare(a.dataset.date));
    const matches = ordered.filter(card => (!series || card.dataset.series === series) && (!month.value || card.dataset.date.startsWith(month.value)) && words.every(word => text.get(card).includes(word)));
    const shown = matches.slice(0, limit); shown.forEach(card => { card.hidden = false; }); grid.replaceChildren(...shown);
    for (const button of buttons) { const active = button.dataset.series === series; button.classList.toggle('active', active); button.setAttribute('aria-pressed', String(active)); }
    const total = pagination && !pagination.complete() ? pagination.total : matches.length;
    count.textContent = en ? `${total} resources · ${shown.length} shown` : `${total}건의 자료 · ${shown.length}건 표시`;
    empty.hidden = matches.length !== 0; more.hidden = matches.length <= limit && !pagination?.hasNext();
    more.textContent = en ? 'Show more documents ↓' : '문서 더 보기 ↓'; pagination?.filtered(filtered());
    if (updateUrl) { const next = new URL(location.href); ['series', 'month', 'sort'].forEach(key => next.searchParams.delete(key));
      if (!shared) next.searchParams.delete('q');
      if (series) next.searchParams.set('series', series); if (search.value.trim() && !shared) next.searchParams.set('q', search.value.trim());
      if (month.value) next.searchParams.set('month', month.value); if (sort.value !== 'newest') next.searchParams.set('sort', sort.value);
      history.replaceState(null, '', next.pathname + next.search + next.hash);
    }
  }
  async function globalFilter() { limit = 12; try { await all(); apply(); } catch (_) { /* Page links and controls remain available for retry. */ } }
  for (const control of [search, month, sort]) control.addEventListener(control === search ? 'input' : 'change', globalFilter);
  for (const button of buttons) button.addEventListener('click', () => { series = button.dataset.series; void globalFilter(); });
  document.querySelector('#archive-reset').addEventListener('click', () => { series = ''; search.value = ''; month.value = ''; sort.value = 'newest'; limit = 12; apply(); search.focus(); });
  more.addEventListener('click', async () => {
    const previous = [...grid.children]; more.disabled = true;
    try { if (filtered()) await all(); else if (pagination?.hasNext()) absorb(await pagination.next()); limit += 12; apply(); const firstNew = [...grid.children].find(card => !previous.includes(card)); firstNew?.querySelector('a')?.focus(); }
    catch (_) { /* A failed page request never removes the existing cards. */ } finally { more.disabled = false; }
  });
  if (filtered()) void globalFilter(); else apply(false);
})();
'''
