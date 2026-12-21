"""Produce the offline, standalone Chinese explorer. No runtime APIs or fonts."""
import json
from pathlib import Path

from .forecast_4_6 import PARTS
from .report_4_6 import LABEL, READING, SCOPE, SIGNAL, TIER


def compact(s, replay, tag):
    items = []
    for p in s["players"]:
        if p["rank"] is None:
            continue
        item = {key:p[key] for key in ["id","name","rank","score","hltv_id","mvp","evp","previous_rank",
                "rank_change","previous_score","sensitivity","good_events","contributions","features","transition",
                "scenarios","peak_event","previous_maps","contribution_changes"]}
        item["stats"] = {k:[v["rating"],v["maps"],v["rounds"]] for k,v in p["details"].items()}
        item["awards"] = [[r["event"],r["kind"],r["position"],r["points"],r["signal"]] for r in p["awards"]]
        item["events"] = [[r["event"],r["event_rating"],r["maps"],r["playoff_rating"],r["playoff_maps"]]
                          for r in p["events"]]
        item["note"] = READING.get(p["id"])
        items.append(item)
    return dict(tag=tag, players=items, parts=list(PARTS), labels=LABEL, tiers=TIER, scopes=SCOPE,
                signals=SIGNAL, awards=s["award_signals"], events=s["event_weights"], urls=s["stats_sources"],
                official=s["official"], stages=s["transition"], trials=s["scenarios"], weights=s["weights"],
                replay=replay["variants"], actual={k:v["actual"] for k,v in replay["leave_one_out"]["players"].items()},
                historical_source=replay["event_order_source"])


def interactive(s, replay, tag, joint):
    data=compact(s,replay,tag)
    data["joint"]=joint
    payload=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    payload=payload.replace("<",r"\u003c").replace("&",r"\u0026")
    template=Path(__file__).with_name("report_4_6.html").read_text(encoding="utf8")
    return template.replace("<!-- HT2026 -->",payload)
