"""HTPM 4.6. Reconcile the released 4.5 baseline, calculate changes and stress-test ranks."""
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from datetime import date
from itertools import combinations
from math import isclose
from pathlib import Path

from .core import fingerprint, require
from .evidence_4_6 import evidence
from .forecast_4_5 import DEFAULT_INPUT, score_policy
from .pipeline import load
from .scoring_4_6 import score_season

VERSION = "4.6"
RELEASE_SNAPSHOT = "fe90af4ab4824d5c"
PARTS = "AEOKPCN"
STAGES = {
    "previous": "4.5 正式榜",
    "tiers": "仅重分档",
    "order": "再对齐档内顺序",
    "core": "再停用年度校正 H",
    "stats": "再换统计与分项算法",
    "notes": "再更新逐站奖项评语",
    "resume": "再移除重复履历倍率",
    "curve": "再调整荣誉曲线",
    "current": "再平滑高峰上限 · 4.6",
}


def align(ev, people):
    aliases = ev.config["previous_ids"]
    prev = {row["id"]:row for row in ev.previous["players"]}
    joined = {}
    for p in people:
        pid = p["id"]
        old_id = aliases.get(pid, pid)
        prior = prev.get(old_id)
        ids = [old_id] if prior else []
        if pid == "kair0n-":
            # Two unranked fragments in 4.5. Only the observed map counts can be added.
            ids.append("kair0n")
            require(p["hltv_id"] == 19920 and not any(prev[i]["rank"] for i in ids),
                    "旧版重名片段资格异常")
        joined[pid] = ids
        p["previous_ids"] = ids
        p["previous_maps"] = sum(prev[i]["details"]["main"]["maps"] for i in ids)
        p["previous_rank"] = prior["rank"] if prior else None
        p["previous_score"] = prior["score"] if p["previous_rank"] else None
        p["previous_contributions"] = prior["contributions"] if p["previous_rank"] else {}
        p["rank_change"] = p["score_change"] = None
        p["contribution_changes"] = {}
        if p["previous_rank"]:
            require(p["eligible"], "原有入榜选手丢失 " + pid)
            p["rank_change"] = p["previous_rank"]-p["rank"]
            p["score_change"] = p["score"]-p["previous_score"]
            p["contribution_changes"] = {k:v-prior["contributions"][k] for k,v in p["contributions"].items()}
            require(isclose(sum(p["contribution_changes"].values()), p["score_change"], abs_tol=1e-10),
                    "分项未对齐 " + pid)
    require(Counter(k for ids in joined.values() for k in ids) == Counter(prev.keys())
            and {k for k,v in joined.items() if not v} == {"daps"}, "跨表选手 ID 未完全核对")
    return {old:new for new,ids in joined.items() for old in ids}


def ranking(rows, *, core=False, fixed=None, remap=None):
    """Represent trials compactly. Ineligible players never consume ranks."""
    pairs = []
    for p in rows:
        if not p["eligible"]:
            continue
        pid = (remap or {}).get(p["id"],p["id"])
        points = p["portable"] if core else p["score"]
        pairs.append((pid,points+(fixed or {}).get(pid,0.)))
    pairs.sort(key=lambda r: (-r[1], r[0]))
    return {pid:dict(rank=i, score=points) for i,(pid,points) in enumerate(pairs,1)}


