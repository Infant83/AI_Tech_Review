"""Compute the ideal binomial distribution and draw the curves for notes.tex.

Python 3.10+. Run in this directory before XeLaTeX. No third-party imports.
"""
from fractions import Fraction as F
from pathlib import Path
from math import ceil, comb, floor, pi, sqrt
from json import dumps

root = Path(__file__).parent
def row_pair(h):
    return [(F(1,10)-h, 2, 180), (F(2,10), 4, 80), (F(3,10), 6, 80), (F(4,10)+h, 8, 80)]
def cash(b, x, c):
    return 60*b+40*max(x-b,0)-c*max(b-x,0)
def mean(b, rows):
    return sum(p*cash(b,x,c) for p,x,c in rows)
def diff(rows):
    return mean(6,rows)-mean(4,rows)

base = row_pair(0)
steps = [cash(6,x,c)-cash(4,x,c) for p,x,c in base]
weights = [p*d for (p,_,_),d in zip(base,steps)]
scale = 280000
z = [F(d+240,280) for d in steps]
a = sum(p*t for (p,_,_),t in zip(base,z))
N = 4096
target = 1000*diff(base)
lo, hi = ceil(N*(a-F(2000,scale))), floor(N*(a+F(2000,scale)))
last4 = ceil(F(N*240000,scale))-1
assert steps==[-240,-40,40,40] and weights==[-24,-8,12,16]
assert (mean(4,base),mean(6,base),target)==(292,288,-4000)
assert diff(row_pair(F(1,70)))==0 and diff(row_pair(F(2,100)))==F(8,5)
assert a==F(59,70) and (lo,hi,last4)==(3424,3481,3510)
assert diff([(p,x,90) for p,x,_ in base])==10
assert diff([(p,x,80) for p,x,_ in base[:-1]]+[(F(1,10),8,180),(F(3,10),8,80)])==16

# Integer weights of Binomial(4096,59/70). No Monte Carlo estimates.
num, den = a.numerator, a.denominator
other = den-num
w = [other**N]
for k in range(N):
    q, r = divmod(w[-1]*(N-k)*num,(k+1)*other)
    assert not r
    w.append(q)
norm = den**N
assert sum(w)==norm
prob = lambda i,j: sum(w[i:j+1])/norm
def path(i,j):
    return ' '.join(f'({(k-3340)*0.061:.4f},{232*w[k]/norm:.6f})' for k in range(i,j+1))
def filled(i,j,color):
    return (rf'\fill[{color}] ({(i-3340)*.061:.4f},0) -- '+
            path(i,j).replace(') (',') -- (')+rf' -- ({(j-3340)*.061:.4f},0) -- cycle;')
(root/'curve.tex').write_text('\n'.join([filled(3340,3560,'pale'),
    filled(lo,hi,'lagoon!56'),filled(last4+1,3560,'amber!82'),
    r'\draw[ink,line width=0.85pt] plot coordinates {'+path(3340,3560)+'};'])+'\n')
p0=8/pi**2
data=dict(N=N,a=str(a),expected_count=float(N*a),
    money_band=[lo,hi],bid_4_last=last4,correct_bid=prob(0,last4),
    accurate_amount=prob(lo,hi),sd_KRW=scale*sqrt(a*(1-a)/N),
    sd_scenario_KRW=1000*sqrt(sum(p*(d-diff(base))**2 for (p,_,_),d in zip(base,steps))),
    at_k3500_KRW=float(scale*F(3500,N)-240000),
    qae_amplitude_bound=pi/512+(pi/512)**2,ideal_median_success_lower_bound=sum(
        comb(7,j)*p0**j*(1-p0)**(7-j) for j in range(4,8)),
    maximum_iteration_ms=str(F(2800,7*511)),serial_ms=7*511+1200,
    shift_a=str(a+F(1,50)), shift_bound_KRW=scale*(2*pi*sqrt((a+F(1,50))*(1-a-F(1,50)))/512+(pi/512)**2),
    baseline_D_KRW=int(target),shift_two_points_D_KRW=int(1000*diff(row_pair(F(1,50)))))
(root/'checked.json').write_text(dumps(data,indent=2)+'\n')
print(dumps(data))
