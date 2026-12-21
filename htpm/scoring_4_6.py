"""Independent 4.6 scoring. One actual HLTV observation per player and scope."""
import math
from collections import defaultdict

from .core import HIGH, require
from .event_policy import quality_factor
from .evidence_4_6 import policies
from .official_4_6 import TIERS
from .season import annual_peak, clip


def index(stat, c):
    """Use the existing 1.05 centre and 0.008 scale. This is not a new Rating."""
    return 50 + (stat.rating - c["rating_center"]) / c["rating_slope"]


def shrink(x, n, prior, k):
    return prior + n / (n+k) * (x-prior)


def observed(stat, c, prior, k):
    return shrink(index(stat, c), stat.maps, prior, k) if stat else prior


def event_observations(ev, c, name):
    eid = ev.scope["events"][name]
    full, late, wins = (ev.stats[tag+eid] for tag in ("","po","win"))
    # Winning a map raises everyone's Rating. Subtract the event-wide uplift
    # before comparing winners. The website's won-map *rounds* are usable,
    # whereas the Maps column continues to show the full event.
    def round_avg(table):
        return sum(row.rating*row.rounds for row in table.values()) / sum(row.rounds for row in table.values())
    shift = round_avg(wins) - round_avg(full)
    mix = c["quality_mix"]
    cells = {}
    for ident, row in full.items():
        p = late.get(ident)
        w = wins.get(ident)
        overall = index(row, c)
        playoff = observed(p, c, overall, 4)
        win = overall
        if w:
            win = shrink(index(w, c) - shift / c["rating_slope"], w.rounds, overall, c["win_prior_rounds"])
        quality = mix["event"]*overall + mix["playoff"]*playoff + mix["win"]*win
        cells[ev.names[ident].casefold()] = dict(
            event=name, maps=row.maps, rounds=row.rounds, event_rating=row.rating, index=overall,
            playoff_maps=p.maps if p else 0, playoff_rating=p.rating if p else None,
            win_rounds=w.rounds if w else 0, win_rating=w.rating if w else None,
            win_uplift=shift, quality=quality, peak_quality=.7*quality+.3*overall)
    return cells


def award_ledger(ev, c, policy, name, cells, signals):
    """One award per player at the event. Grade comparisons are not additional medals."""
    a, rules = ev.awards[name], ev.legacy
    spec = ev.base["tiers"][policy["tier"]]
    winner = a["mvp"]
    w = cells[winner]
    entries = [(winner,"MVP",None)]
    entries += [(pid,"EVP",rank) for rank, pid in enumerate(a["evps"],1)]
    entries += [(pid,"EVP",None) for pid in a.get("unranked_evps", [])]
    rivals = [r["peak_quality"] for pid, r in cells.items() if pid != winner and r["maps"] >= rules["peak_min_maps"]]
    contested = any(s["signal"] in ("similar","close","contender") for s in signals.values())
    ledger = {}
    for pid, kind, rank in entries:
        signal = signals.get(pid, {}).get("signal")
        row = cells.get(pid)
        extra = dominance = reduction = 0.
        if kind == "MVP":
            base = spec["MVP"]
            if signal == "weak_mvp":
                reduction = (1-c["weak_mvp_gap_retained"])*(base-spec["EVP1"])
            elif not contested and row["maps"] >= rules["peak_min_maps"] and rivals:
                if row["peak_quality"] >= rules["exceptional_peak_threshold"]:
                    margin = row["peak_quality"] - max(rivals)
                    dominance = base*c["mvp_dominance_cap"]*clip(margin/20,0,1)
        else:
            base = spec.get("EVP"+str(rank), spec["EVP"])
            if rank and rank >= 3:
                base *= max(ev.base["evp_tail_floor"], 1-ev.base["evp_tail_step"]*(rank-3))
            fraction = 0.
            if signal in ("similar","close"):
                fraction = c["close_gap_credit"]
            elif signal == "contender":
                fraction = c["contender_gap_credit"]
            elif rank == 1 and not signal and row:
                n = min(w["maps"],row["maps"])
                fraction = .325*clip(1-max(0,w["quality"]-row["quality"])/18,0,1)*n/(n+5)
            extra = fraction*(spec["MVP"]-base)
        q = quality_factor(row["peak_quality"], c["honor_quality_span"]) if row else 1.
        unit = q*policy["honor_multiplier"]
        points = (base+extra+dominance-reduction)*unit
        if signal == "similar":
            ceiling = ledger[winner]["points"]
            points = clip(points, c["similar_credit_floor"]*ceiling, ceiling)
        # Preserve published award order even when statistics are extremely close.
        if rank:
            upper = ledger[winner if rank == 1 else a["evps"][rank-2]]["points"]
            points = min(points, upper)
        ledger[pid] = dict(event=name, kind=kind, position=rank, points=points,
            raw_points=base*unit, proximity_points=extra*unit, dominance_points=dominance*unit,
            weak_reduction=reduction*unit, order_or_parity_adjustment=points-(base+extra+dominance-reduction)*unit,
            signal=signal, source=a["source"], has_event_stats=row is not None)
    for pid, r in a.get("verified_vps", {}).items():
        fraction = ev.legacy["vp_fraction_of_basic_evp"][r["grade"]]
        ledger[pid] = dict(event=name, kind="VP", grade=r["grade"], position=None, signal=None,
            points=spec["EVP"]*fraction*policy["honor_multiplier"], source=r["source"], has_event_stats=True)
    return ledger


