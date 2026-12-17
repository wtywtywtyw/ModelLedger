"""Tests only use synthetic files in a temporary directory."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import app


class CatalogTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        folder = self.root / "database"
        ctx = patch.multiple(app, home=folder, database=folder / "test.sqlite")
        ctx.start()
        self.addCleanup(ctx.stop)
        self.db = app.connect()
        self.addCleanup(self.db.close)

    def test_versions(self):
        self.assertEqual(app.view(self.db)["models"], [])
        path = self.root / "synthetic.step"
        path.write_text("dummy")
        obj = {"path": str(path)}
        first = app.change(self.db, "link", obj)
        self.assertTrue(app.change(self.db, "link", obj)["exists"])
        app.change(self.db, "verify", first)
        path.write_text("revised")
        with self.assertRaises(ValueError):
            app.change(self.db, "verify", first)
        new = app.change(self.db, "link", obj)
        self.assertNotEqual(first, new)
        self.assertEqual(len(app.view(self.db)["history"]), 2)
        app.change(self.db, "note", dict(new, before={}, title="Example"))
        result = self.root / "result.txt"
        result.write_text("synthetic")
        app.change(self.db, "register", dict(new, kind="SIM", date="2000-01-01",
                   title="test", extra="", purpose="unit test", result="ok", path=str(result)))
        self.assertEqual(app.view(self.db)["runs"][0]["model"], new["key"])

    def test_materials(self):
        def call(action, **kwargs):
            return app.change(self.db, action, kwargs)
        call("software", name="Example", extensions=".demo")
        path = self.root / "sample.demo"
        path.write_text("model")
        model = call("link", path=str(path))["key"]
        doc = self.root / "example.doc"
        doc.write_text("first")
        runs = [call("register", key=model, date="2000-01-01", title="test", extra="",
                     purpose="test", result="", kind="ANA", path=str(doc))["run"] for _ in range(2)]
        call("asset", model=model, runs=runs, path=str(doc), pending=True)
        doc.write_text("second")
        call("asset", model=model, runs=[], path=str(doc))
        first, second = app.view(self.db)["assets"]
        self.assertNotEqual(first["sha256"], second["sha256"])
        call("verify", key=first["key"])
        self.assertEqual(first["runs"], runs)
        with self.assertRaises(ValueError):
            call("asset", model="", runs=runs, path=str(doc))

    def test_companions(self):
        path = self.root / "sample.jproj"
        path.write_text("placeholder")
        with self.assertRaises(ValueError):
            app.fingerprint(path)
        folder = path.with_suffix(".jfiles")
        folder.mkdir()
        part = folder / "example"
        part.write_text("A")
        before = app.fingerprint(path)
        part.write_text("B")
        self.assertNotEqual(before, app.fingerprint(path))
