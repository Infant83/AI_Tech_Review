"""Recompute every count in Figs. 1 and 2 from the editable article inputs."""
import json, itertools, math
from pathlib import Path
v=Path(__file__).resolve().parent.parent
for n in ('ko','en'):
 o=json.loads((v/f'artifacts/example-{n}.json').read_text())['observations']
 people,pc,phone=[set(o[k]) for k in ('assigned','screen_opened_on_computer','screen_opened_on_phone')]
 assert pc & phone == {'D'} and pc|phone<=people and len(pc|phone)==9 and len(pc)==7 and len(phone)==3 and len(people)==12
 unions={len(set(x)|set(y)) for x in itertools.combinations(people,7) for y in itertools.combinations(people,3)}
 assert unions=={7,8,9,10}
print('7 of 12 x 3 of 12',math.comb(12,7)*math.comb(12,3),sorted(unions))
for i in range(60,91):
 a=math.radians(i)
 pairs=[abs(u-z) for u,z in itertools.combinations([0,1,complex(math.cos(a),math.sin(a)),1+complex(math.cos(a),math.sin(a))],2)]
 assert sum(math.isclose(d,1) for d in pairs)==(5 if i==60 else 4)
print("Four point configurations checked for each integer angle from 60 to 90 degrees")
