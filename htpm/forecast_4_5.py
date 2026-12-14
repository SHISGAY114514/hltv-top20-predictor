"""2026 two-Major default. Compare two weighting policies on identical observations."""
from copy import deepcopy
from datetime import date
from pathlib import Path

from .core import fingerprint, iso, require
from .event_policy import apply_stage_context, attach_vps, event_policy
from .forecast_4_2 import settings
from .frozen_4_4 import configure
from .fusion import blend, set_shares
from .major_import import import_event, read_json
from .pipeline import ROOT, load
from .season import apply_year_end_peak_context, features, season_inputs
from .season_forecast import predict

DEFAULT_INPUT = ROOT / "data/2026/singapore_20261213"
VERSION = "4.5"
RELEASE_SNAPSHOT = "ff1f11db27284ec5"


def context(folder=None, today=None):
    options = load("config/season_4_5.json")
    require(options["version"] == "HTPM-" + VERSION, "版本标识不符")
    ref = options["reference_snapshot"]
    previous = load(f"output/forecast_4_4_3/snapshot/{ref}/scores.json")
    require(fingerprint(previous) == options["reference_fingerprint"], "4.4.3 年度校正参考已改变")
    spec, c, _ = settings()
    c.update(load("config/season_4_3.json"))
    rules = configure(c, load("config/season_4_4.json"), None)
    for version in ("4_4_1", "4_4_2", "4_4_3"):
        c.update(load(f"config/season_{version}.json"))
    rules = rules + c["additional_stage_exceptions"]
    require(c["cutoff"] == previous["cutoff"] and not c["big_event_resume_adjustments"],
            "年度校正或原版履历系数不符")
    spec.update(version=options["version"], detailed_rosters=True)
    inputs = season_inputs(2026, detailed_rosters=True, stage_exceptions=rules,
                           preserve_unknown=True, partial_event_ratings=c["partial_event_ratings"])
    for item in c["first_evp_evidence"]:
        award = inputs[1][item["event"]]
        require(award["evps"][:1] == [item["player"]] and item["published_on"] <= c["cutoff"]
                and item["signal"] in ("close", "clear") and item["source"].startswith("https://www.hltv.org/news/"),
                "首位 EVP 证据不符")
        award["first_evp_context"] = item

    # An optional local copy can provide a later, sourced award announcement.
    # Keep the observed games and pre-event VRS fixed and reject silent extra inputs.
    path = Path(folder) if folder is not None else DEFAULT_INPUT
    allowed = options["singapore_sha256"]
    require({x.name for x in path.iterdir() if x.is_file()} == set(allowed), "新加坡数据包仅接受三份指定文件")
    meta = read_json(path / "event.json")
    frozen_date = iso(options["cutoff"], "发布快照日期")
    audit = import_event(inputs, path, spec, frozen_date if folder is None else today or date.today(), meta)
    for fn, digest in allowed.items():
        if folder is None or fn != "event.json":
            require(audit["file_sha256"][fn] == digest, f"新加坡发布输入不符 {fn}")
    event = spec["event"]
    a = inputs[1][event]
    require(a["mvp"] == "molodoy" and meta.get("aliases", {}) == {} and
            (audit["series"], audit["maps"], audit["participants"]) == (41, 102, 80),
            "新加坡 MVP、阵容或赛程不符")
    require(iso(audit["cutoff"], "榜单截止日") >= frozen_date, "榜单早于发布输入")
    if audit["state"] == "provisional":
        require(not a["evps"] and not a.get("unranked_evps"), "待公布状态不能混入 EVP")
        require(audit["file_sha256"] == allowed, "待公布时使用冻结的 MVP 公告")
    else:
        original = read_json(DEFAULT_INPUT / "event.json")
        require(folder is not None and a["published_on"] > options["cutoff"] and
                a["source"].startswith("https://www.hltv.org/news/") and
                a["source"] != original["awards"]["source"] and meta["map_source"] == original["map_source"],
                "补录 EVP 需使用赛后公告日期和独立公告链接")
    require(len(inputs[0]) == 24, "缺少主赛事")
    audit.update(stage_exceptions=rules, reference_snapshot=ref, h_cutoff=previous["cutoff"],
                 opponent_source=previous["opponent_source"], frozen_input_hash=c["input_hash"],
                 options_hash=fingerprint(options), custom_input=folder is not None)
    audit["confirmed_vps"] = attach_vps(inputs, load("data/reference/official_vps_4_3.json")["2026"],
                                        audit["cutoff"])
    return inputs, c, options, audit, {p["id"]: p for p in previous["players"]}


