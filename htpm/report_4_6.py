"""Release notes, audit trail, player-level CSV and byte-reproducible 4.6 reports."""
import csv
from io import StringIO
import json
from pathlib import Path

from .core import fingerprint, require
from .forecast_4_2 import atomic_text
from .forecast_4_6 import PARTS
from .pipeline import ROOT

DEST = ROOT / "output/forecast_4_6"
LABEL = {"A":"荣誉", "E":"整站", "O":"强敌", "K":"关键阶段", "P":"高峰", "C":"稳定", "N":"覆盖", "H":"旧年度校正"}
SCOPE = {"year":"24站", "majors":"双Major", "elite":"精英及以上", "top5":"对前5", "top10":"对前10",
         "pre":"非淘汰赛", "playoff":"淘汰赛", "bigplayoff":"大型及以上淘汰赛",
         "eliteplayoff":"精英及以上淘汰赛", "final":"决赛", "top10playoff":"淘汰赛对前10"}
TIER = {"Major":"Major", "Super-elite":"超级精英", "Elite":"精英", "Big":"大型", "Medium":"中型"}
SIGNAL = {"similar":"年终认可相近", "contender":"参与争夺", "close":"接近 MVP", "clear":"领先明确",
          "weak_mvp":"较弱 MVP"}
# Reviewed against the frozen tables. The quantitative comparison below is generated from the same scores.
READING = {
    "zywoo":"6 枚 MVP、7 次 EVP。双 Major 26 图 1.44，决赛 23 图也是 1.44。对前五略低于 donk，荣誉和深轮次表现拉开了全年差距。",
    "donk":"对前五 60 图 1.27，比 ZywOo 高 0.01。EWC 是个人最高峰。决赛 1.25、双 Major 1.30 和 3 枚 MVP 让他在第一名争夺中处于下风。",
    "m0nesy":"科隆 Major MVP，15 站全部达到 1.00。对前十 88 图 1.25，整站和强敌两项抵消了 KSCERATO 在峰值上的优势。",
    "kscerato":"香港 MVP 随该站升档增值。同样打了 225 图，他在全年、对前十和淘汰赛均领先 molodoy。双 Major 合并 1.23 则落后队友的 1.34。",
    "molodoy":"新加坡 MVP，17 站达到 1.00。双 Major 与高峰仍有优势，对前五的 54 图 1.03 和决赛的 24 图 1.06 限制了全年排位。",
    "flamez":"5 次 EVP 中有 3 次排第一。鹿特丹的年终认可接近 MVP，另有沃思堡和 EPL 24 争奖表现。精英及以上 112 图 1.19。",
    "ropz":"鹿特丹 MVP，另有 6 次 EVP。对前五和决赛都强于 flameZ，后者凭多次高顺位 EVP 以及更高的峰值领先。",
    "w0nderful":"亚特兰大 MVP，新加坡第二 EVP，北京和 EPL 23 都是第一 EVP。淘汰赛 51 图 1.20，弥补精英及以上 96 图仅 1.07 的弱项。",
    "sh1ro":"波尔图第一 EVP 获得争奖加分，对前十 1.14。决赛 21 图 1.02，少了 w0nderful 那样的 MVP 和更强的淘汰赛成绩。",
    "niko":"科隆第二 EVP 与本站峰值构成主要优势。Bounty S1 MVP 按原文调低，仍保留正式头衔。对前十 1.07、淘汰赛 1.08 都低于 kyousuke。",
    "kyousuke":"科隆、CAC 两次第一 EVP，决赛 10 图 1.32。关键阶段、强敌与整站三项领先 NiKo，荣誉和峰值差距让他暂居第十一。",
    "heavygod":"两届 Major 都拿到 EVP，合计 33 图 1.25。淘汰赛 27 图回落到 1.06，决赛只有 3 图。和 b1t 的差距主要来自峰值。",
    "b1t":"对前十 114 图 1.13，15 站有 14 站达到 1.00，新加坡第五 EVP。相较 latto，覆盖更广，关键阶段表现稍弱。",
    "latto":"两枚 MVP 都来自中型赛。对前十 67 图 1.18，淘汰赛 27 图 1.30。决赛 1.61 只有 7 图，高档淘汰赛也只有 6 图，均做了样本收缩。",
    "makazze":"EPL 23 MVP，另有 3 次 EVP。15 站中有 14 站达到 1.00。对前五 62 图 0.99，精英及以上淘汰赛 19 图 1.01。",
    "spinx":"Bounty S2 MVP 和 4 次 EVP 支撑荣誉分。200 图的覆盖充分，对前五 1.02、淘汰赛 1.07，停用旧校正和更新实测后名次下移。",
    "wicadia":"双 Major 25 图 1.22，4 次 EVP。对前十 83 图 1.02，淘汰赛对前十 31 图 1.01。高档履历倍率移除后，峰值优势也收窄。",
    "xertion":"北京 MVP，另有 3 次 EVP，17 站里 16 站达到 1.00。精英及以上淘汰赛 30 图 0.97，限制了上升空间。",
    "yekindar":"布加勒斯特大师赛 MVP 和科隆 EVP 加上 225 图的覆盖，保住第十九。对前五 54 图 0.94，是前二十中的明显短板。",
    "xfl0ud":"新加坡和 EWC 两次 EVP。对前五 35 图 1.15，对前十 43 图 1.14。主赛只有 69 图，精英及以上淘汰赛 14 图 1.06，入围依赖荣誉与强敌成绩。",
    "dem0n":"两次 EVP，全年 120 图。精英及以上淘汰赛与 xfl0ud 同为 14 图，1.19 领先 1.06。对前十和奖项价值落后，仍是最直接的替补。",
    "try":"EWC 第一 EVP 含金量高。精英及以上淘汰赛 1.33 仅 6 图，双 Major 13 图只有 0.94，缺乏第二个同级成绩。",
    "tn1r":"3 次 EVP、166 图。全年 1.04，精英及以上 108 图 1.02，决赛 21 图 1.00。多次获奖未转化为同等强度的峰值。",
    "torzsi":"3 次 EVP 和 200 图仍有优势。对前五 64 图 0.98，双 Major 25 图 0.95，精英及以上淘汰赛 30 图 0.99。实测强敌与关键阶段两项下滑最影响入围。",
    "magnojez":"Thunderpick 第一 EVP 与广州第五 EVP。决赛 5 图 1.23，但精英及以上淘汰赛只有 2 图，难以获得足够的覆盖分。",
    "dumau":"双 Major 21 图 1.17，正赛成绩有竞争力。全年只收获 CAC 一次 EVP，精英及以上淘汰赛 6 图。",
    "910":"全年 127 图 1.12，克卢日和 CAC 获 EVP。对前十 70 图 1.03、淘汰赛 27 图 1.02，未保持整站水准。",
    "pr":"布加勒斯特大师赛及北京获 EVP。对前十 77 图 1.09，精英及以上淘汰赛 21 图回落到 0.96。",
    "xelex":"波尔图第二 EVP 是主要荣誉。153 图带来充分覆盖，淘汰赛 50 图 0.99，精英及以上淘汰赛 21 图 0.92。",
    "phzy":"两次 EVP 来自 EPL 23 和布加勒斯特。全年 89 图，对前十 39 图 1.08，精英及以上淘汰赛只有 3 图。",
}


