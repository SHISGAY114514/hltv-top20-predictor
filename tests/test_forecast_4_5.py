import csv
import json
import shutil
import unittest
from collections import Counter
from copy import deepcopy
from datetime import date
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from htpm import forecast_4_5 as htpm
from htpm.core import DataError, fingerprint
from htpm.forecast_4_2 import publish
from htpm.forecast_4_5 import PROVISIONAL_INPUT as DEFAULT_INPUT, PROVISIONAL_SNAPSHOT as RELEASE_SNAPSHOT, context, score_policy
from htpm.fusion import blend, set_shares
from htpm.pipeline import load
from htpm.replay_4_5 import evaluate


class FusionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = htpm.calculate(DEFAULT_INPUT)
        cls.people = [p for p in cls.result["players"] if p["eligible"]]
        cls.policies = cls.result["event_weights"]

    def test_release_and_comparison(self):
        self.assertEqual((htpm.VERSION, self.result["version"]), ("4.5", "HTPM-4.5"))
        self.assertEqual((self.result["cutoff"], self.result["h_cutoff"]), ("2026-12-13", "2026-11-17"))
        self.assertEqual((len(self.result["players"]), len(self.people)), (303, 185))
        path = publish(self.result, verify=True)
        self.assertEqual(path.parent.name, RELEASE_SNAPSHOT)
        with (path.parent/"comparison.csv").open(encoding="utf8", newline="") as stream:
            rows = list(csv.reader(stream))[1:]
        self.assertEqual([r[0] for r in rows], [p["name"] for p in self.people])
        # Independent, three-decimal 13 December report before any weight changes.
        original = sorted(self.people, key=lambda p:p["snapshot_rank"])
        ref = [[p["id"], p["snapshot_rank"], format(p["reference_score"], ".3f")] for p in original]
        self.assertEqual(fingerprint(ref), "771c65002133223b17774e1e7291e9835834cc86600e84f934aa4ac702746748")
        self.assertEqual([p["rank"] for p in self.people], list(range(1, 186)))
        self.assertEqual([p["id"] for p in original[:10]], [p["id"] for p in self.people[:10]])
        self.assertEqual({p["id"] for p in original[:20]}, {p["id"] for p in self.people[:20]})
        self.assertEqual(sum(p["rank"]!=p["snapshot_rank"] for p in self.people[:20]), 7)
        self.assertEqual([p["id"] for p in self.people[19:21]], ["torzsi","tn1r"])

    def test_correct_awards_and_scores(self):
        self.assertEqual(self.result["state"], "provisional")
        self.assertEqual([(p["id"],a["kind"],a["dominance_points"]) for p in self.people
                          for a in p["awards"] if a["event"]==self.result["majors"][-1]],
                         [("molodoy","MVP",0.)])
        for p in self.result["players"]:
            self.assertAlmostEqual(sum(p["contributions"].values()), p["score"])
            self.assertAlmostEqual(sum(p["reference_contributions"].values()), p["reference_score"])
            for k in "OCTRH":
                self.assertEqual(p["contributions"][k], p["reference_contributions"][k])
            self.assertIn("vrs_coverage", p)
            self.assertIn("quarterfinal_outside_filter", p["tier_stages"]["Big"])
            for award in p["awards"]:
                if award["kind"] == "VP":
                    pol = self.policies[award["event"]]
                    grade = load("config/model.json")["tiers"][pol["tier"]]["EVP"]
                    fraction = load("config/season_4_3.json")["vp_fraction_of_basic_evp"][award["grade"]]
                    self.assertAlmostEqual(award["points"],grade*fraction*pol["honor_multiplier"])

    def test_within_tier_mean_and_scale(self):
        self.assertEqual(Counter(p["tier"] for p in self.policies.values()),
                         {"Major":2, "Super-elite":1, "Elite":5, "Big":11, "Medium":5})
        self.assertEqual(self.result["tier_shares"],
                         {"Major":.30,"Super-elite":.15,"Elite":.27,"Big":.23,"Medium":.05})
        self.assertEqual(self.policies["PGL Cluj-Napoca 2026"]["tier"], "Elite")
        self.assertEqual(max((p["event_factor"],e) for e,p in self.policies.items() if p["tier"]=="Big")[1],
                         "BLAST Rivals 2026 Season 2")
        previous = score_policy(context(), fusion=False)[1]["event_policies"]
        base = load("config/model.json")
        for tier in self.result["tier_shares"]:
            peers = [p for p in self.policies.values() if p["tier"]==tier]
            self.assertAlmostEqual(mean(p["event_factor"] for p in peers),
                                   mean(p["observed_factor"] for p in peers))
        for e,p in self.policies.items():
            self.assertAlmostEqual(p["event_factor"], .5*(p["observed_factor"]+p["reference_factor"]))
            for stage,value in p["stage_factors"].items():
                self.assertAlmostEqual(value/p["event_factor"], previous[e]["stage_factors"][stage]/p["observed_factor"])
            res = self.result["tier_resume_factors"][p["tier"]]
            self.assertAlmostEqual(p["honor_multiplier"], res*p["event_factor"])
            self.assertAlmostEqual(p["mvp_base_points"], p["honor_multiplier"]*base["tiers"][p["tier"]]["MVP"])

    def test_reject_ambiguous_weights(self):
        _, config, opts, _, _ = context()
        for amount in (-.1, 1.1, float("nan")):
            with self.assertRaises(DataError):
                set_shares(deepcopy(config), dict(opts,resume_shrink=amount))
        with self.assertRaises(DataError):
            set_shares(deepcopy(config), dict(opts,tier_shares=dict(opts["tier_shares"],Major=.9)))
        with self.assertRaises(DataError):
            blend(deepcopy(self.policies), load("config/model.json"), config, dict(opts,reference_percent={}))

    def test_import_isolated_award_update(self):
        with TemporaryDirectory() as d:
            folder = Path(d)/"input"
            shutil.copytree(DEFAULT_INPUT, folder)
            path = folder/"event.json"
            meta = json.loads(path.read_text(encoding="utf8"))
            # A synthetic fixture, confined to this temporary directory.
            meta["awards"]["evps"] = ["zywoo"]
            path.write_text(json.dumps(meta),encoding="utf8")
            with self.assertRaises(DataError):
                context(folder, date(2026,12,15))
            meta.update(awards_status="complete",as_of="2026-12-15")
            meta["awards"].update(published_on="2026-12-15",source="https://www.hltv.org/news/1/test-only")
            path.write_text(json.dumps(meta),encoding="utf8")
            with self.assertRaises(DataError):
                context(folder, date(2026,12,14))
            result = htpm.calculate(folder, date(2026,12,15))
            self.assertTrue(result["custom_input"])
            self.assertEqual(result["state"],"formal")
            self.assertEqual([(p["id"],a["position"]) for p in result["players"] for a in p["awards"]
                              if a["event"]==result["majors"][-1] and a["kind"]=="EVP"], [("zywoo",1)])
            with (folder/"maps.csv").open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaises(DataError):
                context(folder, date(2026,12,15))

    def test_replay_without_2026_schedule(self):
        result = evaluate()
        self.assertEqual(result, load("output/forecast_4_5/replay_2025.json"))
        self.assertFalse(result["use_2026_reference_percents"])
        self.assertFalse(result["within_tier_retro_order"])
        self.assertEqual(result["selected_shrink"], .25)
        self.assertEqual(result["scenarios"]["new_shares_shrink_25"]["fixed_H"]["top20_hits"], 19)
