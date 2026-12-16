"""Offline coverage of version evidence, derived defaults and report destinations."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_logsdb import Bundle, GB, M, w
from esdoctor.basis import _MAP
from esdoctor.engine import analyze
from esdoctor.i18n import set_lang
from esdoctor.mask import Masker
from esdoctor.references import ARCHIVE, TOPICS, references
from esdoctor.report import handoff, html, text
from esdoctor.settings_kb import DOCS
from esdoctor.versions import release


class Checks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = temp.name
        self.file = Path(self.root)

    def read(self, name):
        return json.loads((self.file / name).read_text())

    def result(self, **kw):
        r = analyze(self.root, **kw)
        self.assertFalse(r.errors)
        for f in r.findings + r.hidden_ok:
            self.assertTrue(f.refs, f.id)
        return r, {f.id: f for f in r.findings}

    def test_registry(self):
        expected = set(_MAP) | {"DIF-%03d" % i for i in range(1, 15)}
        self.assertEqual(set(TOPICS), expected)
        self.assertTrue(all(url in ARCHIVE for _, url in DOCS.values()))
        for key in expected | {"CLU-004.disk", "HOT-005.cpu", "CLU-011.transient"}:
            for minor in [(8, i) for i in range(20)] + [(9, i) for i in range(7)]:
                refs = references([key], [minor])
                if minor[0] == 8 and key in {"ILM-010", "ING-003", "SNP-008", "IDX-016"}:
                    self.assertFalse(refs)
                    continue
                self.assertTrue(refs, (key, minor))
                for title, url in refs:
                    self.assertTrue(title)
                    self.assertEqual(urlsplit(url).netloc, "www.elastic.co")
                    self.assertIn("/reference/8.%d/" % minor[1] if minor[0] == 8 else "/docs/", url)
        self.assertFalse(references([], [(9, 6)], [("wrong", "https://example.com")]))

    def test_every_minor(self):
        for major, stop in ((8, 20), (9, 7)):
            for minor in range(stop):
                version = "%d.%d.0" % (major, minor)
                b = Bundle(version)
                b.index("test", GB, M)
                b.write(self.root)
                w(self.root, "cluster_settings.json", {"persistent": {"ingest.pipeline.max_pipelines": "500"}})
                w(self.root, "syscalls/sysctl.txt", "vm.max_map_count = 262144\n")
                r, fs = self.result()
                self.assertEqual(r.scope["versions"]["matched_release"], version)
                self.assertNotIn("VER-001", fs)
                self.assertEqual(fs["SYS-001"].severity, "OK" if (major, minor) < (8, 16) else "INFO")
                self.assertEqual("SET-001" in fs, (major, minor) == (9, 6))
                for f in fs.values():
                    for _, url in f.refs:
                        self.assertIn("/reference/8.%d/" % minor if major == 8 else "/docs/", url)

    def test_mixed_queues(self):
        for before, after, key, value, default in (
                ("8.19.0", "9.0.0", "search", "1000", "25000"),
                ("9.1.0", "9.2.0", "write", "10000", "12000")):
            Bundle(before).write(self.root)
            nodes = self.read("nodes.json")
            for i, n in enumerate(nodes["nodes"].values()):
                n["version"] = before if i else after
                n["os"]["allocated_processors"] = 16
                n["settings"] = {"thread_pool": {key: {"queue_size": value}}}
            w(self.root, "nodes.json", nodes)
            r, fs = self.result()
            self.assertEqual(r.scope["versions"]["status"], "mixed")
            rows = fs["SET-004"].evidence["rows"]
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0][1:3], [default, value])
            self.assertIn(after, rows[0][4])
            self.assertIn("VER-001", fs)
            self.assertFalse(fs["SET-004"].recommend)
            self.assertNotIn("SET-006", fs)
            self.assertFalse(r.bottleneck())

    def test_indeterminate(self):
        for version in ("9.6", "9.6.0-rc1", "9.6.0-SNAPSHOT", "9.6.0+test", "bad", "9.7.0", "8.20.0", "7.17.2"):
            Bundle(version).write(self.root)
            r, fs = self.result()
            self.assertIn("VER-001", fs)
            if version == "7.17.2":
                self.assertTrue(all("/7.17/" in url for f in fs.values() for _, url in f.refs))
            self.assertFalse(r.ctx.es96)
            self.assertTrue(r.scope["excluded"])
            self.assertNotEqual(r.grade_id, "good")
            self.assertFalse(any(f.recommend for f in fs.values() if f.id != "VER-001"))
        self.assertEqual(release("9.6.0-rc1"), (0, 0, 0))

    def test_sources(self):
        Bundle("9.6.0").write(self.root)
        (self.file / "version.json").unlink()
        self.assertEqual(self.result()[0].ctx.version, "9.6.0")
        w(self.root, "manifest.json", {"diagVersion": "9.6.0", "Product Version": {"version": "8.19.0"}})
        self.assertEqual(self.result()[0].scope["versions"]["status"], "mixed")
        w(self.root, "manifest.json", {"diagVersion": "9.4.4"})
        w(self.root, "version.json", {"version": {"number": "9.6.0", "build_flavor": "serverless"}})
        self.assertEqual(self.result()[0].scope["versions"]["status"], "serverless")
        w(self.root, "version.json", {"version": {"number": "9.6.0"}})
        nodes = self.read("nodes.json")
        nodes["_nodes"] = {"failed": 1, "total": 4}
        w(self.root, "nodes.json", nodes)
        self.assertFalse(self.result()[0].ctx.es96)
        del nodes["_nodes"]
        del next(iter(nodes["nodes"].values()))["version"]
        w(self.root, "nodes.json", nodes)
        self.assertEqual(self.result()[0].scope["versions"]["missing_node_versions"], 1)
        self.assertFalse(self.result()[0].ctx.es96)

    def test_index_creation(self):
        b = Bundle("9.6.0")
        mappings = {}
        for name, created in (("old", "8500000"), ("modern", "9050000"), ("missing", None), ("invalid", "bogus")):
            b.index(name, GB, M)
            if created:
                b.settings[name]["settings"]["index"]["version"] = {"created": created}
            fields = {"field%d" % i: {"type": "nested"} for i in range(50)}
            fields["v"] = {"type": "dense_vector", "dims": 768}
            mappings[name] = {"mappings": {"properties": fields}}
        b.write(self.root)
        w(self.root, "mapping.json", mappings)
        r, fs = self.result()
        for key in ("MAP-006", "VEC-005"):
            self.assertEqual([row[0] for row in fs[key].evidence["rows"]], ["old"])
        self.assertEqual(r.scope["uncertain_defaults"], 4)

    def test_pek_patch_boundary(self):
        for version, warning in (("9.4.4", False), ("9.5.0", True), ("9.5.8", True), ("9.5.9", False),
                                 ("9.6.0", True), ("9.6.1", False)):
            Bundle(version).write(self.root)
            w(self.root, "logs/server.log", "cannot wrap PEK for disk\n")
            f = self.result()[1]["LOG-001"]
            self.assertEqual(f.severity == "WARNING", warning)
            self.assertEqual(any("/known-issues" in u for _, u in f.refs), warning)

    def test_comparison(self):
        with tempfile.TemporaryDirectory() as base:
            Bundle("9.5.0").write(base)
            w(base, "manifest.json", {"collectionDate": "2026-09-01T00:00:00Z"})
            Bundle("9.6.0").write(self.root)
            w(self.root, "cluster_health.json", {"status": "red", "cluster_name": "c1"})
            r, fs = self.result(baseline=base)
            self.assertTrue(r.scope["comparison_withheld"])
            self.assertNotIn("DIF-012", fs)
            self.assertIn("DIF-001", fs)

    def test_output_and_masking(self):
        for lang in ("en", "ko"):
            set_lang(lang)
            for version in ("8.0.1", "8.19.0", "9.6.0"):
                b = Bundle(version)
                b.index("reference", GB, M)
                b.write(self.root)
                w(self.root, "cluster_health.json", {"cluster_name": "ExampleCluster", "status": "red"})
                r, fs = self.result()
                outputs = (text.console(r), text.markdown(r), html.render(r), json.dumps(r.to_dict()))
                summary = handoff.render(r, Masker(r.ctx, level="strict"), "strict", "test")
                self.assertNotIn("ExampleCluster", summary)
                for f in fs.values():
                    for _, url in f.refs:
                        self.assertTrue(all(url in output for output in outputs), (f.id, url))
                        if f.severity != "OK":
                            self.assertIn(url, summary)


if __name__ == "__main__":
    unittest.main(testRunner=unittest.TextTestRunner(stream=sys.stdout))
