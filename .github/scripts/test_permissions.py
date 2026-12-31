import tempfile
import unittest
from pathlib import Path

import yaml


DEFAULT = {
    "version": 1,
    "local": {"auto_commit": False, "auto_stage": False},
    "remote": {
        "pull": {"enabled": True, "fast_forward_only": True},
        "push": {"enabled": False, "issue_branch_only": True},
    },
    "linear": {"update_issue_status": True},
}


def load(path):
    if not path.exists():
        return DEFAULT
    value = yaml.safe_load(path.read_text())
    if not isinstance(value, dict) or value.get("version") != 1:
        raise ValueError("unsupported permissions version")
    for key in ("local", "remote", "linear"):
        if key in value and not isinstance(value[key], dict):
            raise ValueError(f"{key} must be a mapping")
    return value


class PermissionTests(unittest.TestCase):
    def test_missing_file_uses_safe_defaults(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(load(Path(directory) / "missing.yml"), DEFAULT)

    def test_project_settings_are_independent(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "permissions.yml"
            path.write_text("version: 1\nlocal:\n  auto_commit: true\n")
            value = load(path)
            self.assertTrue(value["local"]["auto_commit"])

    def test_invalid_version_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "permissions.yml"
            path.write_text("version: 2\n")
            with self.assertRaises(ValueError):
                load(path)

    def test_complete_permission_sections_are_supported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "permissions.yml"
            path.write_text(
                "version: 1\n"
                "git:\n  reset: false\n"
                "remote:\n  push:\n    enabled: true\n"
                "pull_request:\n  create: true\n"
                "linear:\n  read: true\n"
                "verification:\n  run: true\n"
            )
            value = load(path)
            self.assertFalse(value["git"]["reset"])
            self.assertTrue(value["remote"]["push"]["enabled"])
            self.assertTrue(value["pull_request"]["create"])


if __name__ == "__main__":
    unittest.main()