def transition(ev, people, weights, remap):
    """Sequential replacements. These are conditional effects, not additive causal estimates."""
    ctx = ev.baseline_ctx
    opts = deepcopy(ctx[2])
    opts["tier_overrides"] = ev.scope["tiers"]
    def legacy():
        return score_policy((*ctx[:2],opts,*ctx[3:]))
    raised,_ = legacy()
    opts.update(within_tier_reference_share=1.,
                reference_percent={e:50*w["event_factor"]/w["tier_mean"] for e,w in weights.items()})
    ordered, config = legacy()
    require(all(isclose(config["event_policies"][e]["event_factor"],w["event_factor"])
                for e,w in weights.items()), "新旧档序因子未对齐")
    bridge = dict(resume_shrink=.25, award_linear_share=0., soft_peak_start=100)
    prior_signals = {(e,a["evps"][0]):a["first_evp_context"] for e,a in ev.awards.items()
                     if a.get("first_evp_context")}
    values = {
        "previous": ranking(ev.previous["players"], remap=remap),
        "tiers": ranking(raised, remap=remap),
        "order": ranking(ordered, remap=remap),
        "core": ranking(ordered, core=True, remap=remap),
        "stats": ranking(score_season(replace(ev,signals=prior_signals),bridge)[0]),
        "notes": ranking(score_season(ev,bridge)[0]),
        "resume": ranking(score_season(ev,dict(award_linear_share=0.,soft_peak_start=100))[0]),
        "curve": ranking(score_season(ev,dict(soft_peak_start=100))[0]),
        "current": ranking(people),
    }
    for p in people:
        if p["eligible"]:
            p["transition"] = {k:rows.get(p["id"]) for k,rows in values.items()}
            if p["previous_rank"]:
                require(p["transition"]["previous"] == dict(rank=p["previous_rank"],score=p["previous_score"]),
                        "旧榜排名不符")
            require(p["transition"]["current"] == dict(rank=p["rank"],score=p["score"]), "终点未对齐")
    return dict(STAGES)


def scenarios(c):
    """Predefined local changes plus clearly marked legacy comparisons."""
    for key,label,opts in [
        ("main","4.6 主方案",{}),
        ("flat","同档等权",dict(order_step=0.)),
        ("wide","同档步长 2%",dict(order_step=.02)),
        ("tiers_only","E 全用分档",dict(whole_rating_share=0.)),
        ("annual_half","E 合并表占一半",dict(whole_rating_share=.5)),
        ("pressure_direct","K 分档占 25%",dict(tier_playoff_share=.25)),
        ("pressure_tier","K 分档占 75%",dict(tier_playoff_share=.75)),
        ("ten_only","O 只用对前十",dict(top5_residual=0.)),
        ("no_notes","不采纳逐站争奖评语",{}),
        ("full_bounty","Bounty S1 不减 MVP 差额",dict(weak_mvp_gap_retained=1.)),
        ("no_dominance","无 MVP 统治加分",dict(mvp_dominance_cap=0.)),
        ("no_win","胜图份额回到整站",dict(quality_mix=dict(event=.65,playoff=.35,win=0.))),
        ("hard_peak","P 回到 100 硬上限",dict(soft_peak_start=100)),
        ("legacy_resume","恢复 4.5 履历倍率",dict(resume_shrink=.25)),
        ("exponential","A 只用指数曲线",dict(award_linear_share=0.)),
        ("legacy_h","加回 4.5 原榜固定 H",{}),
    ]:
        yield key, label, opts
    for key,label,changes in [
        ("awards","荣誉加 4 分",dict(A=4,E=-2,O=-1,K=-1)),
        ("rating","整站与对手合计加 4 分",dict(A=-4,E=2,O=2)),
        ("pressure","关键阶段加 4 分",dict(A=-2,E=-2,K=4)),
        ("sample","覆盖加 4 分",dict(A=-2,E=-2,N=4)),
    ]:
        yield key,label,dict(weights={k:v+changes.get(k,0) for k,v in c["weights"].items()})


