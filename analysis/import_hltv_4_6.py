"""Pack user-visible HLTV "Players" tables into the offline 4.6 data format.

Input JSON files use {"sheets": {"<key>": {"caption": ..., "url": ...,
"header": ..., "rows": [[HLTV id, name, teams, Maps, Rounds, Net Kills /24,
Eco Swing, Rnd Swing, Rating 3.0], ...]}}}. No private page state required.
One table per main event, playoff filter and won-map filter, and the combined
slices listed in htpm.official_4_6. Supply the input files in any order.
"""
import argparse
import json
import re
from pathlib import Path

from htpm.core import require, iso
from htpm.official_4_6 import calendar, expected_queries, validate_stats, FIELDS


def pack(year, files, date):
    iso(date, "采集日期")
    source = {}
    for f in files:
        for k, value in json.loads(f.read_bytes())["sheets"].items():
            require(k not in source, "重复统计表 " + k)
            source[k] = value
    scope = calendar(year)
    queries = expected_queries(scope)
    require(set(queries) <= set(source), "缺少表格 " + str(sorted(queries.keys() - source.keys())))
    names = {int(r[0]): r[1].strip() for r in source["year"]["rows"]}
    tables = {}
    for key, url in queries.items():
        sheet = source[key]
        header = " ".join(sheet["header"].split())
        require(header == "Player Teams Maps Rounds Net Kills /24 Eco Swing Rnd Swing Rating 3.0",
                "列名或版本不符 " + key)
        caption = sheet["caption"]
        require(sheet["url"] == url, "筛选链接不符 " + key + " " + sheet["url"])
        count = re.search(r"Match filters\s+([0-9,]+) maps?\b", caption)
        require(count and "MIN. MAPS PER PLAYER\n1\n" in caption, "未显示单图起计 " + key)
        filters = {"Top5": "OPP. RANK\nTop 5", "Top10": "OPP. RANK\nTop 10",
                   "PRE_PLAYOFF": "MATCH TYPE\nPre-playoff", "=PLAYOFFS": "MATCH TYPE\nPlayoffs",
                   "GRAND_FINAL": "MATCH TYPE\nGrand final", "=WON": "MAP RESULT\nWon maps"}
        for condition, label in filters.items():
            require(condition not in url or label in caption, "可见筛选条件不符 " + key)
        if key.isdigit():
            event = scope["labels"][key]
            require("FINISHED\n" + event + "\n" in caption, "赛事标题不符 " + key + " " + caption[:160])
        rows = []
        for ident, nick, _, n, rd, net, eco, swing, rating in sheet["rows"]:
            ident = int(ident)
            require(names.get(ident) == nick.strip(), "ID 与昵称不一致 " + nick)
            require(eco.endswith("%") and swing.endswith("%"), "统计列错位")
            # For "Won maps" the displayed Maps column is NOT the number of wins.
            maps = None if key.startswith("win") else int(n)
            rows.append([ident, maps, int(rd), float(rating), float(net), float(eco[:-1]), float(swing[:-1])])
        tables[key] = {"url": url, "page_maps": int(count[1].replace(",", "")), "rows": sorted(rows)}
    result = {"schema": "HTPM-4.6-HLTV", "year": year, "retrieved_on": date, "rating": "3.0",
              "columns": FIELDS, "players": {str(i): names[i] for i in sorted(names)}, "tables": tables}
    validate_stats(result, scope)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("year", type=int, choices=[2025, 2026])
    parser.add_argument("date")
    parser.add_argument("output", type=Path)
    parser.add_argument("files", nargs="+", type=Path)
    a = parser.parse_args()
    data = pack(a.year, a.files, a.date)
    # One table per line for review. The metadata and statistics are normal JSON.
    text = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    a.output.write_bytes((text.replace(',"rows":[', ',\n"rows":[').replace(']},', ']},\n') + "\n").encode())
    print(a.output, len(data["tables"]), "tables,", len(data["players"]), "players")


if __name__ == "__main__":
    main()
