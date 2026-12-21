import csv
import json
import re
import unittest
from collections import Counter
from copy import deepcopy
from datetime import date
from io import StringIO
from statistics import mean
from tempfile import TemporaryDirectory
from unittest.mock import patch

import htpm
from htpm.core import DataError, fingerprint
from htpm.evidence_4_6 import evidence, policies, validate_config
from htpm.forecast_4_5 import PROVISIONAL_INPUT
from htpm.forecast_4_6 import PARTS, RELEASE_SNAPSHOT
from htpm.official_4_6 import calendar, validate_stats, expected_queries
from htpm.pipeline import load
from htpm.replay_4_6 import evaluate
from htpm.report_4_6 import DEST, READING, comparison_csv, publish
from htpm.scoring_4_6 import achievement, coverage, index, opposition, peak_transform, score_season
from htpm.weight_stress_4_6 import pair_limit, shifts, stress_report


class SeasonTables(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ev = evidence()
        cls.raw = load("data/2026/hltv_4_6.json")
        cls.s = cls.ev.stats

    def test_authoritative_calendar(self):
        e = self.ev
        self.assertEqual([len(v) for v in e.scope["order"].values()], [2,1,6,10,5])
        self.assertEqual(list(e.scope["events"].values())[:3], ["8301","8302","8240"])
        self.assertIn("BLAST Rivals 2026 Season 2", e.scope["order"]["Elite"])
        self.assertEqual(len(expected_queries(e.scope)),83)
        self.assertEqual(e.audit["maps"],dict(year=1643,majors=205,elite=766,pre=1261,
                         playoff=382,eliteplayoff=155,bigplayoff=295,final=85))
        self.assertEqual((e.audit["rounds"],e.audit["records"],e.audit["previous_maps"]),(35612,6326,1501))
        self.assertEqual(e.audit["aligned_archive_cells"],672)
        self.assertEqual(self.raw["tables"]["8302"]["page_maps"],102)
        self.assertEqual([self.raw["tables"][k]["page_maps"] for k in ("po8250","po8251")],[7,7])
        self.assertEqual(e.sources["year"].count("event="),24)
        self.assertEqual(e.sources["elite"].count("event="),9)
        self.assertEqual(e.sources["bigplayoff"].count("event="),19)
        self.assertNotIn("rankingFilter",e.sources["playoff"])
        with self.assertRaises(DataError):
            calendar(2027)

    def test_maps_and_exposure(self):
        for ident,stat in self.s["year"].items():
            self.assertEqual(sum(self.s[t][ident].maps for t in ("pre","playoff") if ident in self.s[t]),stat.maps)
            self.assertEqual(sum(self.s[t][ident].rounds for t in self.ev.scope["events"].values() if ident in self.s[t]),
                             stat.rounds)
        for key in self.ev.scope["events"].values():
            self.assertTrue(all(s.maps is None for s in self.s["win"+key].values()))
            self.assertEqual(sum(s.rounds for s in self.s[key].values()),
                             2*sum(s.rounds for s in self.s["win"+key].values()))
        x = next(i for i,n in self.ev.names.items() if n=="xfl0ud")
        self.assertEqual((self.s["year"][x].maps,self.s["top10"][x].maps,self.s["top10"][x].rating),(69,43,1.14))

    def test_detect_wrong_scope_ids_and_data(self):
        for action in ["url","duplicate","winner","rounds","year","top5","missing"]:
            d=deepcopy(self.raw)
            t=d["tables"]
            if action=="url":
                t["top5"]["url"]=t["top10"]["url"]
            elif action=="duplicate":
                t["top10"]["rows"].append(t["top10"]["rows"][0])
            elif action=="winner":
                t["win8301"]["rows"][0][1]=1
            elif action=="rounds":
                t["win8301"]["rows"][0][2]-=1
            elif action=="year":
                t["year"]["rows"][0][2]+=1
            elif action=="top5":
                t["top5"]["rows"][0][2]=100000
            else:
                t.pop("po8302")
            with self.subTest(action=action), self.assertRaises(DataError):
                validate_stats(d,self.ev.scope)

    def test_config_rejects_drift(self):
        for change in [dict(order_step=-.01),dict(soft_peak_start=105),dict(whole_rating_share=2),
                       dict(minimum_discovery_maps=0),dict(weights=dict(self.ev.config["weights"],O=30)),
                       dict(quality_mix={"event":1}),dict(pressure_residuals={"final":[.3,3]})]:
            with self.assertRaises(DataError):
                validate_config(dict(self.ev.config,**change))

    def test_tier_order_and_neutral_multiplier(self):
        ev=self.ev
        w=policies(ev,ev.config)
        for names in ev.scope["order"].values():
            self.assertAlmostEqual(mean(w[n]["event_factor"] for n in names),mean(ev.observed[n] for n in names))
            self.assertEqual([w[n]["official_order"] for n in names],list(range(1,len(names)+1)))
            self.assertTrue(all(w[n]["resume_factor"]==1 for n in names))
            for a,b in zip(names,names[1:]):
                self.assertGreater(w[a]["mvp_base_points"],w[b]["mvp_base_points"])
                self.assertAlmostEqual(w[a]["event_factor"]-w[b]["event_factor"],.01*w[a]["tier_mean"])
        flat=policies(ev,dict(ev.config,order_step=0))
        for names in ev.scope["order"].values():
            self.assertEqual(len({flat[e]["event_factor"] for e in names}),1)
        hk=w["BLAST Rivals 2026 Season 2"]
        self.assertEqual((hk["previous_tier"],hk["tier"],hk["official_order"]),("Big","Elite",6))
        self.assertAlmostEqual(hk["mvp_base_points"],16.187,places=3)

    def test_bounded_monotone_functions(self):
        a=[achievement(x,60,self.ev.config) for x in range(401)]
        self.assertEqual(a[0],0)
        self.assertTrue(all(0<=x<y<=100 for x,y in zip(a,a[1:])))
        self.assertEqual(peak_transform(85,85),85)
        self.assertEqual(peak_transform(140,100),100)
        self.assertLess(peak_transform(98,85),peak_transform(140,85))
        self.assertLess(peak_transform(140,85),100)
        self.assertEqual(coverage({},self.ev.config),0)
        self.assertEqual(opposition({},self.ev.config),50)
        s=next(iter(self.s["top10"].values()))
        self.assertAlmostEqual(opposition(dict(top10=s,top5=s),self.ev.config),
                               50+s.maps/(s.maps+25)*(index(s,self.ev.config)-50))


class Forecast46(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=htpm.calculate()
        cls.p=[x for x in cls.r["players"] if x["eligible"]]
        cls.by={x["id"]:x for x in cls.p}
        cls.replay=evaluate()

    def test_default_and_historical_boundary(self):
        self.assertEqual((htpm.__version__, self.r["version"]),("4.6","HTPM-4.6"))
        self.assertEqual((self.r["cutoff"],self.r["event_cutoff"],self.r["award_cutoff"]),
                         ("2026-12-21","2026-12-13","2026-12-17"))
        with self.assertRaises(DataError):
            htpm.calculate(PROVISIONAL_INPUT)
        with self.assertRaises(DataError):
            htpm.calculate(today=date(2026,12,17))
        self.assertEqual(self.r["config"]["comparison_snapshot"],"08b48174be1a9859")
        self.assertEqual((len(self.r["audit"]["previous_reversed"]),self.r["audit"]["ordered_pairs"]),(12,71))

    def test_every_player_aligned_and_eligible(self):
        self.assertEqual((len(self.r["players"]),len(self.p)),(303,194))
        self.assertEqual(sorted(p["previous_rank"] for p in self.p if p["previous_rank"]),list(range(1,187)))
        self.assertEqual(len({p["hltv_id"] for p in self.r["players"]}),303)
        for p in self.r["players"]:
            self.assertEqual(p["eligible"],bool(p["mvp"] or p["evp"] or
                 (len(p["events"])>=2 and p["details"]["year"]["maps"]>=20)))
            self.assertEqual(p["eligible"],bool(p["rank"]))
        self.assertEqual(len(self.r["audit"]["newly_eligible"]),8)
        self.assertEqual(min(p["rank"] for p in self.p if not p["previous_rank"]),81)
        k=self.by["kair0n-"]
        self.assertEqual((k["hltv_id"],k["previous_maps"],k["previous_rank"]),(19920,29,None))
        self.assertEqual(set(k["previous_ids"]),{"kair0n-","kair0n"})
        self.assertEqual(self.by["jeorge"]["previous_ids"],["jeorgesnorts"])

    def test_ranking_and_transitions(self):
        self.assertEqual([p["rank"] for p in self.p],list(range(1,195)))
        self.assertEqual({p["id"] for p in self.p[:30]},set(READING))
        self.assertEqual([p["id"] for p in self.p[:5]],["zywoo","donk","m0nesy","kscerato","molodoy"])
        self.assertEqual([p["id"] for p in self.p[19:21]],["xfl0ud","dem0n"])
        self.assertEqual((self.by["niko"]["rank_change"],self.by["torzsi"]["rank_change"]),(3,-4))
        for i, p in enumerate(self.p):
            if i:
                self.assertLessEqual(p["score"],self.p[i-1]["score"])
                self.assertAlmostEqual(p["gap_above"],self.p[i-1]["gap_below"])
            self.assertEqual(set(p["transition"]),set(self.r["transition"]))
            self.assertEqual(p["transition"]["current"],dict(rank=p["rank"],score=p["score"]))
            if p["previous_rank"]:
                self.assertAlmostEqual(sum(p["contribution_changes"].values()),p["score"]-p["previous_score"])
            else:
                self.assertIsNone(p["transition"]["previous"])
                self.assertIsNone(p["score_change"])
        paths=self.by["kscerato"]["transition"]
        self.assertEqual([paths[k]["rank"] for k in ("previous","tiers","order","stats","current")],[5,5,5,4,4])

    def test_scoring_and_zero_adjustments(self):
        self.assertEqual(sum(self.r["weights"].values()),100)
        for p in self.r["players"]:
            self.assertTrue(all(p["contributions"][k]==0 for k in "THR"))
            self.assertTrue(all(0<=p["features"][k]<=100 for k in PARTS))
            self.assertAlmostEqual(p["score"],sum(p["features"][k]*self.r["weights"][k]/100 for k in PARTS))
            self.assertAlmostEqual(p["resume_points"],max(0.,sum(a["points"] for a in p["awards"])+p["event_credit"]))
            self.assertLessEqual(abs(p["event_credit"]),2.5)
        self.assertEqual(self.r["audit"]["old_peak_capped"],["ZywOo","donk","molodoy"])
        self.assertGreater(self.by["zywoo"]["features"]["P"],self.by["donk"]["features"]["P"])

    def test_awards_unique_quality_and_order(self):
        ledger={(a["event"],p["id"]):a for p in self.p for a in p["awards"]}
        self.assertEqual(Counter(a["kind"] for a in ledger.values()),{"MVP":24,"EVP":133,"VP":1})
        self.assertEqual(sum(len(p["awards"]) for p in self.r["players"]),158)
        self.assertEqual(len(self.r["award_signals"]),22)
        for e in self.r["scope"]:
            rows=[a for (event,_),a in ledger.items() if event==e and a["kind"]!="VP"]
            rows.sort(key=lambda a:a["position"] or 0)
            self.assertEqual(rows[0]["kind"],"MVP")
            self.assertTrue(all(x["points"]>=y["points"] for x,y in zip(rows,rows[1:])))
        event="BLAST Open Rotterdam 2026"
        winner=ledger[event,"ropz"]["points"]
        for pid in ["zywoo","flamez"]:
            self.assertTrue(.95*winner<=ledger[event,pid]["points"]<=winner)
        e="BLAST Bounty 2026 Season 1 Finals"
        self.assertEqual(ledger[e,"jame"]["grade"],"high VP")
        self.assertGreater(ledger[e,"niko"]["weak_reduction"],0)
        self.assertEqual(ledger[e,"niko"]["dominance_points"],0)
        self.assertEqual(sum(a.get("weak_reduction",0)>0 for a in ledger.values()),1)
        self.assertEqual(ledger["PGL Major Singapore 2026","kscerato"]["proximity_points"],0)
        self.assertEqual(sum(e=="PGL Major Singapore 2026" for e,pid in ledger),10)

    def test_sensitivity_matches_each_order(self):
        self.assertEqual(len(self.r["scenarios"]),20)
        for key,trial in self.r["scenarios"].items():
            ranked=sorted(self.p,key=lambda p:(-p["scenarios"][key]["score"],p["id"]))
            self.assertEqual([p["scenarios"][key]["rank"] for p in ranked],list(range(1,195)))
            self.assertEqual(trial["first_25"],[p["id"] for p in ranked[:25]])
            self.assertEqual(trial["first_25"][:5],[p["id"] for p in self.p[:5]])
        self.assertEqual(self.by["xfl0ud"]["sensitivity"]["top20"],19)
        self.assertEqual(self.by["dem0n"]["sensitivity"]["top20"],1)
        self.assertEqual(self.r["scenarios"]["sample"]["first_25"][19],"dem0n")
        for pair in self.r["crossovers"]:
            def score_at(pid,amount):
                p=self.by[pid]
                return p["score"]+amount*(p["features"][pair["target"]]-p["features"][pair["source"]])/100
            x=pair["weight_transfer"]
            for k in ("leader","challenger"):
                self.assertAlmostEqual(score_at(pair[k],x),pair["tied_score"])
            self.assertGreater(score_at(pair["challenger"],x+.01),score_at(pair["leader"],x+.01))

    def test_joint_weight_grid(self):
        joint=stress_report(self.r)
        self.assertEqual(joint,load("output/forecast_4_6/weight_stress.json"))
        g=joint["grids"]
        self.assertEqual([g[k]["runs"] for k in ("1","2")],[393,8135])
        self.assertEqual(g["2"]["occupants"]["10"],{"niko":7532,"kyousuke":603})
        self.assertEqual(g["2"]["occupants"]["20"],{"xfl0ud":6729,"dem0n":1406})
        self.assertEqual(g["2"]["additions"],{"dem0n":1406})
        self.assertTrue(all(g["2"]["players"][p["id"]]["best"] == g["2"]["players"][p["id"]]["worst"]
                            for p in self.p[:9]+self.p[17:19]))
        seen=set(shifts(2))
        self.assertEqual(len(seen),8135)
        self.assertTrue(set(shifts(1))<=seen and all(sum(t)==0 and max(map(abs,t))<=2 for t in seen))

    def test_exact_margin_bound_matches_enumeration(self):
        for i in (4,10,13,14,19,20):
            a,b=self.p[i-1:i+1]
            bound=pair_limit(a,b)
            diff=[(a["features"][k]-b["features"][k])/100 for k in PARTS]
            low=min(bound["margin"]+sum(d*t for d,t in zip(diff,ds)) for ds in shifts(2))
            self.assertAlmostEqual(low,bound["gap_at_two"])
            if i in (10,20):
                self.assertAlmostEqual(bound["radius_lower_bound"],1.102 if i==10 else .756,places=3)
                self.assertAlmostEqual(bound["margin"]-bound["loss_per_point"]*bound["radius_lower_bound"],0.)

    def test_2025_separate_diagnostic(self):
        v=self.replay["variants"]
        self.assertTrue(self.replay["retrospective"])
        self.assertFalse(self.replay["used_2026_calendar"])
        self.assertEqual(self.replay["audit"]["maps"]["year"],1582)
        self.assertEqual(self.replay["selected"],[1.,.5])
        self.assertEqual(len(self.replay["grid"]),25)
        self.assertEqual(self.replay["leave_one_out"]["selected_frequency"],[dict(count=30,parameters=[1.,.5])])
        self.assertEqual((v["4.5_fixed_H"]["mae_top20"],v["4.5_recomputed_H"]["mae_top20"]),(2.75,2.8))
        self.assertEqual((v["4.6"]["top20_hits"],v["4.6"]["top10_hits"],v["4.6"]["mae_top20"],
                          v["4.6"]["ordered_pairs_top30"]),(19,8,1.75,405))
        self.assertEqual(v["4.6"]["missed"],["yekindar"])
        self.assertEqual(v["4.6"]["false_positives"],["heavygod"])
        past=evidence(2025)
        people,_=score_season(past,detailed=True)
        london=[a for p in people for a in p["awards"] if not a["has_event_stats"]]
        self.assertEqual([a["event"] for a in london],["BLAST Open S2"])
        self.assertEqual(sum(a["kind"]=="EVP" and a["position"] is None for p in people for a in p["awards"]),4)

    def test_no_year_end_labels_in_prediction(self):
        def guarded(path):
            self.assertNotIn("official_top20_2025",str(path))
            self.assertNotIn("boundary_ranks",str(path))
            self.assertNotIn("data/2025/hltv_4_6",str(path))
            return load(path)
        with patch("htpm.evidence_4_6.load",side_effect=guarded), patch("htpm.replay_4_6.evaluate",side_effect=AssertionError):
            self.assertEqual(fingerprint(htpm.calculate()),fingerprint(self.r))

    def test_report_and_injected_file_corruption(self):
        path=publish(self.r, verify=True,replay_data=self.replay)
        self.assertEqual(path.parent.name,RELEASE_SNAPSHOT)
        self.assertEqual(json.loads(path.with_name("scores.json").read_text(encoding="utf8")),self.r)
        rows=list(csv.DictReader(StringIO(comparison_csv(self.r).lstrip("\ufeff"))))
        self.assertEqual(len(rows),194)
        self.assertEqual([v["选手"] for v in rows],[p["name"] for p in self.p])
        self.assertEqual(rows[19]["对前10_图数"],"43")
        self.assertEqual(rows[80]["4.5名次"],"")
        raw=(DEST/"HTPM-4.6.html").read_text(encoding="utf8")
        self.assertNotIn("<script src=",raw)
        data=json.loads(re.search(r'<script id="htdata" type="application/json">(.*?)</script>',raw).group(1))
        self.assertEqual(data["tag"],RELEASE_SNAPSHOT)
        self.assertEqual(len(data["players"]),194)
        self.assertEqual(len(data["events"]),24)
        self.assertEqual(len(data["urls"]),83)
        self.assertEqual(len({i for i in re.findall(' id="([^"]+)"',raw.split('<script id="htdata"')[0])}),
                         len(re.findall(' id="([^"]+)"',raw.split('<script id="htdata"')[0])))
        with TemporaryDirectory() as tmp:
            out=publish(self.r,dest=tmp,replay_data=self.replay)
            out.with_name("comparison.csv").write_text("changed",encoding="utf8")
            with self.assertRaises(DataError):
                publish(self.r,verify=True,dest=tmp,replay_data=self.replay)
            self.assertTrue((DEST/"latest.md").is_file())
