#!/usr/bin/env python3
"""Verify Docsify assets, relative Markdown links, and basic privacy hygiene."""

from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "README.md",
    "LICENSE",
    "index.html",
    "_sidebar.md",
    ".nojekyll",
]

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
CODE_BLOCK_RE = re.compile(r"```.*?```", re.DOTALL)

# Construct sensitive-pattern regexes cleanly to avoid self-matching literals.
PRIVACY_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("Real QQ email", re.compile(r"\b[0-9]{5,}@qq\.com\b", re.IGNORECASE)),
    ("Windows user absolute path", re.compile(r"[A-Za-z]:[\\/]Users[\\/][A-Za-z0-9._-]+")),
    ("GitHub classic/fine-grained token", re.compile(r"\b(" + "ghp_" + r"|" + "gho_" + r"|" + "github_pat_" + r")[A-Za-z0-9_]{20,}\b")),
    ("OpenAI/API secret key", re.compile(r"\b" + "sk-" + r"[A-Za-z0-9]{20,}\b")),
    ("Google API key", re.compile(r"\b" + "AIza" + r"[0-9A-Za-z_-]{20,}\b")),
    ("Private key block", re.compile(r"-----BEGIN [A-Z ]*" + "PRIVATE KEY" + r"-----")),
]


def check_required_files(errors: list[str]) -> None:
    for rel in REQUIRED_FILES:
        if not (ROOT / rel).exists():
            errors.append(f"Missing required file: {rel}")


def check_markdown_links(errors: list[str]) -> int:
    checked = 0
    for md_path in sorted(ROOT.rglob("*.md")):
        if ".git" in md_path.parts:
            continue
        raw_text = md_path.read_text(encoding="utf-8")
        text = CODE_BLOCK_RE.sub("", raw_text)
        for match in LINK_RE.finditer(text):
            target = match.group(1).strip().split()[0]
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target_no_frag = target.split("#", 1)[0].split("?", 1)[0]
            if not target_no_frag:
                continue
            if target_no_frag.startswith("/"):
                resolved = (ROOT / target_no_frag.lstrip("/")).resolve()
            else:
                resolved = (md_path.parent / target_no_frag).resolve()
            checked += 1
            if not resolved.exists():
                rel_md = md_path.relative_to(ROOT).as_posix()
                errors.append(f"Broken link in {rel_md}: {target}")
    return checked


def check_privacy(errors: list[str]) -> int:
    scanned = 0
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or ".git" in path.parts:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        scanned += 1
        rel = path.relative_to(ROOT).as_posix()
        for label, pattern in PRIVACY_RULES:
            if pattern.search(content):
                errors.append(f"Privacy check failed ({label}) in {rel}")
    return scanned


def main() -> int:
    errors: list[str] = []
    check_required_files(errors)
    checked_links = check_markdown_links(errors)
    scanned_files = check_privacy(errors)

    if errors:
        print("Verification failed:")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(f"OK: {len(REQUIRED_FILES)} required files present, {checked_links} local links verified, {scanned_files} text files passed privacy scan.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