def score_policy(ctx, fusion=True):
    inputs, c, opts, _, prev = ctx
    c = deepcopy(c)
    # Stage context can modify rows. Do not share that mutable layer across trials.
    catalog, awards, stats, names, finals = inputs
    catalog = {e:dict(info) for e,info in catalog.items()}
    inputs = catalog, awards, {pid:dict(events) for pid,events in stats.items()}, names, finals
    base = load("config/model.json")
    if fusion:
        c["version"] = opts["version"]
        c["extended_stage_audit"] = True
        set_shares(c, opts)
        for e,t in opts["tier_overrides"].items():
            require(e in catalog and t in c["tier_shares"], "赛事升档规则无效")
            catalog[e]["tier"] = t
        # Bounty S1 already carries its own 35% reference. Do not discount it twice.
        base["honor_factors"].pop("BLAST Bounty 2026 Season 1 Finals")
    policies = event_policy(inputs, 2026, c)
    if fusion:
        blend(policies, base, c, opts)
    c["event_policies"] = policies
    apply_stage_context(inputs, policies)
    rows = features(inputs, base, c, 2026)
    apply_year_end_peak_context(rows, inputs, c)
    weights = [c["weights"][k] for k in c["feature_order"]]
    people, _ = predict(rows, weights, c, {}, {}, (0., 0., 1.), legacy=False, article=False)
    for p in people:
        old = prev.get(p["id"], {})
        p["name"] = old.get("name", p["name"])
        p["contributions"]["H"] = old.get("contributions", {}).get("H", 0.)
        p["score"] = sum(p["contributions"].values())
    people.sort(key=lambda p: (not p["eligible"], -p["score"], p["id"]))
    for i,p in enumerate(people, 1):
        p["rank"] = i if p["eligible"] else None
    return people, c


def calculate(folder=None, today=None):
    ctx = context(folder, today)
    inputs, _, opts, audit, _ = ctx
    reference, old_config = score_policy(ctx, fusion=False)
    previous = {p["id"]:p for p in reference}
    people, c = score_policy(ctx)
    require({p["id"] for p in people} == set(previous), "选手池漂移")
    for p in people:
        old = previous[p["id"]]
        require(p["eligible"] == old["eligible"], "资格漂移")
        p["snapshot_rank"] = old["rank"]
        p["reference_score"] = old["score"]
        p["reference_contributions"] = old["contributions"]
    for e, policy in c["event_policies"].items():
        old = old_config["event_policies"][e]
        policy.update(previous_tier=old["tier"], previous_mvp=old["mvp_base_points"])
    return dict(version=c["version"], **audit, weights=c["weights"], scope=list(inputs[0]),
                majors=[e for e,p in c["event_policies"].items() if p["tier"] == "Major"],
                major_share=c["tier_shares"]["Major"], tier_shares=c["tier_shares"],
                tier_resume_factors=c["tier_resume_factors"], event_weights=c["event_policies"],
                year_end_peak_context=c["year_end_peak_context"],
                within_tier_reference_share=opts["within_tier_reference_share"],
                resume_shrink=opts["resume_shrink"], reference_source=opts["reference_source"],
                adjustments={"H":"沿用 2026-11-17 原版个人校正，新选手取零","R":"未计分"},
                players=people)