def change(p):
    n = p["rank_change"]
    return "新入观察榜" if n is None else ("↑" if n > 0 else "↓")+str(abs(n)) if n else "持平"


def sample(p, key):
    t = p["details"].get(key)
    return f"{t['rating']:.2f} / {t['maps']}" if t else "—"


def interval(p):
    a,b = (p["sensitivity"][k] for k in ("best","worst"))
    return str(a) if a==b else f"{a}–{b}"


def duel(a,b):
    d = {k:a["contributions"][k]-b["contributions"][k] for k in PARTS}
    pos,neg = max(d, key=d.get), min(d,key=d.get)
    reason = f"{LABEL[pos]}领先 {d[pos]:.2f} 分"
    if d[neg] < -.005:
        reason += f"，{LABEL[neg]}落后 {-d[neg]:.2f} 分"
    return f"领先 {b['name']} {a['score']-b['score']:.3f} 分。分项中{reason}。"


def transition_table(s):
    by = {p["id"]:p for p in s["players"]}
    pairs = [("kscerato","molodoy"),("niko","kyousuke"),("xfl0ud","torzsi"),("xfl0ud","dem0n")]
    header = "|累计更改|"+"|".join(by[a]["name"]+" − "+by[b]["name"] for a,b in pairs)+"|"
    out = [header,"|---|---:|---:|---:|---:|"]
    for k, label in s["transition"].items():
        diff = [by[a]["transition"][k]["score"]-by[b]["transition"][k]["score"] for a,b in pairs]
        out.append("|"+label+"|"+"|".join(f"{v:+.3f}" for v in diff)+"|")
    return out


