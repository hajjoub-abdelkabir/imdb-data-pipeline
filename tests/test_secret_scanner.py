"""Regression tests for the pinned Gitleaks configuration."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
GITLEAKS = os.environ.get("GITLEAKS_BIN") or shutil.which("gitleaks")


@unittest.skipUnless(GITLEAKS, "gitleaks must be available on PATH")
class GitleaksRegressionTests(unittest.TestCase):
    @staticmethod
    def _credential() -> str:
        # Construct the fixture at runtime so no credential-shaped literal is committed.
        alphabet = "a1B2c3D4e5F6g7H8i9J0kLmNoPqRsTuVwXyZ"
        return "ghp_" + alphabet[:36]

    def _scan(self, content: str, file_name: str = "fixture.env") -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory, file_name)
            fixture.write_text(content, encoding="utf-8")
            return subprocess.run(
                [
                    os.fspath(GITLEAKS),
                    "dir",
                    directory,
                    "--config",
                    os.fspath(REPOSITORY_ROOT / ".gitleaks.toml"),
                    "--redact=100",
                    "--no-banner",
                    "--verbose",
                ],
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
            )

    def test_detects_true_secret(self) -> None:
        result = self._scan(
            f"GITHUB_TOKEN={self._credential()}\n",
            file_name=".env.example",
        )
        self.assertNotEqual(result.returncode, 0)

    def test_accepts_safe_placeholder_in_env_example(self) -> None:
        result = self._scan(
            "GROQ_API_KEY=replace_with_your_groq_api_key\n",
            file_name=".env.example",
        )
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_example_comment_does_not_bypass_detection(self) -> None:
        result = self._scan(
            f"GITHUB_TOKEN={self._credential()}  # example only\n"
        )
        self.assertNotEqual(result.returncode, 0)

    def test_output_redacts_secret_value(self) -> None:
        credential = self._credential()
        result = self._scan(f"GITHUB_TOKEN={credential}\n")
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn(credential, result.stdout)


if __name__ == "__main__":
    unittest.main()
