"""Frozen inputs. The 2026 computation never loads 2025 outcomes or player ratings."""
from dataclasses import dataclass
from math import isclose
from statistics import mean

from .core import fingerprint, number, require
from .event_policy import attach_vps, event_policy
from .forecast_4_2 import settings
from .official_4_6 import TIERS, calendar, validate_stats
from .pipeline import load
from .season import season_inputs


@dataclass
class Evidence:
    scope: dict
    names: dict
    stats: dict
    sources: dict
    awards: dict
    signals: dict
    observed: dict
    config: dict
    base: dict
    legacy: dict
    audit: dict
    previous: dict
    baseline_ctx: tuple


def validate_config(c):
    require(c["version"] == "HTPM-4.6", "版本错误")
    require(set(c["weights"]) == set("AEOKPTCN") and c["weights"]["T"] == 0, "核心指标不符")
    for key, total in (("weights", 100), ("tier_shares", 1), ("quality_mix", 1)):
        for v in c[key].values():
            number(v, 0, total, key)
        require(isclose(sum(c[key].values()), total, abs_tol=1e-12), "分配合计错误 " + key)
    require(set(c["tier_shares"]) == set(TIERS), "分档参数不完整")
    require(set(c["quality_mix"]) == {"event", "playoff", "win"}, "表现质量输入不完整")
    require(set(c["coverage_targets"]) == {"year","elite","top10","eliteplayoff"} and
            set(c["pressure_residuals"]) == {"eliteplayoff","final","top10playoff"}, "切片不完整")
    for k in ("minimum_discovery_events", "minimum_discovery_maps"):
        require(type(c[k]) is int and c[k] > 0, "观察门槛不合法 " + k)
    number(c["rating_center"], .8, 1.5, "Rating 换算中心")
    number(c["order_step"], 0, 0.05, "档序间隔")
    number(c["soft_peak_start"], 50, 100, "高峰压缩起点")
    number(c["linear_limit_in_scales"], 1, 10, "荣誉线性区间")
    for k in ("resume_shrink", "award_linear_share", "whole_rating_share", "top5_residual", "tier_playoff_share",
              "honor_quality_span", "mvp_dominance_cap", "event_credit_share", "similar_credit_floor",
              "close_gap_credit", "weak_mvp_gap_retained", "contender_gap_credit"):
        number(c[k], 0, 1, k)
    for params in ("coverage_targets", "pressure_residuals"):
        for w, n in c[params].values():
            number(w, 0, 1, params)
            number(n, 1, 1000, params)
        mass = sum(p[0] for p in c[params].values())
        require(isclose(mass, 1) if params == "coverage_targets" else mass <= 1, "分组份额不符")
    number(c["rating_slope"], .001, .1, "Rating 换算斜率")
    number(c["win_prior_rounds"], 1, 10000, "胜图先验回合数")


def verify_archive(scope, stats, names):
    """Check the 17 December candidate data against this independent event-by-event export."""
    archive = load("data/2026/singapore_20261217/aggregate.json")
    ids = {n.casefold(): k for k, n in names.items()}
    matches = 0
    for player in archive["players"]:
        for event in player["events"]:
            if event["in_scope"]:
                sheet = stats[scope["events"][event["name"]]]
                record = sheet[ids[player["id"]]]
                require((record.maps, record.rating) == (event["maps"], event["rating"]),
                        "不一致的逐站统计 " + player["name"] + "/" + event["name"])
                matches += 1
    return matches


def editorial(year, awards):
    """Only attach named, sourced signals. No yearly finishing positions enter scoring."""
    signals = {}
    if year == 2026:
        records = load("data/reference/award_grades_2026.json")["evidence"]
        for r in records:
            event, pid, kind = r["event"], r["player"], r["signal"]
            a = awards[event]
            require(r["source"] == a["source"] and r["note"] and (event, pid) not in signals,
                    "重复或错误的逐站评语 " + event)
            require((kind == "weak_mvp" and pid == a["mvp"]) or
                    (kind in ("close", "clear", "similar", "contender") and pid in a["evps"]),
                    "评语与获奖人不符 " + event)
            signals[event, pid] = r
    else:
        for event, row in load("data/reference/first_evp_context.json")["2025"].items():
            pid, kind, note = row
            require(awards[event]["evps"][0] == pid, "2025 评语与获奖人不符")
            if event == "BLAST Bounty S1":
                kind = "similar"
            signals[event, pid] = dict(event=event, player=pid, signal=kind, note=note,
                                       source=awards[event]["source"])
    return signals


