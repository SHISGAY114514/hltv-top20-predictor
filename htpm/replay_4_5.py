"""Paired diagnostic of transferable settings only; 2025 was used in model design."""
import json
from copy import deepcopy

from .aggregate import score
from .event_policy import apply_stage_context, attach_vps, event_policy
from .forecast_4_2 import atomic_text, individual_reference, settings
from .fusion import set_shares
from .pipeline import ROOT, load
from .season import features, season_inputs
from .season_forecast import metrics, predict


def evaluate():
    from analysis.replay_aggregate_2025 import score_inputs
    _, config, _ = settings()
    config.update(load("config/season_4_3.json"))
    config["opponent_bands"] = load("config/season_4_4.json")["opponent_bands"]
    config["big_event_resume_adjustments"] = {}
    opts = load("config/season_4_5.json")
    base = load("config/model.json")
    inputs = season_inputs(2025, detailed_rosters=True, preserve_unknown=True)
    # Do not use HLTV's retrospective within-tier order or later VP announcements.
    apply_stage_context(inputs, event_policy(inputs, 2025, config, constrain_history=False))
    count = attach_vps(inputs, load("data/reference/official_vps_4_3.json")["2025"], "2025-12-23")
    raw, params, _, _ = score_inputs({"target_events":2, "target_maps":24})
    reference = {p["id"]:p for p in score(raw, individual_reference(params))["players"]}
    weights = [config["weights"][k] for k in config["feature_order"]]
    result = dict(year=2025, retrospective=True, within_tier_retro_order=False,
                  events=len(inputs[0]), vp_evidence_cutoff="2025-12-23", confirmed_vps=count,
                  use_2026_event_overrides=False, use_2026_reference_percents=False, scenarios={})
    observed = {}
    result["selected_shrink"] = opts["resume_shrink"]
    variants = [("original", config["tier_shares"], 0.)]
    variants.extend((f"new_shares_shrink_{i}", opts["tier_shares"], i/100)
                    for i in (0, 25, 50, 75, 100))
    for key, shares, shrink in variants:
        c = deepcopy(config)
        set_shares(c, {"tier_shares":shares, "resume_shrink":shrink})
        c["event_policies"] = event_policy(inputs, 2025, c, constrain_history=False)
        rows = features(inputs, base, c, 2025)
        people, _ = predict(rows, weights, c, reference, {}, article=False)
        observed[key] = [p for p in people if p["eligible"]]
    # Hold each player's reference correction fixed across policies as in the 2026 comparison.
    fixed = {p["id"]:p["contributions"]["H"] for p in observed["original"]}
    truth = {**load("data/reference/official_top20_2025.json")["ranks"],
             **load("data/2025/boundary_ranks.json")["ranks"]}
    for key, people in observed.items():
        result["scenarios"][key] = {}
        for name, h in (("core", {}), ("fixed_H", fixed)):
            ids = [p["id"] for p in sorted(people, key=lambda p: (-(p["portable"]+h.get(p["id"],0)),p["id"]))]
            result["scenarios"][key][name] = {**metrics(ids, truth), "predicted_top20":ids[:20]}
    return result


def replay():
    dest = ROOT/"output/forecast_4_5/replay_2025.json"
    atomic_text(dest, json.dumps(evaluate(), ensure_ascii=False, indent=2)+"\n")
    return dest
