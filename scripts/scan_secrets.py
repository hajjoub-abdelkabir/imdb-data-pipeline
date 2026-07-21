#!/usr/bin/env python3
"""Scan the current working tree for likely committed secrets without printing values."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELF = Path(__file__).resolve()
SKIP_DIRECTORIES = {".git", ".venv", "venv", "__pycache__", "node_modules", "chroma_db"}
TEXT_SUFFIXES = {
    ".cfg",
    ".conf",
    ".env",
    ".html",
    ".ini",
    ".ipynb",
    ".js",
    ".json",
    ".md",
    ".properties",
    ".ps1",
    ".py",
    ".sh",
    ".toml",
    ".ts",
    ".tsx",
    ".txt",
    ".yaml",
    ".yml",
}
TEXT_NAMES = {".gitignore", "Dockerfile"}
PLACEHOLDER_MARKERS = (
    "replace_",
    "replace-",
    "replaceuser",
    "replacepassword",
    "example",
    "placeholder",
    "os.getenv",
    "require_env",
    "process.env",
    "${",
    "secrets.",
)
PATTERNS = (
    (
        "credential-bearing URL",
        re.compile(r"://[^\s/:]+:[^@\s]+@"),
    ),
    (
        "high-entropy credential assignment",
        re.compile(
            r"(?i)(?:api[_-]?key|access[_-]?token|client[_-]?secret|secret[_-]?key)"
            r"\s*[:=]\s*[\"']?[A-Za-z0-9_\-]{20,}"
        ),
    ),
    (
        "password literal",
        re.compile(r"(?i)password\s*[:=]\s*[\"'][^\"']{4,}"),
    ),
    (
        "known credential prefix",
        re.compile(r"(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,})"),
    ),
)


def should_scan(path: Path) -> bool:
    if path.resolve() == SELF:
        return False
    if any(part in SKIP_DIRECTORIES for part in path.parts):
        return False
    if path.name == ".env.example":
        return False
    return path.suffix.lower() in TEXT_SUFFIXES or path.name in TEXT_NAMES


def main() -> int:
    findings: list[tuple[str, int, str]] = []

    for path in ROOT.rglob("*"):
        if not path.is_file() or not should_scan(path):
            continue

        try:
            lines = path.read_text(encoding="utf-8-sig", errors="ignore").splitlines()
        except OSError:
            continue

        for line_number, line in enumerate(lines, start=1):
            lowered = line.lower()
            if any(marker in lowered for marker in PLACEHOLDER_MARKERS):
                continue

            for finding_type, pattern in PATTERNS:
                if pattern.search(line):
                    findings.append(
                        (path.relative_to(ROOT).as_posix(), line_number, finding_type)
                    )

    if findings:
        for file_name, line_number, finding_type in findings:
            print(f"{finding_type}: {file_name}:{line_number}")
        print(f"Secret scan failed with {len(findings)} potential finding(s).")
        return 1

    print("Secret scan passed: no credential literals detected in current files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