def event_features(ev, c, weights, *, editorial=True):
    """Preserve the original peak and no-award structure, measured on full event tables."""
    by_player = defaultdict(list)
    honors = defaultdict(list)
    rules = ev.legacy
    for name, policy in weights.items():
        cells = event_observations(ev, c, name)
        signals = {pid: r for (event, pid), r in ev.signals.items() if event == name} if editorial else {}
        ledger = award_ledger(ev, c, policy, name, cells, signals)
        for pid, award in ledger.items():
            honors[pid].append(award)
        high = sorted(r["peak_quality"] for r in cells.values() if r["maps"] >= rules["peak_min_maps"])
        threshold = max(rules["peak_min_quality"], high[math.ceil(rules["peak_percentile"]*len(high))-1])
        winner = ev.awards[name]["mvp"]
        tier = policy["tier"]
        spec = ev.base["tiers"][tier]
        multiplier = policy["honor_multiplier"]*spec["weight"]/1.30
        for pid, r in cells.items():
            n, quality = r["maps"], r["peak_quality"]
            mark = signals.get(pid, {}).get("signal")
            confirmed = pid == winner or mark in ("close","similar")
            gap = cells[winner]["quality"]-r["quality"]
            if confirmed:
                proximity = 1.
            elif mark == "clear":
                proximity = 0.
            else:
                rank = ledger.get(pid, {}).get("position")
                cap = 1/(1+.25*(rank-1)) if rank else .40
                proximity = min(cap, clip(1-max(0,gap)/18,0,1))
            strong = n >= rules["peak_min_maps"] and quality >= threshold
            excess = (quality-50)*n/(n+5)
            factor = 1-rules["peak_proximity_share"]*(1-proximity) if excess > 0 else 1.
            if excess > 0 and not (strong or confirmed):
                factor *= .85
            bonus = 0.
            if confirmed and mark != "weak_mvp":
                bonus = rules["exceptional_peak_bonus"]*max(0,quality-rules["exceptional_peak_threshold"])*n/(n+5)
            peak = 50 + multiplier*(factor*excess + bonus)
            credit = 0.
            if pid not in ledger and n >= rules["peak_min_maps"]:
                value = .45*clip((quality-55)/20,0,1) - .25*clip((45-quality)/20,0,1)
                credit = value*n/(n+8)*spec["EVP"]*policy["honor_multiplier"]
            r.update(tier=tier, mvp=winner, peak=peak, event_credit=credit, peak_threshold=threshold,
                     peak_class="MVP" if pid == winner else "明确争奖" if confirmed else "高峰" if strong else "常规",
                     award_signal=mark, event_factor=policy["event_factor"])
            by_player[pid].append(r)
        for pid, signal in signals.items():
            if signal["signal"] == "similar":
                cells[pid]["peak"] = min(cells[pid]["peak"], cells[winner]["peak"])
    return by_player, honors


def tier_scores(c, base, events):
    """Within a tier, shrink towards 50 by sample size. An empty tier stays neutral."""
    performance = pressure = 0.
    evidence = {}
    for tier in TIERS:
        selected = [r for r in events if r["tier"] == tier]
        capped = [min(r["maps"],base["event_map_cap"]) for r in selected]
        n = sum(capped)
        params = base["tier_samples"][tier]
        effective = n*n/sum(m*m for m in capped) if n else 0.
        breadth = effective/(effective+params["prior_events"])
        numerator = sum(m*(r["index"]-50)*r["event_factor"] for m,r in zip(capped, selected))
        value = 50 + breadth*numerator/(n+params["prior_maps"])
        late = [r for r in selected if r["playoff_maps"]]
        m = sum(r["playoff_maps"] for r in late)
        delta = sum(r["playoff_maps"]*(r["playoff_rating"]-c["rating_center"])*r["event_factor"] for r in late)
        stage = 50 + delta/(c["rating_slope"]*(m+params["prior_maps"]))
        evidence[tier] = dict(maps=sum(r["maps"] for r in selected), event_count=len(selected),
                              capped_maps=n, effective_events=effective, index=value,
                              playoff_maps=m, playoff_index=stage)
        performance += c["tier_shares"][tier]*value
        pressure += c["tier_shares"][tier]*stage
    return performance, pressure, evidence


