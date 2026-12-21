"""Matched 2025 diagnostic. This season informed both designs. It is not a future test."""
import json
from collections import Counter
from copy import deepcopy
from itertools import product
from statistics import mean

from .aggregate import score
from .core import fingerprint, require
from .event_policy import apply_stage_context, attach_vps, event_policy
from .evidence_4_6 import evidence
from .forecast_4_2 import atomic_text, individual_reference, settings
from .fusion import set_shares
from .pipeline import ROOT, load
from .scoring_4_6 import score_season
from .season import features, season_inputs
from .season_forecast import metrics, predict

OUTPUT = ROOT / "output/forecast_4_6/replay_2025.json"


def old_replay():
    """4.5 had published a fixed-H diagnostic. Recompute the operational per-policy H as well."""
    from analysis.replay_aggregate_2025 import score_inputs

    _, c, _ = settings()
    c.update(load("config/season_4_3.json"))
    c.update(opponent_bands=load("config/season_4_4.json")["opponent_bands"], big_event_resume_adjustments={})
    inputs = season_inputs(2025, detailed_rosters=True, preserve_unknown=True)
    apply_stage_context(inputs, event_policy(inputs, 2025, c, constrain_history=False))
    attach_vps(inputs, load("data/reference/official_vps_4_3.json")["2025"], "2025-12-23")
    raw, params, _, _ = score_inputs({"target_events": 2, "target_maps": 24})
    ref = {p["id"]: p for p in score(raw, individual_reference(params))["players"]}
    weights = [c["weights"][k] for k in c["feature_order"]]
    base = load("config/model.json")
    def compute(config):
        config["event_policies"] = event_policy(inputs, 2025, config, constrain_history=False)
        rows = features(inputs, base, config, 2025)
        return predict(rows, weights, config, ref, {}, article=False)[0]
    fixed = {p["id"]: p["contributions"]["H"] for p in compute(deepcopy(c))}
    set_shares(c, load("config/season_4_5.json"))
    players = compute(c)
    return players, fixed


def order(players, offsets=None, core=False):
    def key(p):
        score = p["portable"] if core else p["score"]
        return -(score + (offsets or {}).get(p["id"],0.)), p["id"]
    return [p["id"] for p in sorted(players, key=key) if p["eligible"]]


def diagnostic(ids, truth):
    rank = {pid: n for n, pid in enumerate(ids, 1)}
    diffs = [abs(rank[pid]-n) for pid, n in truth.items() if n <= 20]
    return dict(**metrics(ids,truth), exact_top20=diffs.count(0), within_one=sum(d <= 1 for d in diffs),
                top1=ids[0], predicted_top20=ids[:20], rank={p: rank[p] for p in truth}, eligible=len(ids))


def choose(grid, truth, omit=None):
    """Remove the held-out player from both orders, never fitting their finishing position."""
    targets = [p for p in sorted(truth, key=truth.get) if p != omit]
    top = [p for p in targets if truth[p] <= 20]
    def quality(key):
        ids = [p for p in grid[key] if p != omit]
        positions = {pid: i for i, pid in enumerate(ids, 1)}
        errors = sum(abs(positions[p]-i) for i, p in enumerate(top, 1))
        misses = len(set(top) - set(ids[:len(top)]))
        wrong = sum(positions[a] > positions[b] for i,a in enumerate(targets) for b in targets[i+1:])
        return misses, errors, wrong, key
    return min(grid, key=quality)


def evaluate():
    ev = evidence(2025)
    truth = {**load("data/reference/official_top20_2025.json")["ranks"],
             **load("data/2025/boundary_ranks.json")["ranks"]}
    require(sorted(truth.values()) == list(range(1,31)), "回放标签不完整")
    require(fingerprint(truth) == "c9750f1ce710e91b5c341267a6780439ef310156bc82dd80667c94a3718d66e2",
            "2025 官方排名与回放参考不一致")
    prior, fixed = old_replay()
    legacy = load("output/forecast_4_5/replay_2025.json")["scenarios"]["new_shares_shrink_25"]
    variants = {"4.5_fixed_H": order(prior, fixed, core=True), "4.5_recomputed_H": order(prior),
                "4.5_core": order(prior, core=True)}
    for key, variant in (("fixed_H","4.5_fixed_H"),("core","4.5_core")):
        ids = variants[variant]
        require(dict(**metrics(ids, truth),predicted_top20=ids[:20]) == legacy[key],
                "4.5 回放与已发布对照不一致")
    people,_ = score_season(ev)
    # Only these two renamed players had a nonzero adjustment in the 2025 pool.
    h_alias = {"jotta": "jottaaa", "dav1d": "dav1deus"}
    h_values = {h_alias.get(p["id"], p["id"]):p["contributions"]["H"] for p in prior if p["contributions"]["H"]}
    require(set(h_values) <= {p["id"] for p in people}, "2025 校正对象未配对")
    variants["4.6"] = order(people)
    variants["4.6_flat_order"] = order(score_season(ev, {"order_step": 0.})[0])
    variants["4.6_no_commentary"] = order(score_season(ev, editorial=False)[0])
    variants["4.6_restore_4.5_H"] = order(people, h_values)
    variants["4.6_old_award_curve"] = order(score_season(ev, {"resume_shrink": .25, "award_linear_share": 0.})[0])
    variants["4.6_hard_peak"] = order(score_season(ev, {"soft_peak_start": 100})[0])
    variants["4.6_no_win"] = order(score_season(ev, {"quality_mix": {"event": .65, "playoff": .35, "win": 0.}})[0])
    grid, board = {}, []
    for shrink, blend in product((0.,.25,.50,.75,1.),repeat=2):
        ids = order(score_season(ev, {"resume_shrink":shrink, "award_linear_share":blend})[0])
        grid[shrink,blend] = ids
        board.append(dict(resume_shrink=shrink, award_linear_share=blend, top1=ids[0], **metrics(ids,truth)))
    selected = choose(grid,truth)
    require(selected == (ev.config["resume_shrink"],ev.config["award_linear_share"])
            and grid[selected] == variants["4.6"], "回放与选定参数不符")
    holds, counts = {}, Counter()
    for pid in truth:
        key = choose(grid,truth,omit=pid)
        counts[key] += 1
        holds[pid] = dict(actual=truth[pid], rank=grid[key].index(pid)+1, parameters=list(key))
    top = [r for r in holds.values() if r["actual"] <= 20]
    return dict(year=2025, model=ev.config["version"], retrospective=True, truth_sha256=fingerprint(truth),
                event_order_source=ev.scope["source"], used_2026_calendar=False, vp_through="2025-12-23",
                london_award_without_lan_stats="donk", audit=ev.audit,
                variants={k: diagnostic(ids, truth) for k,ids in variants.items()},
                grid=board, selected=list(selected),
                leave_one_out=dict(mae_top20=mean(abs(p["rank"]-p["actual"]) for p in top),
                    top20_individually_inside=sum(p["rank"]<=20 for p in top),
                    selected_frequency=[dict(parameters=list(k), count=n) for k,n in sorted(counts.items())],
                    players=holds))


def serialize(result):
    return json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)+"\n"


def replay(verify=False):
    text = serialize(evaluate())
    if verify:
        require(OUTPUT.read_text(encoding="utf8") == text, "2025 回放与发布记录不同")
    else:
        atomic_text(OUTPUT, text)
    return OUTPUT