def ranking_md(s):
    people = [p for p in s["players"] if p["eligible"]]
    require(set(READING) == {p["id"] for p in people[:30]}, "解读与本轮前 30 名不符")
    t = len(s["scenarios"])
    out = [
        "# HTPM 4.6 · 2026 年度 TOP 20 预测",
        "",
        "2026 年 12 月 21 日｜独立预测｜比赛截至 12 月 13 日，奖项截至 12 月 17 日｜"
        "[HLTV 评选导言]("+s["official"]["source"]+") · [模型说明](../../../../docs/MODEL_4_6.md) · "
        "[离线交互报告](../../HTPM-4.6.html) · [赛事和评语](events.md) · [对照 CSV](comparison.csv) · [分项 JSON](scores.json)",
        "",
        "前三为 **ZywOo、donk、m0NESY**。KSCERATO 升至第四，NiKo 升至第十。"
        "前二十与 4.5 重合 19 人，xfl0ud 第 20，dem0n 第 21，原第 20 名 torzsi 降至第 24。",
        "",
        "下表把 Rating 3.0 与图数并列。对前十使用同一批 24 站的 HLTV 对手筛选。"
        f"区间取 {t} 组指定参数的最好及最差名次，含主方案，不代表概率或置信区间。"
        "升降对照 12 月 17 日的 4.5 正式榜，跨版本总分受到荣誉曲线变化影响。",
        "",
        "## 前二十及直接竞争者", "",
        "|名次|选手|4.5|升降|分数|距上一名|MVP / EVP|24 站|对前十|淘汰赛|试算名次|",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for p in people[:30]:
        gap = "—" if p["gap_above"] is None else f"{p['gap_above']:.3f}"
        out.append(f"|{p['rank']}|**{p['name']}**|{p['previous_rank']}|{change(p)}|{p['score']:.3f}|{gap}|"
                   f"{p['mvp']} / {p['evp']}|{sample(p,'year')}|{sample(p,'top10')}|{sample(p,'playoff')}|{interval(p)}|")
    out.extend(["", "## 哪一步改变了排名", "",
        "读法为左边选手得分减右边选手得分。每行保留上一行的更改，负值转正表示反超。先改哪一项会影响边际变化。"
        "前三个步骤在原有数据上运行 4.5。统计与分项算法一步同时更换样本、对手、淘汰赛、胜图、稳定和覆盖的计算方法，"
        "保留原有 8 条首位 EVP 评语。再将评语更新至 22 条，最后处理履历倍率与两条曲线。", "",
        *transition_table(s), "",
        "仅香港升档让 KSCERATO 与 molodoy 的差距大幅缩小。对齐档内次序后两人仍差 0.054 分，"
        "新版统计和分项算法使 KSCERATO 反超。xfl0ud 在该步骤超过 torzsi，后续荣誉曲线则让 dem0n 追近。",
        "", "## 两条入围线", "",
        "- **第 10 与第 11**。NiKo 领先 0.282。荣誉与高峰合计约多 2.00 分，整站、强敌、关键阶段合计少约 1.74 分。"
        "单独把约 3.25 个百分点从荣誉移给强敌，两人打平。",
        "- **第 20 与第 21**。xfl0ud 领先 0.395。荣誉和强敌合计多约 2.27 分，"
        "关键阶段、高峰和覆盖合计少约 2.10 分。单把约 1.46 个百分点从荣誉移给覆盖，两人打平。"
        "20 组试算有 19 组由 xfl0ud 入选。", "",
        "## 前 30 名逐人看", ""])
    for i,p in enumerate(people[:30]):
        out += [f"### {i+1}. {p['name']}　{p['score']:.3f} 分　{change(p)}", "",
                READING[p["id"]], "", duel(p,people[i+1]), ""]
    out += ["## 20 组参数试算", "", "各位置按该行重新排序，分差为当行相邻两人之差。", "",
            "|方案|第 4|第 6|第 8|第 10|10/11 差|第 20|第 21|20/21 差|",
            "|---|---|---|---|---|---:|---|---|---:|"]
    names = {p["id"]:p["name"] for p in people}
    for run in s["scenarios"].values():
        m = run["margins"]
        ids = [names[k] for k in run["first_25"]]
        out.append(f"|{run['label']}|{ids[3]}|{ids[5]}|{ids[7]}|{ids[9]}|{m['10']:.3f}|"
                   f"{ids[19]}|{ids[20]}|{m['20']:.3f}|")
    out += ["", "## 全部 194 人的加权分项", "",
            "按未四舍五入的总分排序。正式 MVP 或 EVP 得主有正赛记录即进入排名，其余至少 2 站、20 图。"
            "这是项目观察标准。表中无旧名次表示首次达到本项目排名条件。另 109 人的样本也保存在 JSON。", "",
            "|名次|选手|4.5|升降|分数|荣誉 31|整站 23|强敌 13|关键 14|高峰 11|稳定 4|覆盖 4|图数|",
            "|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for p in people:
        pts = "|".join(f"{p['contributions'][k]:.3f}" for k in PARTS)
        out.append(f"|{p['rank']}|{p['name']}|{p['previous_rank'] or '—'}|{change(p)}|{p['score']:.3f}|"
                   f"{pts}|{p['details']['year']['maps']}|")
    return "\n".join(out)+"\n"


def comparison_csv(s):
    stream = StringIO(newline="")
    out = csv.writer(stream,lineterminator="\n")
    header = ["选手","HLTV编号","4.6名次","4.5名次","升降_正为上升","4.6得分","4.5得分","分差_4.6减4.5",
              "较上一位落后","领先下一位","试算最好","试算最差","前十次数","前二十次数","试算组数",
              "4.5主赛图","参赛站数","整站达1.00站数","MVP","EVP","VP","履历点","最高峰赛事"]
    for k in PARTS+"H":
        header.extend([k+"_"+LABEL[k]+"_4.6", k+"_4.5", k+"_变动"])
    for key in SCOPE:
        header.extend([SCOPE[key]+"_"+v for v in ("Rating","图数","回合数","每24回合净击杀","EcoSwing%","RndSwing%")])
    for label in s["transition"].values():
        header += [label+"_名次",label+"_得分"]
    header.extend(t["label"]+"_试算名次" for t in s["scenarios"].values())
    out.writerow(header)
    for p in s["players"]:
        if not p["eligible"]:
            continue
        r = p["sensitivity"]
        data = [p["name"],p["hltv_id"],p["rank"],p["previous_rank"],p["rank_change"],p["score"],p["previous_score"],
                p["score_change"],p["gap_above"],p["gap_below"],r["best"],r["worst"],r["top10"],r["top20"],len(s["scenarios"]),
                p["previous_maps"],len(p["events"]),p["good_events"],p["mvp"],p["evp"],
                sum(a["kind"]=="VP" for a in p["awards"]),p["resume_points"],p["peak_event"]]
        for k in PARTS+"H":
            data.extend([p["contributions"][k],p["previous_contributions"].get(k),p["contribution_changes"].get(k)])
        for key in SCOPE:
            d=p["details"].get(key,{})
            data.extend(d.get(k) for k in ("rating","maps","rounds","net_kills_24","eco_swing_pct","round_swing_pct"))
        for d in p["transition"].values():
            data.extend([(d or {}).get("rank"),(d or {}).get("score")])
        data.extend(t["rank"] for t in p["scenarios"].values())
        require(len(header)==len(data),"对照表表头与数据不符")
        out.writerow(round(x,7) if isinstance(x,float) else x for x in data)
    return "\ufeff"+stream.getvalue()


def render(s):
    files = {"ranking.md":ranking_md(s), "events.md":events_md(s), "comparison.csv":comparison_csv(s),
             "scores.json":json.dumps(s, ensure_ascii=False, allow_nan=False, indent=2)+"\n"}
    return fingerprint(files)[:16],files


def index_md(tag):
    rel = "formal/"+tag
    return (f"# HTPM 4.6 · 2026 年度选手预测\n\n2026-12-21｜24 站｜194 人｜快照 \x60{tag}\x60\n\n"
            f"**[194 人长图](../model_cards/HTPM-4.6-ranking.png)** · [交互报告](HTPM-4.6.html) · [榜单与逐人解读]({rel}/ranking.md) · "
            f"[24 站证据与权重]({rel}/events.md) · [对照表]({rel}/comparison.csv) · "
            f"[全部数据]({rel}/scores.json) · [模型说明](../../docs/MODEL_4_6.md) · [联动调权](weight_stress.json) · [2025 回放](replay_2025.json)\n")


def publish(result, verify=False, dest=None, *, replay_data=None):
    """Keep scoring artifacts separate from replay outcomes and display-only HTML."""
    from .forecast_4_6 import RELEASE_SNAPSHOT
    from .html_4_6 import interactive
    from .replay_4_6 import evaluate, serialize
    from .weight_stress_4_6 import stress_report

    where = Path(dest) if dest is not None else DEST
    tag, files = render(result)
    if dest is None:
        require(tag == RELEASE_SNAPSHOT, f"4.6 正式快照预期 {RELEASE_SNAPSHOT}，实得 {tag}")
    root = where/"formal"/tag
    reference = evaluate() if replay_data is None else replay_data
    joint = stress_report(result)
    other = {"replay_2025.json":serialize(reference), "weight_stress.json":serialize(joint),
             "HTPM-4.6.html":interactive(result,reference,tag,joint),
             "latest.md":index_md(tag)}
    for folder, bundle in ((root,files),(where,other)):
        for name, body in bundle.items():
            path = folder/name
            if verify:
                require(path.read_text(encoding="utf8")==body, "发布记录不一致 " + name)
            else:
                atomic_text(path,body)
    return root/"ranking.md"


def events_md(s):
    info = s["official"]
    g = s["stats_sources"]
    out = ["# 24 站官方顺序与 HTPM 计分依据", "",
           f"[HLTV 年度评选导言]({info['source']}) · [年度专题]({info['other_sources']['criteria']})"
           f" · [独立的七个评审奖项]({info['other_sources']['separate_panel']})", "",
           "每档自上而下为官方权重顺序。百分比、1% 步长、基础 MVP 点与质量调整均为项目设定。"
           "基础点供不同赛事比较，具体授奖会受表现、争奖评语与顺位影响。"
           "表中三种图表分别链接整站、淘汰赛和胜图网页。胜图表按回合使用，不从 Maps 列推断胜图数。",
           "", "|档位|档内|赛事|4.5 档|整站图|淘汰图|胜图|强度系数|4.5 基础 MVP|4.6 基础 MVP|实际 MVP|EVP 数|",
           "|---|---:|---|---|---:|---:|---|---:|---:|---:|---|---:|"]
    for event,w in s["event_weights"].items():
        eid = str(w["event_id"])
        awards = [(p["name"],a) for p in s["players"] for a in p["awards"] if a["event"] == event]
        mvp = next(n for n,a in awards if a["kind"]=="MVP")
        evps = sum(a["kind"]=="EVP" for _,a in awards)
        out.append(f"|{TIER[w['tier']]}|{w['official_order']}|[{event}]({w['source']})|{TIER[w['previous_tier']]}|"
                   f"[{w['maps']}]({g[eid]})|[{w['playoff_maps']}]({g['po'+eid]})|[回合]({g['win'+eid]})|"
                   f"{w['event_factor']:.4f}|{w['previous_mvp']:.3f}|{w['mvp_base_points']:.3f}|{mvp}|{evps}|")
    out += ["", "香港 Rivals S2 是唯一升档赛事。过去按基础 MVP 点比较，有 12 对同档赛事顺序与最新公告不同。"
            "4.6 的 71 对均与公告一致。两个布加勒斯特赛事及两季 Rivals、两季 Bounty 均按独立赛事 ID 处理。", "",
            "### 赛季筛选表", "", " · ".join(f"[{label}]({g[key]})" for key,label in SCOPE.items()), "",
            "合并表直接使用 HLTV 的 Rating 3.0。多张切片重叠，不能相加。决赛属于淘汰赛，对前五属于对前十。"
            "精英及以上包含 Major、超级精英和精英。整站含网站收录的排位赛等场次。香港和沃思堡的六进四未进入网站淘汰赛筛选。", "",
            "### 争奖与奖项质量", "",
            "下列是有来源的定性编码。每名选手在一站最多一份正式奖，评语只改变已有分值及相关高峰口径。"
            "Jame 的 Bounty S1 高档 VP 另据原文保留。其余荣誉提名不自动视作 VP。", "",
            "|赛事与出处|选手|项目编码|原文要点|", "|---|---|---|---|"]
    names = {p["id"]:p["name"] for p in s["players"]}
    for r in s["award_signals"]:
        out.append(f"|[{r['event']}]({r['source']})|{names[r['player']]}|{SIGNAL[r['signal']]}|{r['note']}|")
    out += ["", "### 每站荣誉明细", "",
            "分值为计入年度荣誉曲线前的个人履历点。相邻 EVP 可因顺位上限得到相同分值。", "",
            "|赛事|MVP|EVP（依公布顺位）|明示 VP|", "|---|---|---|---|"]
    for e,w in s["event_weights"].items():
        awards = [(p["name"],a) for p in s["players"] for a in p["awards"] if a["event"]==e]
        def entries(kind):
            ordered = sorted(awards,key=lambda item:item[1]["position"] or 0)
            return "、".join(f"{n} {a['points']:.2f}" for n,a in ordered if a["kind"]==kind) or "—"
        out.append(f"|[{e}]({w['source']})|{entries('MVP')}|{entries('EVP')}|{entries('VP')}|")
    return "\n".join(out)+"\n"
