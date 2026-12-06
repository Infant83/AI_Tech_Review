서로 다른 대칭 섹터의 얽힘 스펙트럼을 한 그림에서 비교할 때, 가장 낮은 준위를 어디에 놓고 첫 간격을 얼마로 맞췄는지가 중요하다. Xu·Pollmann·Knap의 일차원 gapless SPT 연구에서는 같은 양자상 안에서도 얽힘 경계조건에 따라 준위 계열이 달라진다. 그림의 세로축 Δ는 물리적 여기 에너지나 밀도행렬의 원 고유값이 아니라, 이동하고 재규격화한 얽힘 준위다.<span class="citation">[<a href="#ref-1">1</a>]</span>

이번에는 연결된 공개 자료 v1의 코드를 처음 정적으로 읽었다. 코드는 iMPS의 정준 텐서로 유효 밀도행렬 블록을 만든다. 두 블록 대각원소의 총합으로 함께 정규화한 뒤 고유값 p에서 −log(p)로 얽힘 에너지를 얻는다. 그림을 만드는 단계에서는 θ=0과 π/10의 두 섹터에 한 배열의 공통 기준을 적용한다. 반면 θ=π/4 패널은 각 섹터의 최저 준위와 첫 간격을 각각 맞춘다. 원 밀도행렬의 정규화와 표시 눈금의 선택을 구별해야 한다.<span class="citation">[<a href="#ref-2">2</a>]</span>

이 눈금은 상대적인 준위 계열을 CFT 예측과 비교하게 해 준다. θ=π/4에서 표시된 Δ가 겹친다는 사실만으로 원 얽힘 에너지의 절대 일치를 이번에 새로 검증한 것은 아니다. 원 값이 실제 다르다는 판정도 아니다. 보호 축퇴의 대칭 근거를 읽는 일과, 표시 전의 값을 같은 기준으로 대조하는 수치 검증은 각각 확인할 대상이 있다.<span class="citation">[<a href="#ref-1">1</a>, <a href="#ref-2">2</a>]</span>

공통 눈금에서는 두 섹터 사이의 상대 높이와 간격을 비교할 수 있다. 각 섹터의 원점과 첫 간격을 따로 맞추면, 각 섹터 안의 간격비와 준위 계열의 모양이 비교의 중심이 된다. 전날의 [얽힘 경계 기획](https://infant83.io/AI_Tech_Review/briefings/research/2026-12-05/)에는 이 두 비교가 각각 알려 주는 정보를 보탠다.<span class="citation">[<a href="#ref-3">3</a>]</span>

## References

<ol class="reference-list">
<li id="ref-1">W.-T. Xu, F. Pollmann, and M. Knap, <a href="https://doi.org/10.1103/xwsl-cr4r">Predicting entanglement spectra of gapless symmetry-protected topological states in one dimension</a>, PRX Quantum <strong>7</strong>, 043044 (2026).</li>
<li id="ref-2">W.-T. Xu, F. Pollmann, and M. Knap, <a href="https://doi.org/10.5281/zenodo.19412656">A Framework for Predicting Entanglement Spectra of Gapless Symmetry-Protected Topological States in One Dimension</a>, Zenodo, v1 (2026).</li>
<li id="ref-3">H.-J. Kim, <a href="https://infant83.io/AI_Tech_Review/briefings/research/2026-12-05/">일 추출의 양자 자원과 얽힘 경계</a>, Agentic Tech Review Letters (5 December 2026).</li>
</ol>

## 작성·검증

편집부(AEDAUT)의 root가 공개 MATLAB 그리기 코드와 보존한 정식 본문의 재규격화 식·Fig.3 캡션을 대조해 한영 글을 작성했다. 담당자가 연결 Python·입력 메타데이터를 정적으로 읽고 비작성 담당자가 과학·서지·판본·한영 대응을 교차 감수했다. 12월5일의 원문·그림 감수는 재사용했고 원 코드를 실행하거나 수렴·논문 결과를 독립 재현하지 않았다. 자세한 범위는 PDF에 기록했다. 자료 v1은4월4일, 논문은12월4일 공개됐고 이번 정적 독해·원호·근거 기준일은12월6일이다. 별도 사람의 문장 단위 검토는 기록되지 않았다. {{AI_MODEL_DISCLOSURE}}