def stress(ev, people):
    results = {}
    prior = {p["id"]:p["previous_contributions"].get("H",0.) for p in people}
    eligible = {p["id"] for p in people if p["eligible"]}
    for key, label, opts in scenarios(ev.config):
        trial = people if key in ("main","legacy_h") else score_season(ev,opts,editorial=key!="no_notes")[0]
        ranks = ranking(trial,fixed=prior if key=="legacy_h" else None)
        require(set(ranks) == eligible, "试算中资格漂移")
        ids = list(ranks)
        results[key] = dict(label=label, overrides=opts, use_notes=key!="no_notes", fixed_H=key=="legacy_h",
                            first_25=ids[:25], margins={str(i):ranks[ids[i-1]]["score"]-ranks[ids[i]]["score"]
                                                       for i in (1,3,4,10,20)})
        for p in people:
            if p["eligible"]:
                p.setdefault("scenarios",{})[key] = ranks[p["id"]]
    for p in people:
        if p["eligible"]:
            runs = [t["rank"] for t in p["scenarios"].values()]
            p["sensitivity"] = dict(best=min(runs), worst=max(runs), top10=sum(i<=10 for i in runs),
                                    top20=sum(i<=20 for i in runs))
    return results


def crossover(a, b, source, target, weights):
    """Move weight from one feature to another until the two players tie."""
    edge = {k:(a["features"][k]-b["features"][k])/100 for k in (source,target)}
    loss = edge[source]-edge[target]
    if loss <= 0:
        return None
    amount = (a["score"]-b["score"])/loss
    if amount > weights[source]:
        return None
    return dict(leader=a["id"], challenger=b["id"], source=source, target=target,
                weight_transfer=amount, tied_score=a["score"]+amount*(a["features"][target]-a["features"][source])/100)


def calculate(folder=None, today=None):
    if folder is not None:
        require(Path(folder).resolve() == DEFAULT_INPUT.resolve(), "4.6 使用固定的官方表，单独导入请使用 --model 4.5 --input DIR")
    ev = evidence()
    c = ev.config
    require(today is None or today >= date.fromisoformat(c["released_on"]), "4.6 不能用于更早的预测日期")
    people, weights = score_season(ev, detailed=True)
    remap = align(ev,people)
    steps = transition(ev,people,weights,remap)
    trials = stress(ev,people)
    eligible = [p for p in people if p["eligible"]]
    for i, p in enumerate(eligible):
        p["gap_above"] = eligible[i-1]["score"]-p["score"] if i else None
        p["gap_below"] = p["score"]-eligible[i+1]["score"] if i+1 < len(eligible) else None
    pairs = [(a,b) for es in ev.scope["order"].values() for a,b in combinations(es,2)]
    require(all(weights[a]["mvp_base_points"]>weights[b]["mvp_base_points"] for a,b in pairs), "官方档内顺序不符")
    audit = dict(ev.audit, eligible=len(eligible), previous_eligible=sum(bool(p["previous_rank"]) for p in people),
                 newly_eligible=[p["name"] for p in eligible if not p["previous_rank"]],
                 tier_change=[e for e,w in weights.items() if w["previous_tier"]!=w["tier"]],
                 ordered_pairs=len(pairs),
                 previous_reversed=[[a,b] for a,b in pairs if weights[a]["previous_mvp"]<weights[b]["previous_mvp"]],
                 old_peak_capped=[p["name"] for p in ev.previous["players"] if p["eligible"] and p["features"]["P"]>=100],
                 old_signal_count=sum(bool(a.get("first_evp_context")) for a in ev.awards.values()))
    crossovers = [crossover(eligible[i-1],eligible[i],"A",target,c["weights"])
                  for i,target in ((10,"O"),(13,"O"),(14,"N"),(20,"N"))]
    return dict(version=c["version"], state="formal", cutoff=c["released_on"], award_cutoff=c["award_cutoff"],
                event_cutoff=c["event_cutoff"], comparison_version=ev.previous["version"],
                config_fingerprint=fingerprint(c), config=c, official=load("data/reference/official_tiers_2026.json"),
                weights=c["weights"], tier_shares=c["tier_shares"], majors=ev.scope["order"]["Major"],
                scope=list(weights), event_weights=weights, stats_sources=ev.sources, audit=audit,
                award_signals=list(ev.signals.values()), transition=steps, scenarios=trials,
                crossovers=[v for v in crossovers if v is not None], players=people)
