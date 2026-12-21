"""HLTV's annual event order and player statistics, kept separate from model choices."""
from collections import Counter, defaultdict
from typing import NamedTuple
from urllib.parse import urlencode

from .core import HIGH, iso, number, require
from .pipeline import load

TIERS = ("Major", "Super-elite", "Elite", "Big", "Medium")
FIELDS = ["hltv_id", "maps", "rounds", "rating", "net_kills_24", "eco_swing_pct", "round_swing_pct"]


class Stat(NamedTuple):
    maps: int
    rounds: int
    rating: float
    net_kills_24: float
    eco_swing_pct: float
    round_swing_pct: float


def calendar(year):
    require(year in (2025, 2026), "不支持的统计赛季")
    if year == 2026:
        info = load("data/reference/official_tiers_2026.json")
        order = info["within_tier"]
        numbers = info["event_ids"]
        source = info["source"]
        labels = {str(n): name for name, n in numbers.items()}
    else:
        info = load("data/reference/award_order_2025.json")
        order, source = info["within_tier"], info["event_source"]
        events = load("data/reference/season_stage_catalog.json")["2025"]
        numbers = {e["event"]: int(e["source"].split("/events/")[1].split("/")[0]) for e in events}
        labels = {str(numbers[e["event"]]): e["official_event"] for e in events}
    require(set(order) == set(TIERS) and all(order.values()), "缺少官方赛事档位")
    names = [event for tier in TIERS for event in order[tier]]
    require(len(names) == len(set(names)) == len(set(numbers.values())) == 24
            and set(names) == set(numbers), "官方档序与赛事 ID 并非一一对应")
    return dict(year=year, source=source, order=order, numbers=numbers, labels=labels,
                events={name: str(numbers[name]) for name in names},
                tiers={event: tier for tier in TIERS for event in order[tier]})


def expected_queries(scope):
    """Return canonical, linked queries including the exact list of event IDs."""
    def url(ids, **params):
        query = urlencode({"event": list(ids), "minMapCount": 1, **params}, doseq=True)
        return "https://www.hltv.org/stats/players?" + query

    ids = list(scope["events"].values())
    def subset(tiers):
        return [s for k, s in scope["events"].items() if scope["tiers"][k] in tiers]
    high = subset(HIGH)
    big = subset(HIGH | {"Big"})
    playoff = dict(playoffMatchType="PLAYOFFS")
    urls = {
        "year": url(ids), "top5": url(ids, rankingFilter="Top5"), "top10": url(ids, rankingFilter="Top10"),
        "playoff": url(ids, **playoff), "eliteplayoff": url(high, **playoff),
        "final": url(ids, playoffMatchType="GRAND_FINAL"), "elite": url(high),
        "bigplayoff": url(big, **playoff), "top10playoff": url(ids, **playoff, rankingFilter="Top10"),
        "majors": url(subset({"Major"})), "pre": url(ids, playoffMatchType="PRE_PLAYOFF"),
    }
    for eid in ids:
        urls[eid] = url([eid])
        urls["po" + eid] = url([eid], **playoff)
        urls["win" + eid] = url([eid], mapResult="WON")
    return urls


def validate_stats(data, scope):
    """Cross-check identity, played maps, rounds and nested filters, without averaging Ratings."""
    require(data["schema"] == "HTPM-4.6-HLTV" and data["columns"] == FIELDS and data["rating"] == "3.0"
            and data["year"] == scope["year"], "选手表字段、赛季或 Rating 版本不符")
    iso(data["retrieved_on"], "选手表采集日期")
    players = {int(k): v for k, v in data["players"].items()}
    require(len(players) == len(data["players"]) and all(v and v.strip() == v for v in players.values()),
            "选手编号或昵称有误")
    tables = data["tables"]
    expected = expected_queries(scope)
    require(set(tables) == set(expected), "统计表范围不完整")
    stats = {}
    for key, url in expected.items():
        sheet = tables[key]
        require(sheet["url"] == url, "统计口径不符 " + key)
        stats[key] = seen = {}
        require(type(sheet["page_maps"]) is int and sheet["page_maps"] > 0, "来源图数无效 " + key)
        for ident, maps, rd, rating, net, eco, swing in sheet["rows"]:
            require(type(ident) is int and ident in players and ident not in seen, "选手 ID 重复或不存在 " + key)
            require(type(rd) is int and rd > 0, "实打回合数无效 " + key)
            if key.startswith("win"):
                require(maps is None, "胜图页面图数不是胜图数量")
            else:
                require(type(maps) is int and 0 < maps <= sheet["page_maps"] and rd >= maps,
                        "出现无效地图数 " + key)
            number(rating, 0, 10, key)
            for value in (net, eco, swing):
                number(value, -100, 100, key)
            seen[ident] = Stat(maps, rd, rating, net, eco, swing)
        if key not in ("top5", "top10", "top10playoff") and not key.startswith("win"):
            require(sum(s.maps for s in seen.values()) == 10*sheet["page_maps"], "人员地图总量异常 " + key)
    require(set(stats["year"]) == set(players), "缺少选手的合并统计")

    def reconcile(group, parts):
        maps, rounds = Counter(), Counter()
        for key in parts:
            maps.update({i: s.maps for i, s in stats[key].items()})
            rounds.update({i: s.rounds for i, s in stats[key].items()})
        require(dict(maps) == {i: s.maps for i, s in stats[group].items()} and
                dict(rounds) == {i: s.rounds for i, s in stats[group].items()}, "图数或回合无法对齐 " + group)

    def subset(child, parent):
        for i, s in stats[child].items():
            p = stats[parent].get(i)
            require(p and (s.maps is None or s.maps <= p.maps) and s.rounds <= p.rounds,
                    f"子集超过母集 {child}/{parent} #{i}")

    by_tier = defaultdict(list)
    for name, eid in scope["events"].items():
        by_tier[scope["tiers"][name]].append(eid)
        subset("po" + eid, eid)
        subset("win" + eid, eid)
        require(2 * sum(r.rounds for r in stats["win" + eid].values()) == sum(r.rounds for r in stats[eid].values()),
                "胜图回合与本站总回合不符 " + eid)
    ids = list(scope["events"].values())
    high = [eid for tier in TIERS if tier in HIGH for eid in by_tier[tier]]
    reconcile("year", ids)
    reconcile("majors", by_tier["Major"])
    reconcile("elite", high)
    reconcile("playoff", ["po" + eid for eid in ids])
    reconcile("eliteplayoff", ["po" + eid for eid in high])
    reconcile("bigplayoff", ["po" + eid for eid in high + by_tier["Big"]])
    reconcile("year", ["pre", "playoff"])
    for a, b in (("top5", "top10"), ("top10", "year"), ("final", "playoff"),
                 ("top10playoff", "playoff"), ("top10playoff", "top10")):
        subset(a, b)
    return players, stats
