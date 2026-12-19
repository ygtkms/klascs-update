import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import make_manifest as mm  # noqa: E402
import verify_manifest as vm  # noqa: E402


class MakeManifestTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for name, data in {"cs.exe": b"exe", "cstrike/B.dll": b"b", "cstrike/a.dll": b"a"}.items():
            p = self.root / "files" / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)

    def tearDown(self):
        self.tmp.cleanup()

    def manifest(self):
        return json.loads((self.root / "manifest.json").read_text(encoding="utf-8"))

    def test_new_release_passes_verify(self):
        self.assertEqual(mm.main(["1.0.16", str(self.root)]), 0)
        self.assertEqual(vm.check(self.root), [])
        self.assertEqual((self.root / "version.txt").read_text(), "1.0.16\n")

    def test_entries_sorted_case_insensitively(self):
        mm.main(["1.0.1", str(self.root)])
        names = [e["filename"] for e in self.manifest()["files"]]
        self.assertEqual(names, ["cs.exe", "cstrike/a.dll", "cstrike/B.dll"])

    def test_keeps_hostname_and_version_with_same_version(self):
        (self.root / "manifest.json").write_text(
            "\ufeff" + json.dumps({"version": "2.3", "hostname": "https://example.org/x/", "files": []}),
            encoding="utf-8")
        mm.main(["--same-version", str(self.root)])
        m = self.manifest()
        self.assertEqual((m["version"], m["hostname"]), ("2.3", "https://example.org/x/"))
        self.assertEqual(len(m["files"]), 3)

    def test_changed_file_gets_new_hash(self):
        mm.main(["1.0.1", str(self.root)])
        (self.root / "files" / "cs.exe").write_bytes(b"new exe")
        self.assertTrue(vm.check(self.root))
        mm.main(["--same-version", str(self.root)])
        self.assertEqual(vm.check(self.root), [])

    def test_rejects_bad_version(self):
        with self.assertRaises(SystemExit):
            mm.main(["v1.2", str(self.root)])


if __name__ == "__main__":
    unittest.main()
