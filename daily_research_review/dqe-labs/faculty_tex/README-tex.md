# 양자계산과 의사결정

main.pdf는 24강 전체를 담은 A4 강의노트다. 2쪽 차례와 PDF 책갈피로 각 강의에 이동할 수 있다. 3~4쪽은 공통 개념과 실습 방법이다. 1~23강은 각 세 쪽에 문제, 풀이, 회로 검산을 담았다. 24강은 74~80쪽이다. 노트북은 상위 폴더의 notebooks에서 같은 번호를 찾는다.

## 편집과 재조판

UTF-8로 편집한다. main.tex에서 차례와 강의별 소스를 불러온다. introduction.tex는 앞부분, style.tex는 글꼴과 조판, lectures는 강의 본문, figures는 TikZ 그림이다. 24강의 그림 일부는 강의 본문 안에 있다. wind에는 마지막 강의의 코드와 표준 라이브러리 검산기가 있다.

TeX Live의 XeLaTeX, ko.TeX, TeX Gyre, TikZ 등을 사용한다. 제작 환경은 Asta Sans Regular와 Bold를 썼다. 대체 글꼴은 Noto Sans CJK KR, UnDotum 순서이며 다른 글꼴에서는 줄바꿈과 쪽수를 재확인한다. 이 폴더에서 다음 명령을 차례로 실행한다.

    xelatex -no-shell-escape -halt-on-error main.tex
    xelatex -no-shell-escape -halt-on-error main.tex

24강에 나오는 검산 명령은 wind 폴더 안에서 실행한다. 수치와 회로는 교육용이다. 차트의 값은 계산 예시이고 실제 양자 장치의 성능 측정값은 없다.
