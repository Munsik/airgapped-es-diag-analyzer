"""9.6.0 evidence and reporting regressions. Synthetic fixtures, no external bundles."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_logsdb import Bundle, GB, M, w
from esdoctor.engine import analyze
from esdoctor.i18n import set_lang, T
from esdoctor.model import Severity
from esdoctor.report import html, text
from esdoctor.rules.cost import _drain_after_ms
from esdoctor.settings_kb import default_for


def fixture(root, version="9.6.0"):
    b = Bundle(version=version)
    b.index("reference", 12 * GB, M, mode="lookup")
    b.explain["reference"] = {"managed": False}
    b.index("catalog", 20 * GB, M, mode="vectordb_columnar")
    b.settings["catalog"]["settings"]["index"].update(
        store={"preload": ["veb", "vex", "cenivf", "veq"]}, number_of_routing_shards="4")
    b.settings["reference"]["defaults"] = {"index.number_of_routing_shards": "16"}
    names = [".ds-metrics-cpu-default-%06d" % i for i in range(1, 13)]
    for ix in names:
        b.index(ix, 100 * M, M, mode="time_series", policy="old")
        b.explain[ix] = {"managed": False}
    b.stream("metrics-cpu-default", names, policy="old", index_mode="time_series")
    ds = b.data_streams[0]
    ds.update(minimum_lifecycle_enabled=True, next_generation_managed_by="Data stream lifecycle")
    for i in ds["indices"]:
        i["managed_by"] = "Data stream lifecycle"
    b.policies["old"] = {"in_use_by": {"indices": names + ["reference"], "data_streams": [ds["name"]]},
                         "policy": {"phases": {"hot": {"actions": {"rollover": {"max_age": "1d"}}},
                                               "warm": {"min_age": "1d"}}}}
    b.write(root)
    w(root, "pipelines.json", {"a": {"processors": []}, "b": {"processors": []}})
    w(root, "cluster_settings.json", {"persistent": {"ingest.pipeline.max_pipelines": "3"},
                                      "transient": {"ingest": {"pipeline": {"max_pipelines": 2}}}})
    w(root, "repositories.json", {"backup": {"type": "s3", "settings": {
        "disable_chunked_encoding": "false", "bucket": "DO_NOT_COPY"}},
        "other": {"type": "fs", "settings": {"disable_chunked_encoding": True}}})
    w(root, "logs/server.log", "[ERROR] cannot wrap PEK for disk\n")
    return names


class Checks(unittest.TestCase):
    lang = "en"
    def setUp(self):
        set_lang(self.lang)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.names = fixture(self.root)

    def read(self, name):
        return json.loads((self.root / name).read_text())

    def result(self, **kw):
        r = analyze(str(self.root), **kw)
        self.assertFalse(r.errors, r.errors)
        return r, {f.id: f for f in r.findings}

    def test_lifecycle_and_vector(self):
        r, fs = self.result()
        self.assertEqual(fs["ILM-010"].severity, Severity.INFO)
        self.assertEqual([row["verdict_id"] for row in r.bottleneck()[:2]], ["missing", "missing"])
        self.assertNotIn(" None ", text.markdown(r))
        w(self.root, "licenses.json", {"license": {"type": "basic"}})
        self.assertNotIn("LIC-001", self.result()[1])
        self.assertEqual(fs["SET-001"].evidence["rows"][0][2], "10000")
        self.assertIsNone(_drain_after_ms(r.ctx, self.names[-1]))
        for key in ["ILM-003", "ILM-004", "ILM-006", "VER-001", "PERF-008", "DISK-006"]:
            self.assertNotIn(key, fs)
        self.assertIn("catalog", str(fs["DISK-007"].evidence))
        self.assertEqual(default_for("index.codec", r.ctx, index="catalog"), "best_compression")
        self.assertEqual(default_for("index.queries.cache.enabled", r.ctx, index="catalog"), "true")
        self.assertEqual(fs["OVS-002"].evidence["rows"][0][-1], T("es96.minimum"))

    def test_mixed_ownership(self):
        ds = self.read("commercial/data_stream.json")
        ds["data_streams"][0]["indices"][0].update(managed_by="Index Lifecycle Management", ilm_policy="old")
        w(self.root, "commercial/data_stream.json", ds)
        (self.root / "commercial/ilm_explain.json").unlink()
        r, fs = self.result()
        self.assertEqual(_drain_after_ms(r.ctx, self.names[0]), 2 * 86400000)
        self.assertIsNone(_drain_after_ms(r.ctx, self.names[1]))
        self.assertIn("ILM-006", fs)
        self.assertEqual(fs["ILM-006"].evidence["rows"][0][-1], 1)
        ds["data_streams"][0]["next_generation_managed_by"] = "Index Lifecycle Management"
        w(self.root, "commercial/data_stream.json", ds)
        self.assertNotIn("ILM-010", self.result()[1])

    def test_explicit_retention(self):
        data = self.read("commercial/data_stream.json")
        ds = data["data_streams"][0]
        ds.pop("minimum_lifecycle_enabled")
        ds["lifecycle"] = {"data_retention": "30d", "effective_retention": "7d"}
        w(self.root, "commercial/data_stream.json", data)
        r, fs = self.result()
        self.assertNotIn("ILM-010", fs)
        self.assertEqual(_drain_after_ms(r.ctx, self.names[0]), 7 * 86400000)

    def test_pipeline_boundaries(self):
        f = self.result()[1]["ING-003"]
        self.assertEqual(f.severity, Severity.WARNING)
        self.assertEqual(f.evidence["rows"], [[2, 2, "transient"]])
        for v in (3, "invalid", -1, 0, True):
            w(self.root, "cluster_settings.json", {"persistent": {"ingest.pipeline.max_pipelines": v}})
            self.assertNotIn("ING-003", self.result()[1])
        w(self.root, "cluster_settings.json", {})
        w(self.root, "pipelines.json", {str(i): {"processors": []} for i in range(10000)})
        self.assertEqual(self.result()[1]["ING-003"].severity, Severity.INFO)
        w(self.root, "cluster_settings_defaults.json", {"defaults": {"ingest.pipeline.max_pipelines": "5000"}})
        self.assertEqual(self.result()[1]["ING-003"].severity, Severity.WARNING)
        w(self.root, "pipelines.json", {"error": {}, "status": 403})
        r, fs = self.result()
        self.assertNotIn("ING-003", fs)
        self.assertIn("ops.r_pipeline_limit", [s["rule"] for s in r.ctx.skipped_rules])

    def test_exact_evidence(self):
        nodes = self.read("nodes.json")
        node = next(iter(nodes["nodes"].values()))
        node["settings"] = {"s3": {"client": {"default": {"disable_chunked_encoding": True}}}}
        w(self.root, "nodes.json", nodes)
        r, fs = self.result()
        self.assertEqual(len(fs["SNP-008"].evidence["rows"]), 2)
        self.assertNotIn("DO_NOT_COPY", str(r.to_dict()))
        self.assertEqual(fs["IDX-016"].evidence["rows"], [["catalog", "4", "-"]])
        self.assertEqual(fs["LOG-001"].severity, Severity.WARNING)
        self.assertTrue(fs["LOG-001"].refs)
        w(self.root, "logs/server.log", "")
        self.assertNotIn("LOG-001", self.result()[1])

    def test_versions(self):
        for version in ("9.5.3", "9.6.1", "9.7.0", "unknown"):
            fixture(self.root, version)
            r, fs = self.result()
            self.assertEqual("VER-001" in fs, version in ("9.7.0", "unknown"))
            if version in ("9.7.0", "unknown"):
                self.assertNotIn("LOG-001", fs)
                self.assertNotIn("ILM-003", fs)
                self.assertFalse(r.scope["es96_checks_enabled"])
            else:
                self.assertEqual(fs["LOG-001"].severity, Severity.WARNING if version == "9.5.3" else Severity.OK)
            if version != "9.6.1":
                self.assertFalse(set(fs).intersection({"SNP-008", "IDX-016", "ILM-010", "ING-003"}))
            if version == "9.5.3":
                self.assertIn("ILM-003", fs)
        fixture(self.root)
        ns = self.read("nodes.json")
        next(iter(ns["nodes"].values()))["version"] = "9.5.3"
        w(self.root, "nodes.json", ns)
        r, fs = self.result()
        self.assertTrue(r.scope["es96_checks_withheld"])
        self.assertNotIn("ING-003", fs)
        next(iter(ns["nodes"].values()))["version"] = "9.6.1"
        w(self.root, "nodes.json", ns)
        self.assertNotIn("LOG-001", self.result()[1])

    def test_scope_and_reports(self):
        w(self.root, "cluster_settings.json", "{")
        r, fs = self.result(only=["settings"], skip_ok=True)
        self.assertEqual(r.grade_id, "partial")
        self.assertGreater(r.scope["skipped"], 0)
        self.assertEqual(r.scope["selected"], r.scope["completed"] + r.scope["skipped"])
        self.assertEqual(r.to_dict()["scope"], r.scope)
        self.assertIn(r.scope_lines()[0], text.console(r))
        self.assertIn(r.scope_lines()[0], text.markdown(r))
        w(self.root, "repositories.json", {"<em>test</em>": {"type": "s3", "settings": {"disable_chunked_encoding": True}}})
        page = html.render(self.result()[0])
        self.assertIn("&lt;em&gt;test&lt;/em&gt;", page)
        self.assertNotIn("<em>test</em>", page)
        self.assertIn("data-basis='fact'", page)
        self.assertIn("id='skipped'", page)
        self.assertIn(T("scope.versions"), page)


if __name__ == "__main__":
    suite = unittest.TestSuite()
    for lang in ("en", "ko"):
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(type(lang, (Checks,), {"lang": lang})))
    sys.exit(not unittest.TextTestRunner(stream=sys.stdout).run(suite).wasSuccessful())
