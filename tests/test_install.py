import pathlib
import subprocess
import tempfile
import unittest

from kaizen.install import POLICIES, bootstrap


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        self.target = self.root / "target"
        self.target.mkdir()
        subprocess.run(["git", "-C", str(self.target), "init", "-q", "--object-format=sha256"], check=True)
        self.source = pathlib.Path(__file__).resolve().parents[1]

    def test_dry_run_writes_nothing(self):
        result = bootstrap(self.target, source=self.source)
        self.assertEqual(result["status"], "DRY_RUN")
        self.assertFalse((self.target / "AGENTS.md").exists())
        self.assertFalse((self.target / ".kaizen").exists())

    def test_apply_installs_policies(self):
        result = bootstrap(self.target, apply=True, source=self.source)
        self.assertEqual(result["status"], "INSTALLED")
        self.assertTrue((self.target / "AGENTS.md").exists())
        for policy in POLICIES:
            self.assertEqual((self.target / ".kaizen" / policy).read_bytes(),
                             (self.source / policy).read_bytes())

    def test_existing_agents_md_blocks_all_writes(self):
        agents = self.target / "AGENTS.md"
        agents.write_text("Existing policy\n", encoding="utf-8")
        result = bootstrap(self.target, apply=True, source=self.source)
        self.assertEqual(result["status"], "BLOCK")
        self.assertEqual(agents.read_text(encoding="utf-8"), "Existing policy\n")
        self.assertFalse((self.target / ".kaizen").exists())

    def test_repeat_install_blocks(self):
        bootstrap(self.target, apply=True, source=self.source)
        result = bootstrap(self.target, apply=True, source=self.source)
        self.assertEqual(result["status"], "BLOCK")

    def test_non_git_directory_blocks(self):
        path = self.root / "not-git"
        path.mkdir()
        self.assertEqual(bootstrap(path, apply=True, source=self.source)["status"], "BLOCK")

    def test_target_same_source_blocks(self):
        self.assertEqual(bootstrap(self.source, apply=True, source=self.source)["status"], "BLOCK")

    def test_target_symlink_blocks(self):
        alias = self.root / "alias"
        alias.symlink_to(self.target, target_is_directory=True)
        result = bootstrap(alias, apply=True, source=self.source)
        self.assertEqual(result["status"], "BLOCK")
        self.assertFalse((self.target / "AGENTS.md").exists())

    def test_policy_dir_symlink_blocks(self):
        other = self.root / "other"
        other.mkdir()
        (self.target / ".kaizen").symlink_to(other, target_is_directory=True)
        self.assertEqual(bootstrap(self.target, apply=True, source=self.source)["status"], "BLOCK")
        self.assertEqual(list(other.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
