"""Offline failure paths. No vendor inputs or physical device are required."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/prepare-imx91s-bsp.py"
SPEC = importlib.util.spec_from_file_location("prepare_bsp", SCRIPT)
bsp = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bsp)


class PrepareBspTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.archive = self.root / "input.zip"
        self.target = self.root / "artifacts/from-codespace"
        for p in (patch.object(bsp, "ROOT", self.root),
                  patch.object(bsp.shutil, "which", return_value="/unused")):
            p.start()
            self.addCleanup(p.stop)

    def test_existing_bundle_is_preserved(self):
        self.target.mkdir(parents=True)
        marker = self.target / "artifact.json"
        marker.write_bytes(b"existing")
        with self.assertRaisesRegex(ValueError, "fresh checkout"):
            bsp.prepare(self.archive)
        self.assertEqual(marker.read_bytes(), b"existing")

    def test_unknown_release_is_rejected_before_staging(self):
        self.archive.write_bytes(b"wrong release")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            bsp.prepare(self.archive)
        self.assertFalse(self.target.parent.exists())

    def test_incomplete_archive_does_not_publish_partial_inputs(self):
        with zipfile.ZipFile(self.archive, "w") as z:
            z.writestr(f"{bsp.RELEASE}/{bsp.BOOT}sd.bin-flash_singleboot", b"test")
        digest = bsp.hashlib.sha256(self.archive.read_bytes()).hexdigest()
        with patch.object(bsp, "SHA256", digest), self.assertRaises(KeyError):
            bsp.prepare(self.archive)
        self.assertEqual(list(self.target.parent.iterdir()), [])
