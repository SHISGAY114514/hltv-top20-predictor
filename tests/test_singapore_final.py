import unittest
from pathlib import Path
from htpm import forecast_4_5 as htpm
from htpm.forecast_4_5 import DEFAULT_INPUT, RELEASE_SNAPSHOT
from htpm.forecast_4_2 import publish
from htpm.major_import import read_json


class SingaporeFinal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = htpm.calculate()
        cls.people = {p["id"]: p for p in cls.res["players"]}

    def test_release(self):
        r = self.res
        self.assertEqual(publish(r, verify=True).parent.name, RELEASE_SNAPSHOT)
        self.assertEqual((r["cutoff"],r["h_cutoff"],r["state"]), ("2026-12-17","2026-12-17","formal"))
        self.assertEqual((len(self.people), sum(p["eligible"] for p in self.people.values())), (303,186))
        self.assertEqual((r["h_candidates"],r["h_alignment"]["players"]), (59,46))
        self.assertEqual([p["id"] for p in r["players"][19:21]], ["torzsi","xfl0ud"])
        self.assertEqual(self.people["krimbo"]["rank"], 34)

    def test_medals(self):
        event=self.res["majors"][-1]
        awards = {pid:a for pid,p in self.people.items() for a in p["awards"] if a["event"]==event}
        self.assertEqual(len(awards),10)
        self.assertGreater(awards["molodoy"]["dominance_points"],0)
        self.assertEqual(awards["kscerato"]["proximity_points"],0)
        evps = sorted((a["position"],pid) for pid,a in awards.items() if a["kind"]=="EVP")
        self.assertEqual(evps,list(enumerate("kscerato w0nderful heavygod zywoo b1t makazze xfl0ud donk krimbo".split(),1)))

    def test_stage_and_alignment(self):
        annual = read_json(DEFAULT_INPUT/"aggregate.json")["players"]
        event = self.res["majors"][-1]
        self.assertEqual((self.res["series"],self.res["maps"],self.res["participants"]),(41,102,80))
        for q in annual:
            self.assertEqual(q["annual"]["maps"],sum(e["maps"] for e in q["events"]))
            self.assertFalse(any(e["in_scope"] and e["name"].startswith(event+" Stage") for e in q["events"]))
            if q["id"] in self.people:
                person=self.people[q["id"]]
                self.assertEqual(sum(e["maps"] for e in q["events"] if e["name"]==event),
                                 sum(e["maps"] for e in person["events"] if e["event"]==event))
        self.assertEqual([e["maps"] for e in self.people["b1t"]["events"] if e["event"]==event],[20])
        self.assertFalse(any(e["event"]==event for e in self.people["910"]["events"]))
        h=self.res["h_alignment"]
        for p in self.people.values():
            self.assertAlmostEqual(sum(p["contributions"].values()),p["score"])
            if p["legacy_rank"] is not None:
                ref=h["core_median"]+h["scale"]*(p["legacy_score"]-h["reference_median"])
                self.assertAlmostEqual(p["contributions"]["H"],min(2.5,max(-2.5,(ref-p["portable"])*.2)))
            if p["legacy_score"] is None:
                self.assertEqual(p["contributions"]["H"],0)
