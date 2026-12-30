import hashlib
import pathlib
import subprocess
import tempfile
import unittest

from kaizen.evidence import verify_local


class LocalEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.repo = pathlib.Path(self.directory.name)
        self.git("init", "-q", "--object-format=sha256")
        self.git("config", "user.name", "Kaizen Test")
        self.git("config", "user.email", "kaizen@example.invalid")
        (self.repo / "evidence.txt").write_text("verified\n", encoding="utf-8")
        self.git("add", "evidence.txt")
        self.git("commit", "-qm", "baseline")
        self.head = self.git("rev-parse", "HEAD")
        self.branch = self.git("symbolic-ref", "--short", "HEAD")
        self.report = {
            "base_sha": self.head, "head_sha": self.head, "branch": self.branch,
            "evidence": [{"path": "evidence.txt", "sha256": hashlib.sha256(b"verified\n").hexdigest()}],
        }

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True).strip()

    def test_uses_sha256_git_objects(self):
        self.assertEqual(len(self.head), 64)
        self.assertEqual(self.git("rev-parse", "--show-object-format"), "sha256")

    def test_valid_committed_evidence(self):
        self.assertEqual(verify_local(self.report, self.repo), [])

    def test_modified_file_blocks(self):
        (self.repo / "evidence.txt").write_text("tampered\n", encoding="utf-8")
        self.assertTrue(verify_local(self.report, self.repo))

    def test_fake_head_blocks(self):
        self.report["head_sha"] = "0" * 40
        self.assertIn("git:head-mismatch", verify_local(self.report, self.repo))

    def test_untracked_file_blocks(self):
        (self.repo / "untracked.txt").write_text("untracked", encoding="utf-8")
        self.report["evidence"] = [{"path": "untracked.txt", "sha256": hashlib.sha256(b"untracked").hexdigest()}]
        self.assertIn("evidence:0:not-committed", verify_local(self.report, self.repo))

    def test_parent_traversal_blocks(self):
        self.report["evidence"][0]["path"] = "../escape.txt"
        self.assertIn("evidence:0:path-traversal", verify_local(self.report, self.repo))

    def test_critical_duplicate_blocks(self):
        self.report["evidence"].append(dict(self.report["evidence"][0]))
        self.assertIn("evidence:1:duplicate-path", verify_local(self.report, self.repo))


if __name__ == "__main__":
    unittest.main()
