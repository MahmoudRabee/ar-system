"""Build contract. Only mutate disposable copies of the approved bytes."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class SourceTest(unittest.TestCase):
    def test_changed_reference_rejected_before_build(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            original = next(Path("App1-Sensory-Assessment").glob("*v9.1.0.html"))
            copy = base / "fixture.html"
            copy.write_bytes(original.read_bytes() + b"\n")
            # Isolate any output even when running against an unguarded builder.
            import shutil
            shutil.copytree("App2/source", base / "source", ignore=shutil.ignore_patterns("dist*"))
            for channel in ("trial", "release"):
                with self.subTest(channel=channel):
                    run = subprocess.run([sys.executable, "-O", str(base/"source/build.py")],
                                         env=dict(os.environ, AR_CHANNEL=channel, AR_APP1=str(copy)),
                                         capture_output=True)
                    self.assertNotEqual(run.returncode, 0)
                    self.assertIn(b"APP1_SHA256_MISMATCH", run.stderr)
                    self.assertFalse(list((base/"source").glob("dist*/*.html")))


if __name__ == "__main__":
    unittest.main()
