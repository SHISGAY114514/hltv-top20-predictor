"""Conditional sensitivity to changing the seven top-level weights together.

The score is linear in these weights once each player's seven features are fixed.
The complete integer grid is a diagnostic, with no probability model.
"""
from collections import Counter
from itertools import product
from math import isclose

from .core import require
from .forecast_4_6 import PARTS


def shifts(radius):
    """All integer changes with zero sum. Derive the last delta exactly."""
    for ds in product(range(-radius,radius+1),repeat=len(PARTS)-1):
        last=-sum(ds)
        if abs(last)<=radius:
            yield (*ds,last)


def grid(people,radius):
    features=[(p["id"],p["score"],*(p["features"][k]/100 for k in PARTS)) for p in people]
    count=same=0
    base=[p["id"] for p in people]
    cut={k:Counter() for k in (1,4,10,19,20,21)}
    distributions={pid:Counter() for pid in base[:25]}
    new=Counter()
    roster=set(base[:20])
    for da,de,do,dk,dp,dc,dn in shifts(radius):
        # Keep the same unrounded tie-break as the main forecast.
        scores=sorted((-(s+da*a+de*e+do*o+dk*k+dp*p+dc*c+dn*n),pid) for pid,s,a,e,o,k,p,c,n in features)
        count+=1
        top=[item[1] for item in scores[:20]]
        same+=top==base[:20]
        new.update(set(top)-roster)
        for rank,counts in cut.items():
            counts[scores[rank-1][1]]+=1
        for rank,(_,pid) in enumerate(scores,1):
            if pid in distributions:
                distributions[pid][rank]+=1
    def summarize(counter):
        return dict(best=min(counter),worst=max(counter),top10=sum(n for k,n in counter.items() if k<=10),
                    top20=sum(n for k,n in counter.items() if k<=20),ranks={str(k):n for k,n in sorted(counter.items())})
    return dict(max_shift=radius, runs=count, same_order_top20=same, additions=dict(sorted(new.items())),
                occupants={str(k):dict(sorted(h.items())) for k,h in cut.items()},
                players={k:summarize(v) for k,v in distributions.items()})


def pair_limit(p,q):
    """Exact maximum loss per point under a zero-sum L-infinity change, for radius up to four."""
    diff=sorted(((p["features"][k]-q["features"][k])/100,k) for k in PARTS)
    half=len(PARTS)//2
    loss=sum(v for v,k in diff[-half:])-sum(v for v,k in diff[:half])
    if loss<=0:
        return None
    gap=p["score"]-q["score"]
    return dict(leader=p["id"],challenger=q["id"],margin=gap,loss_per_point=loss,
                decrease=[k for _,k in diff[-half:]],increase=[k for _,k in diff[:half]],
                radius_lower_bound=gap/loss, gap_at_two=gap-2*loss)


def stress_report(s):
    people=[p for p in s["players"] if p["eligible"]]
    require(min(s["weights"][k] for k in PARTS)>=2 and len(PARTS)==7,"七项权重不足以覆盖调权范围")
    require(all(isclose(p["score"],sum(p["features"][k]*s["weights"][k]/100 for k in PARTS),abs_tol=1e-10)
                for p in people),"存在不可按七项线性调权的分数")
    # At a cut, test every incumbent against every challenger, not only the adjacent pair.
    cuts={}
    for i,a in enumerate(people[:20],1):
        for j,b in enumerate(people[i:],i+1):
            pair=pair_limit(a,b)
            if pair:
                for pos in range(i,min(j,21)):
                    if pos not in cuts or pair["radius_lower_bound"]<cuts[pos]["radius_lower_bound"]:
                        cuts[pos]=pair
    max_exact=min(s["weights"][k] for k in PARTS)
    require(set(cuts)==set(range(1,21)),"分界验证缺失")
    return dict(version=s["version"], config=s["config_fingerprint"], part_order=PARTS,
                interpretation="固定各分项，只联动七项年度权重，总和 100。整数格点均逐一枚举，计数不代表概率。",
                radius_contract="每项最大增减按百分点计。打平半径不超过最小主权重时精确，超出只给下界。",
                exact_up_to=max_exact, continuous_cuts={str(k):v for k,v in sorted(cuts.items())},
                grids={str(radius):grid(people,radius) for radius in (1,2)})
