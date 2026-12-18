"""Offline verification tests; edits are made only to temporary fixture copies."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tools.verify_post04 import ROOT, verify


class Post04VerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.reference = self.root / "read.bin"
        self.evidence = self.root / "evidence"
        shutil.copyfile(ROOT / "evidence/experiment-3d/verified/read.bin", self.reference)
        shutil.copytree(ROOT / "evidence/experiment-3f", self.evidence)

    def edit_capture(self, name, transform):
        path = self.evidence / name
        raw = path.read_bytes()
        encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
        text = raw.decode(encoding)
        path.write_text(transform(text), encoding="utf-8")

    def test_recorded_evidence_matches(self):
        self.assertTrue(verify(self.reference, self.evidence)["pass"])

    def test_wrong_reference_rejected(self):
        b = bytearray(self.reference.read_bytes())
        b[0] ^= 1
        self.reference.write_bytes(b)
        with self.assertRaisesRegex(ValueError, "baseline mismatch"):
            verify(self.reference, self.evidence)

    def test_missing_recovery_footer_rejected(self):
        self.edit_capture("final-recovery.txt", lambda s: s.replace("REC_END", ""))
        with self.assertRaisesRegex(ValueError, "recovery framing"):
            verify(self.reference, self.evidence)

    def test_recovered_record_changed_rejected(self):
        def change(s):
            ls = s.strip().splitlines()
            report = json.loads(ls[1].split(" ", 1)[1])
            report["records"][0]["payload"]["temperature_c"] = 17.0
            ls[1] = "REC_RESULT " + json.dumps(report)
            return "\n".join(ls)
        self.edit_capture("post-interruption-recovery-01.txt", change)
        with self.assertRaisesRegex(ValueError, "capture mismatch"):
            verify(self.reference, self.evidence)

    def test_invented_commit_rejected(self):
        self.edit_capture("power-interruption-01.txt",
                          lambda s: s.replace("WORK_ATTEMPT", "WORK_COMMIT", 1))
        with self.assertRaisesRegex(ValueError, "workload event mismatch"):
            verify(self.reference, self.evidence)
