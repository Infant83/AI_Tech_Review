"""Append four field guides to the 102-page class book, retaining its pagination."""
from pathlib import Path
import sys
import tempfile

import fitz

from course import root, get
from pages import Pages, ink, teal, paper, muted, orange, faint, W

sys.path.insert(0, str(root / "scripts"))
from dqe_topics import TOPICS, AREAS, METHODS

# Each question compares a decision from another sector or proposes a new use.
TRANSFER = {
    "materials": ("제약 연구로 옮겨 본다면", "07강의 예측 대상은 OLED 분자의 재배열 에너지다. 약효를 다룬 데이터는 없다. "
                  "합성 후보를 고를 때 검증용 분자 골격을 어떻게 나눌까? 10강과 22강을 읽고, 목표물과 부산물의 비율을 비교하는 실험을 설계해 보자.", []),
    "factory": ("생산라인 밖에서도 같은 기준을 쓸 수 있을까?", "마스크와 무선 채널 배정은 모두 두 그룹을 나눈다. "
                "무선망에서는 사용자의 처리량을, 노광에서는 간격을 고치는 시간을 재야 한다. 두 문제에서 충돌 한 건의 가중치를 각각 어떻게 정할까?", [9, 19]),
    "finance": ("투자 비중과 송전량에 필요한 정보", "04강과 12강은 모두 선형계의 해를 정규화한다. "
                "계좌에서 투자 비중의 합은 1이지만 선로마다 흐르는 전력의 크기는 다르다. 측정 확률을 실제 단위로 되돌리려면 어떤 입력을 남겨 두어야 할까?", [12, 24, 11]),
    "networks": ("물류센터에서 반도체 공장으로", "배차에서는 차량 두 대가 같은 게이트를 쓰면 인건비가 늘어난다. "
                 "18강의 마스크 배정에서 추가 비용에 해당하는 양을 찾아보자. 비용을 내고 허용할 일과 반드시 막아야 할 일을 구별할 수 있을까?", [18]),
}


def extend(source, destination):
    lessons = [get(i) for i in range(1, 25)]
    doc = fitz.open(source)
    assert len(doc) == 102 and len(doc.get_toc()) == 25
    toc = [[1, "원호 날짜순  ·  01–24", 2]]
    toc.extend([[2, title, page] for _, title, page in doc.get_toc()[1:]])
    toc.append([1, "분야별 길잡이", 103])
    links = []

    def jump(page, x, y, w, height, to):
        links.append((page, fitz.Rect(x, y, x+w, y+height), to))

    def first(i):
        return 3 + 4 * (i-1)

    with tempfile.TemporaryDirectory() as folder:
        strip = Path(folder) / "navigation.pdf"
        r = Pages(strip, "분야별 길잡이")
        for n, (area, (label, _)) in enumerate(AREAS.items()):
            x = 46 + n*127
            r.rect(x, 749, 121, 26, faint, 4)
            r.text(x+60, 766, label[0]+"  →", 10, "ke", teal, "mid", maxw=114)
            jump(0, x, 749, 121, 26, 102+n)
        r.c.showPage()
        r.c.save()
        with fitz.open(strip) as overlay:
            doc[0].show_pdf_page(doc[0].rect, overlay, 0)
        extra = Path(folder) / "fields.pdf"
        r = Pages(extra, "분야별 길잡이")
        for n, (area, (label, questions)) in enumerate(AREAS.items()):
            p = 102+n
            items = [u for u in lessons if TOPICS[u.issue["id"]].area == area]
            toc.append([2, label[0], p+1])
            r.text(46, 36, "ATRL    /    DQE     ·     FIELD GUIDE    0"+str(n+1), 9, "eb", teal)
            r.text(548, 36, "←  표지로 돌아가기", 10, "kb", teal, "right")
            jump(p, 427, 19, 125, 27, 0)
            r.rule(46, 48, 548, 48, teal, 1.15)
            r.text(46, 87, label[0], 24, "ke")
            r.text(548, 84, f"{len(items)}강", 13, "ke", teal, "right")
            r.text(46, 115, questions[0], 12.3, "kb", muted, maxw=501)
            r.text(46, 140, "행을 누르면 강의로 이동합니다. 오른쪽에는 원문에서 검토한 기법과 모형을 표시했습니다.", 9, "ko", muted)
            y = 155
            title, transfer, compare = TRANSFER[area]
            step = min(106, (494 - 25*len(compare))/len(items))
            for u in items:
                topic = TOPICS[u.issue["id"]]
                tag = " · ".join(METHODS[k][0] for k in topic.methods.split())
                r.rule(46, y, 548, y)
                r.text(47, y+17, u.num, 10.3, "eb", teal)
                r.text(74, y+17, u.title, 11.2, "ke", maxw=322)
                r.text(547, y+17, tag, 9.4, "kb", teal, "right", maxw=144)
                r.paragraph(y+34, topic.scope[0], x=74, w=474, size=10.2, lead=14.2, color=muted, cap=2)
                jump(p, 45, y, 505, step, first(u.i))
                toc.append([3, u.num+"  "+u.title, first(u.i)+1])
                y += step
            if compare:
                r.rule(46, y, 548, y)
                y += 11
            for i in compare:
                shared = {9: "MaxCut", 19: "QAE", 12: "HHL", 24: "QAE", 11: "QAE", 18: "QUBO"}
                r.text(47, y+11, shared[i]+"  /  "+lessons[i-1].num, 9, "ke", orange)
                r.text(129, y+11, lessons[i-1].title+"  →", 10, "kb", ink, maxw=410)
                jump(p, 45, y-3, 505, 22, first(i))
                y += 25
            y = max(561, y+10)
            r.box(y, 94, title, transfer)
            r.text(46, y+119, "모든 분야의 공통 기초     /     03   진폭 변환과 수락 비용     →", 10, "kb", teal)
            jump(p, 45, y+100, 498, 27, first(3))
            r.rule(46, 789, 548, 789)
            r.text(46, 809, "Agentic Tech Review Letters      /      분야별 길잡이", 8.7, "kb", muted)
            r.text(548, 809, str(p+1)+"   /   106", 9, "eb", teal, "right")
            r.c.showPage()
        r.c.save()
        with fitz.open(extra) as fields:
            doc.insert_pdf(fields)
    toc.append([2, "공통 기초  ·  03  진폭 변환과 수락 비용", first(3)+1])
    for page, rect, to in links:
        doc[page].insert_link({"kind": fitz.LINK_GOTO, "page": to, "from": rect, "to": fitz.Point(0, 0)})
    doc.set_toc(toc, collapse=1)
    doc.save(destination, garbage=4, deflate=True)
    doc.close()


if __name__ == "__main__":
    extend(Path(sys.argv[1]), Path(sys.argv[2]))
