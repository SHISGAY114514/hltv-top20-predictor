"""Readable 4.5 release additions. Every displayed delta compares the same cutoff."""
import csv
from io import StringIO


def comparison_csv(result):
    stream = StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    h_column = ["年度校正分差"] if "h_candidates" in result else []
    writer.writerow(["选手", "4.4.3 同日排名", "4.5 排名", "排名升降", "4.4.3 同日分数",
                     "4.5 分数", "分差", "荣誉分差", "赛事表现分差", "关键阶段分差", "峰值分差", "覆盖分差", *h_column])
    for p in result["players"]:
        if not p["eligible"]:
            continue
        before = p["reference_score"]
        parts = [p["contributions"][key]-p["reference_contributions"][key] for key in ("AEKPNH" if h_column else "AEKPN")]
        writer.writerow([p["name"], p["snapshot_rank"], p["rank"], p["snapshot_rank"]-p["rank"],
                         *[format(v, ".5f") for v in (before, p["score"], p["score"]-before, *parts)]])
    return stream.getvalue()


def fusion_notes(result):
    shares = "、".join(f"{k} {v:.0%}" for k,v in result["tier_shares"].items())
    lines = ["", "## 4.5 权重核对", "", f"分档份额为 {shares}。适用于 E 和 K 的分档部分。",
             f"参考来源为 {result['reference_source']}。档内参考占比 {result['within_tier_reference_share']:.0%}，"
             f"履历档位系数向 1 收缩 {result['resume_shrink']:.0%}。表中 MVP 均为计入个人质量与统治力之前的基础点数。",
             "", "|赛事|原档|新档|参考值|实测系数|参考折算|融合系数|原 MVP|新 MVP|",
             "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for name,p in sorted(result["event_weights"].items(),key=lambda pair:-pair[1]["mvp_base_points"]):
        lines.append(f"|{name}|{p['previous_tier']}|{p['tier']}|{p['reference_percent']}%|"
                     f"{p['observed_factor']:.4f}|{p['reference_factor']:.4f}|{p['event_factor']:.4f}|"
                     f"{p['previous_mvp']:.3f}|{p['mvp_base_points']:.3f}|")
    return "\n".join(lines)+"\n"