def evidence(year=2026):
    c = load("config/season_4_6.json")
    validate_config(c)
    pins = dict(c["input_fingerprints"]) if year == 2026 else dict(c["replay_fingerprints"])
    for file, digest in pins.items():
        require(fingerprint(load(file)) == digest, "发布输入已改变 " + file)
    scope = calendar(year)
    data = load(f"data/{year}/hltv_4_6.json")
    names, stats = validate_stats(data, scope)
    require(len({n.casefold() for n in names.values()}) == len(names), "同名选手须改用编号映射")
    sources = {k: v["url"] for k, v in data["tables"].items()}
    base = load("config/model.json")
    legacy = load("config/season_model.json")
    legacy["vp_fraction_of_basic_evp"] = load("config/season_4_3.json")["vp_fraction_of_basic_evp"]
    prev, ctx = {}, ()
    audit = dict(retrieved_on=data["retrieved_on"], stats_fingerprint=fingerprint(data),
                 tables=len(stats), records=sum(map(len, stats.values())), players=len(names),
                 maps={k: data["tables"][k]["page_maps"] for k in ("year","elite","majors","pre","playoff",
                       "eliteplayoff","bigplayoff","final")}, rounds=sum(r.rounds for r in stats["year"].values())//10)
    if year == 2026:
        from .forecast_4_5 import context
        ctx = context()
        prev = load(f"output/forecast_4_5/formal/{c['comparison_snapshot']}/scores.json")
        require(fingerprint(prev) == c["comparison_fingerprint"] and prev["cutoff"] == c["award_cutoff"]
                and data["retrieved_on"] == c["released_on"] and ctx[3]["cutoff"] == c["award_cutoff"],
                "正式榜、奖项或取数日期不符")
        observed = {e: p["observed_factor"] for e, p in prev["event_weights"].items()}
        awards = ctx[0][1]
        require(fingerprint(awards) == "1086bbfb4fb661d5ac9de15a8ab84882de9c383b79ba7485d425cf5091ec02fa",
                "正式奖项与 12 月 17 日的记录不一致")
        audit.update(previous_maps=sum(p["details"]["main"]["maps"] for p in prev["players"])//10,
                     aligned_archive_cells=verify_archive(scope, stats, names))
    else:
        _, cfg, _ = settings()
        cfg.update(load("config/season_4_3.json"))
        cfg["big_event_resume_adjustments"] = {}
        inputs = season_inputs(2025, detailed_rosters=True, preserve_unknown=True)
        attach_vps(inputs, load("data/reference/official_vps_4_3.json")["2025"], "2025-12-23")
        raw = event_policy(inputs, 2025, cfg, constrain_history=False)
        observed = {e: p["event_factor"] for e, p in raw.items()}
        awards = inputs[1]
    require(set(awards) == set(observed) == set(scope["events"]), "奖项、赛历或分档不符")
    for event, a in awards.items():
        pids = [a["mvp"], *a["evps"], *a.get("unranked_evps", []), *a.get("verified_vps", {})]
        require(a["mvp"] and len(pids) == len(set(pids)), "缺 MVP 或奖项重复 " + event)
        missing = set(pids) - {names[i].casefold() for i in stats[scope["events"][event]]}
        # The London EVP extended to online groups. Never impute a LAN game.
        require(not missing or (year, event, missing) == (2025, "BLAST Open S2", {"donk"}),
                "获奖人缺少正赛记录 " + event)
    signals = editorial(year, awards)
    audit.update(signal_count=len(signals), vp_count=sum(len(a.get("verified_vps", {})) for a in awards.values()),
                 mvp_count=len(awards), evp_count=sum(len(a["evps"])+len(a.get("unranked_evps", []))
                                                  for a in awards.values()))
    return Evidence(scope, names, stats, sources, awards, signals, observed, c, base, legacy, audit, prev, ctx)


def policies(ev, c):
    """Tier means carry across from roster/format measurements. Only published order sets the deviations."""
    validate_config(c)
    policies = {}
    for tier in TIERS:
        events = ev.scope["order"][tier]
        avg = mean(ev.observed[e] for e in events)
        old_mult = ev.legacy["tier_resume_factors"][tier]
        mult = old_mult + (1-old_mult)*c["resume_shrink"]
        for rank, event in enumerate(events, 1):
            factor = avg * (1 + c["order_step"]*((len(events)+1)/2-rank))
            honor = factor * mult
            eid = ev.scope["events"][event]
            old = ev.previous.get("event_weights", {}).get(event, {})
            policies[event] = dict(tier=tier, event_id=int(eid), official_order=rank,
                maps=sum(r.maps for r in ev.stats[eid].values())//10,
                playoff_maps=sum(r.maps for r in ev.stats["po"+eid].values())//10,
                observed_factor=ev.observed[event], tier_mean=avg, event_factor=factor,
                resume_factor=mult, honor_multiplier=honor,
                mvp_base_points=ev.base["tiers"][tier]["MVP"]*honor,
                previous_tier=old.get("tier"), previous_mvp=old.get("mvp_base_points"),
                source=ev.awards[event]["source"])
        require(isclose(mean(policies[e]["event_factor"] for e in events), avg), "档内均值改变")
    return policies