def opposition(s, c):
    """Top 5 is contained in Top 10. Within the latter only adjust for the contrast."""
    ten, five = s.get("top10"), s.get("top5")
    if ten is None:
        return 50.
    full = index(ten, c)
    if five:
        full += c["top5_residual"] * five.maps/(five.maps+30) * (index(five, c)-full)
    return shrink(full, ten.maps, 50, 25)


def pressure(s, c, stratified):
    base = .80*observed(s.get("bigplayoff"), c, 50., 18) + .20*observed(s.get("playoff"), c, 50., 18)
    profile = base + sum(w*(observed(s.get(key), c, base, k)-base)
                         for key,(w,k) in c["pressure_residuals"].items())
    return profile + c["tier_playoff_share"]*(stratified-profile)


def coverage(s, c):
    return 100 * sum(w*min(1, s[k].maps/n) for k,(w,n) in c["coverage_targets"].items() if k in s)


def consistency(events, params):
    def rate(prior, threshold):
        return (sum(r["event_rating"] >= threshold for r in events) + params["prior_events"]*prior) / (
            len(events)+params["prior_events"])
    pos = rate(params["positive_prior"], params["positive_threshold"])
    floor = rate(params["noncollapse_prior"], params["noncollapse_threshold"])
    w = params["positive_weight"]
    return 100*(w*pos+(1-w)*floor)


def achievement(points, scale, c):
    """Avoid exhausting almost all of the honor budget before the highest totals."""
    share = c["award_linear_share"]
    linear = min(1., points/(scale*c["linear_limit_in_scales"]))
    return 100*((1-share)*(1-math.exp(-points/scale)) + share*linear)


def peak_transform(raw, start):
    if raw <= start or start == 100:
        return clip(raw)
    return 100 - (100-start)*math.exp(-(raw-start)/(100-start))


def score_season(ev, overrides=None, *, editorial=True, detailed=False):
    c = dict(ev.config, **(overrides or {}))
    weights = policies(ev, c)
    rows, honors = event_features(ev, c, weights, editorial=editorial)
    people = []
    keys = ("year", "majors", "elite", "top5", "top10", "pre", "playoff", "bigplayoff",
            "eliteplayoff", "final", "top10playoff")
    for ident, name in ev.names.items():
        pid = name.casefold()
        events = rows[pid]
        ledger = honors.get(pid, [])
        slices = {k: ev.stats[k][ident] for k in keys if ident in ev.stats[k]}
        n = slices["year"].maps
        eligible = any(r["kind"] in ("MVP","EVP") for r in ledger) or (
            n >= c["minimum_discovery_maps"] and len(events) >= c["minimum_discovery_events"])
        credit = c["event_credit_share"]*clip(sum(e["event_credit"] for e in events),
                                              -ev.legacy["event_credit_cap"], ev.legacy["event_credit_cap"])
        points = max(0., sum(a["points"] for a in ledger) + credit)
        tier_value, tier_pressure, strata = tier_scores(c, ev.base, events)
        direct = observed(slices["year"], c, 50., ev.base["rating"]["prior_maps"])
        event = tier_value + c["whole_rating_share"]*(direct-tier_value)
        raw_peak = annual_peak(events, ev.legacy)
        parts = dict(A=achievement(points, ev.base["award_scale"], c),
                     E=clip(event), O=clip(opposition(slices,c)),
                     K=clip(pressure(slices, c, tier_pressure)), P=peak_transform(raw_peak, c["soft_peak_start"]),
                     T=0., C=consistency(events,ev.base["consistency"]), N=coverage(slices,c))
        contrib = {k:v*c["weights"][k]/100 for k,v in parts.items()}
        contrib.update(H=0., R=0.)
        score = sum(contrib.values())
        person = dict(id=pid, name=name, hltv_id=ident, eligible=eligible,
                      contributions=contrib, score=score, rank=None)
        if detailed:
            person.update(features=parts, raw_peak=raw_peak, tier_stages=strata, events=events, awards=ledger, event_credit=credit,
                          resume_points=points, details={k:row._asdict() for k,row in slices.items()},
                          good_events=sum(r["event_rating"]>=1 for r in events),
                          peak_event=max(events,key=lambda r:r["peak"])["event"],
                          mvp=sum(a["kind"]=="MVP" for a in ledger), evp=sum(a["kind"]=="EVP" for a in ledger))
        people.append(person)
    people.sort(key=lambda p: (not p["eligible"], -p["score"], p["id"]))
    for i,p in enumerate(people, 1):
        p["rank"] = i if p["eligible"] else None
    require(sum(len(v) for v in honors.values()) == sum(ev.audit[k] for k in ("mvp_count","evp_count","vp_count")),
            "荣誉总数不一致")
    return people, weights
