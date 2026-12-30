import hashlib
import pathlib
import subprocess
import tempfile
import unittest
from kaizen.check import check


class CombinedGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = pathlib.Path(self.temp.name)
        self.git("init", "--object-format=sha256", "-q")
        self.git("config", "user.name", "Gate Test")
        self.git("config", "user.email", "gate@example.invalid")
        (self.repo / "evidence.txt").write_bytes(b"ok\n")
        self.git("add", "evidence.txt")
        self.git("commit", "-qm", "seed")
        sha = self.git("rev-parse", "HEAD")
        branch = self.git("symbolic-ref", "--short", "HEAD")
        self.report = {
            "scope": "unit", "authorization": True, "base_sha": sha,
            "head_sha": sha, "branch": branch, "tests": {"status": "passed"},
            "regression": {"status": "passed"}, "rollback": "git revert",
            "evidence": [{"path": "evidence.txt", "sha256": hashlib.sha256(b"ok\n").hexdigest()}]
        }

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True).strip()

    def test_complete_gate_passes(self):
        self.assertEqual(check(self.report, self.repo), [])

    def test_fabricated_authorization_blocks(self):
        self.report["authorization"] = False
        self.assertIn("policy:authorization:not-approved", check(self.report, self.repo))

    def test_fabricated_hash_blocks(self):
        self.report["evidence"][0]["sha256"] = "0" * 64
        self.assertIn("integrity:evidence:0:hash-or-commit-mismatch", check(self.report, self.repo))

    def test_both_categories_reported(self):
        self.report["authorization"] = False
        self.report["head_sha"] = "0" * 64
        errors = check(self.report, self.repo)
        self.assertIn("policy:authorization:not-approved", errors)
        self.assertIn("integrity:git:head-mismatch", errors)


if __name__ == "__main__":
    unittest.main()
