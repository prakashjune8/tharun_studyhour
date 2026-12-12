"""
Git Pre-Commit API Key Safety Valve.
Scans all staged files before any commit and BLOCKS the commit if an API key,
token, private key, or secret config file is detected.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

FORBIDDEN_FILENAMES = {
    ".env",
    "exam_config.json",
    "secrets.json",
    "secrets.dpapi",
    "api_key.json",
    "credentials.json",
}

SECRET_PATTERNS = [
    ("Google / Gemini API Key", re.compile(r"AIza[0-9A-Za-z_\-]{20,}")),
    ("OpenAI / Anthropic Secret Key", re.compile(r"sk-[A-Za-z0-9_\-]{20,}")),
    ("GitHub Personal Access Token", re.compile(r"(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}")),
    ("AWS Access Key ID", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("Private Key Block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("Hardcoded JSON api_key", re.compile(r'"(?:api_key|gemini_api_key)"\s*:\s*"(?![\s"]*$)[^"]{12,}"')),
]

TEXT_EXTS = {".py", ".json", ".txt", ".md", ".bat", ".ps1", ".env", ".cfg", ".ini", ".js", ".ts", ".html", ".css", ".yml", ".yaml", ".toml"}


def get_staged_files() -> list[str]:
    res = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        return []
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def main() -> int:
    staged = get_staged_files()
    violations: list[str] = []

    for rel in staged:
        p = Path(rel)
        name_l = p.name.lower()

        if name_l in FORBIDDEN_FILENAMES or name_l.endswith(".dpapi") or name_l.endswith(".pem") or name_l.endswith(".key"):
            violations.append(f"  [BLOCKED FILE] {rel} — secret/config files must never be committed to Git.")
            continue

        if p.suffix.lower() not in TEXT_EXTS and name_l != ".env":
            continue

        # Read staged blob directly from git index so working-tree edits can't fool the check
        blob = subprocess.run(["git", "show", f":{rel}"], capture_output=True, text=True, errors="ignore", check=False)
        content = blob.stdout or ""
        if not content:
            continue

        for label, pat in SECRET_PATTERNS:
            for match in pat.finditer(content):
                raw = match.group(0)
                masked = raw[:6] + "..." + raw[-4:] if len(raw) > 12 else "[REDACTED]"
                violations.append(f"  [SECRET DETECTED] {rel} -> {label} ({masked})")

    if violations:
        print("\n" + "=" * 74)
        print("  API KEY SAFETY VALVE TRIGGERED — GIT COMMIT BLOCKED!")
        print("=" * 74)
        for v in violations:
            print(v)
        print("-" * 74)
        print("  How to fix:")
        print("    1. Remove the secret from the file (store API keys in the encrypted")
        print("       local DPAPI vault via the app UI, never inside the repo).")
        print("    2. Unstage the file: git reset HEAD <file>")
        print("=" * 74 + "\n")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
