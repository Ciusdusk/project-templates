import json
import os
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sync = runpy.run_path(str(Path(__file__).with_name("sync-template.py")))
git = sync["git"]
plan = sync["plan"]


class SyncTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(temp.name)
        git("init", "-q", "-b", "main")
        git("config", "user.name", "Test")
        git("config", "user.email", "test@example.org")
        Path("shared").write_text("old")
        Path("private").write_text("local")
        git("add", "shared", "private")
        git("commit", "-qm", "base")
        self.base = git("rev-parse", "HEAD")
        git("clone", "-q", "--bare", ".", "target")
        Path("shared").write_text("new")
        git("commit", "-qam", "source")
        self.source = git("rev-parse", "HEAD")
        self.target = {"files": ["shared"]}

    def test_bootstrap_and_repeat(self):
        with self.assertRaises(ValueError):
            plan("target", None, self.source, self.target)
        base = sync["baseline"]("target", self.source, self.base)
        changes = plan("target", base, self.source, self.target)
        tree = sync["build_tree"]("target", changes)
        self.assertEqual(git("show", tree + ":private", cwd="target"), "local")
        msg = ("Sync: shared templates from Ciusdusk/project-templates@"
               + self.source[:12] + "\n\nSource-Commit: " + self.source)
        commit = git("-c", "user.name=bot", "-c", "user.email=bot@example.org",
                     "commit-tree", tree, "-p", "HEAD", "-m", msg, cwd="target")
        git("update-ref", "refs/heads/main", commit, cwd="target")
        base = sync["baseline"]("target", self.source)
        self.assertEqual(base, self.source)
        self.assertFalse(plan("target", base, self.source, self.target))

    def test_template_wins_only_conflicting_hunks(self):
        original = "old rule\ncontext\nmore context\n"
        Path("shared").write_text(original)
        git("commit", "-qam", "common version")
        base = git("rev-parse", "HEAD")
        Path("shared").write_text(original.replace("old", "local") + "project note\n")
        git("commit", "-qam", "local changes")
        git("push", "-q", "target", "HEAD:main")
        Path("shared").write_text(original.replace("old", "template"))
        git("commit", "-qam", "upstream")
        changes = plan("target", base, "HEAD", self.target)
        tree = sync["build_tree"]("target", changes)
        self.assertEqual(git("show", tree + ":shared", cwd="target"),
                         "template rule\ncontext\nmore context\nproject note")
        self.assertFalse(plan("target", base, base, self.target))

    def test_missing_common_file_blocks_replacement(self):
        git("rm", "-q", "shared")
        git("commit", "-qm", "without shared")
        with self.assertRaises(ValueError):
            plan("target", "HEAD", self.source, self.target)

    def test_failed_missing_and_successful_checks(self):
        status = {"total_count": 0}
        check = dict(name="check", status="completed", conclusion="failure")
        checks = {"total_count": 1, "check_runs": [check]}
        with self.assertRaises(ValueError):
            sync["ready"](checks, status, ["check"])
        check["conclusion"] = "success"
        self.assertFalse(sync["ready"](checks, status, ["missing"]))
        self.assertTrue(sync["ready"](checks, status, ["check"]))

    def test_publish_and_recheck_identity(self):
        publish = sync["publish"]
        changes = plan("target", self.base, self.source, self.target)
        tree = sync["build_tree"]("target", changes)
        git("clone", "-q", "--bare", "target", "remote")
        git("remote", "set-url", "origin", str(Path("remote").resolve()), cwd="target")
        branch = sync["BRANCH"]
        pr = {"number": 1, "html_url": "test", "user": {"login": "app[bot]"},
              "base": {"ref": "main", "sha": self.base}, "draft": False,
              "mergeable_state": "clean", "state": "open"}
        merges = []

        def api(repo, endpoint, **fields):
            if endpoint.startswith("pulls?"):
                return [pr] if "head" in pr else []
            if endpoint == "pulls":
                pr["head"] = {"sha": git("rev-parse", branch, cwd="remote"),
                              "repo": {"full_name": repo}, "ref": branch}
            if endpoint.startswith("commits/"):
                return {"total_count": 0, "check_runs": []}
            return pr

        def command(*args, **kwargs):
            if args[0] == "gh":
                merges.append(args)
                return json.dumps({"merged": True, "sha": "result"})
            return sync["run"](*args, **kwargs)

        with patch.dict(os.environ, APP_SLUG="app"), patch("time.sleep"), \
                patch.dict(publish.__globals__, api=api, run=command):
            publish("repo", "target", "main", tree, self.source, [])
            self.assertIn("commit_title=Sync: shared templates from Ciusdusk/project-templates@"
                          + self.source[:12], merges[0])
            self.assertIn("sha=" + pr["head"]["sha"], merges[0])
            self.assertIn("commit_message=Source-Commit: " + self.source, merges[0])
            pr["user"]["login"] = "human"
            with self.assertRaisesRegex(ValueError, "identity"):
                publish("repo", "target", "main", tree, self.source, [])
            self.assertEqual(len(merges), 1)


if __name__ == "__main__":
    unittest.main()
