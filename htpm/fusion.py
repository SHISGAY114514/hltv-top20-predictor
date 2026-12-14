"""Version 4.5 event policy. No player outcomes or annual labels enter this module."""
from collections import defaultdict
from math import isclose
from statistics import mean

from .core import number, require


def set_shares(config, options):
    shares = options["tier_shares"]
    require(shares.keys() == config["tier_shares"].keys(), "赛事分档不完整")
    for value in shares.values():
        number(value, 0, 1, "分档份额")
    require(isclose(sum(shares.values()), 1., abs_tol=1e-12), "五档赛事份额合计必须为 1")
    config["tier_shares"] = dict(shares)
    shrink = options["resume_shrink"]
    number(shrink, 0, 1, "履历系数收缩比例")
    config["tier_resume_factors"] = {
        tier: value + shrink * (1. - value)
        for tier, value in config["tier_resume_factors"].items()
    }


def blend(policies, base, config, options):
    """Keep each revised tier's mean strength and each event's relative stage factors."""
    weights = options["reference_percent"]
    share = options["within_tier_reference_share"]
    number(share, 0, 1, "档内参考占比")
    require(set(policies) == set(weights), "赛事参考百分比与赛历不符")
    by_tier = defaultdict(list)
    for event, p in policies.items():
        number(weights[event], 0.01, 100, event)
        by_tier[p["tier"]].append(event)
    require(set(by_tier) == set(config["tier_shares"]), "分档中存在空档")
    for tier, names in by_tier.items():
        avg = mean(policies[e]["event_factor"] for e in names)
        avg_w = mean(weights[e] for e in names)
        for e in names:
            p = policies[e]
            raw = p["event_factor"]
            target = avg * (weights[e] / avg_w)
            factor = raw + share * (target - raw)
            ratio = factor / raw
            honor = factor * config["tier_resume_factors"][tier] * base["honor_factors"].get(e, 1.)
            p.update(observed_factor=raw, reference_percent=weights[e], reference_factor=target,
                     event_factor=factor, honor_multiplier=honor,
                     mvp_base_points=base["tiers"][tier]["MVP"] * honor,
                     stage_factors={k: v * ratio for k, v in p["stage_factors"].items()})
        require(isclose(mean(policies[e]["event_factor"] for e in names), avg), "档内平均强度漂移")
