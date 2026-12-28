"""Render a figure from the exact PDF bounding box recorded by XeLaTeX."""
from base64 import b64encode
from html import escape
from methods import STEPS, SOURCES
from orientation import lesson
from course import get

# The diagrams have Korean labels. These are reading cues for English readers.
CAPTIONS = [
    "Choose two route columns. Count the dots across each order row, then read the squared error for that count on the right.",
    "Each barrier starts from its own reactant reference. The second plot magnifies two downward corrections. Their difference moves the barrier.",
    "Each address bit controls its matching work bit. Follow address 10 and look at the sign in the row where both work bits return zero.",
    "The ray meets the budget line at the square and the unit circle at the dot. Squaring an amplitude gives an area, hence a probability.",
    "The two sets of points show the chances of at least one success after a fixed number of draws. Compare requests along the same vertical line.",
    "One generator can operate on either bold segment. With both online, the allowed outputs fill the hatched rectangle, including its boundary.",
    "Both models agree on the solid training edge. Compare the two dashed similarities to the new molecule before applying the regression weights.",
    "Suppliers B and C use one hub. A circle denotes service and a cross an outage. The two suppliers can fail together in the same scenario.",
    "Two triangles share edge BC. Move B alone to channel 1. The weight of AB moves from the interference total to the cut.",
    "Both barriers start at the same intermediate R. The right panel enlarges the tops so you can compare the two corrections.",
    "Read the first and second specimens by row and column. Only the hatched cells require another test. Perfectly clustered outcomes occupy the diagonal.",
    "Heavy bars mark buses. Arrows define positive flow. A common shift of both angles makes no contribution to their difference.",
    "Circles show opening balances. Each arrow names an instruction. The signs in its column show which bank pays and which receives.",
    "Both peak windows use the same scale. Combine opposite endpoints to find the widest separation allowed by the measurement bounds.",
    "A column represents one route. Sum the dual prices beside its dots and compare with the route cost. The first search uses the four columns on the right.",
    "The two entries count photons in the paths. Compare the changes in output probability near zero for an equal phase shift.",
    "Filled circles count lithium. The two rows have equal composition but different phases of matter. The right panel shows a quantum phase accumulated over two durations.",
    "A and C are close on the mask. In the graph, the bold edge carries two minutes of repair time. C and D have no direct conflict.",
    "Hatching identifies the extra layer of cover. Only the portion to the left of the loss marker contributes to additional recovery.",
    "Coupling splits two energy levels. Half the dashed distance between the tips of the rotating vectors gives the acceptor amplitude magnitude.",
    "Choosing both circled assignments activates both intervals. Filled and open endpoints mark entry and exit. Extra staffing is needed only in the overlap.",
    "Arrows denote spin in two example configurations. Track the signs of the reactant and transition-state corrections in each column.",
    "Follow the circles from 1 to find the complex weights for successive samples. Compare the second weight for opposite frequencies.",
    "Each dot carries 10% probability and shares its cell’s generation and purchase price. The right panel uses an illustrative probability to show the two components of the flag state."
]


def image(pdf, box):
    import fitz
    with fitz.open(stream=pdf, filetype='pdf') as doc:
        clip=fitz.Rect(box)
        assert doc[0].rect.contains(clip) and 100<clip.width<480
        pix=doc[0].get_pixmap(matrix=fitz.Matrix(3.6,3.6),clip=clip,alpha=False)
        data=b64encode(pix.pil_tobytes(format='WEBP',lossless=True,method=5)).decode('ascii')
        return pix.width,pix.height,data


def orientation_html(u, en, art):
    a=lesson(u)
    w,h,data=art
    key, heading, why=STEPS[u.i]
    label,ref=SOURCES[key]
    companion=get(int(a['pair']))
    dest=('../../' if en else '../')+companion.slug+('/en/' if en else '/')
    method=escape(a['method'][en])
    area=escape(a['area'][en])
    cap=escape(CAPTIONS[u.i-1] if en else a['caption'])
    context=escape(a['background_en' if en else 'background'])
    principle=escape(a['principle_en' if en else 'principle'])
    before='Read the diagram' if en else escape(a['bridge'])
    after='Compare with lesson ' if en else '함께 읽기 · '
    name=escape(companion.title_en if en else companion.title)
    step='' if en else f'<h3>{escape(heading)}</h3><p>{escape(why)}</p><p>{escape(a["scope"])}</p>'
    credit='ATRL · Figure 1, Korean notes' if en else 'ATRL 자체 도식 · 강의 그림 1'
    return f"""<!-- dqe-origin --><section class="dq-orientation">
<p class="kicker">{area} &nbsp; / &nbsp; {method}</p>
<p>{context}</p>
<figure style="margin:1rem 0"><strong>{before}</strong>
<img width="{w}" height="{h}" style="display:block;width:100%;height:auto;margin:.8rem auto;background:white" alt="{cap}" src="data:image/webp;base64,{data}">
<figcaption>{cap} <small>· {credit}</small></figcaption></figure>
<h2>{'How the model works' if en else escape(a['algorithm'])}</h2>
<p>{principle}</p>{step}
<p class="note"><a href="{ref}">{escape(label)}</a></p>
<p><a href="{dest}">{after}{companion.num} · {name}</a><br>{escape(a['transfer'][en])}</p>
</section><!-- /dqe-origin -->"""
