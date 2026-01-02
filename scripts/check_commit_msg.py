#!/usr/bin/env python3
"""Validate commit message follows conventional commits format."""

import re
import sys
from pathlib import Path


def main() -> int:
    """Check commit message format."""
    if len(sys.argv) < 2:
        return 0

    msg_file = Path(sys.argv[1])
    msg = msg_file.read_text(encoding="utf-8").strip()

    # Skip merge commits
    if msg.startswith("Merge"):
        return 0

    # Valid conventional commit types
    valid_types = [
        "feat",
        "fix",
        "docs",
        "style",
        "refactor",
        "perf",
        "test",
        "build",
        "ci",
        "chore",
        "revert",
    ]

    # Pattern: type(scope)?: description
    pattern = rf"^({'|'.join(valid_types)})(\(.+\))?!?:\s.+"

    first_line = msg.split("\n")[0]
    if re.match(pattern, first_line):
        return 0

    print("ERROR: Commit message must follow conventional commits format")
    print(f"  Valid types: {', '.join(valid_types)}")
    print("  Example: feat(api): add user endpoint")
    print(f"  Got: {first_line[:60]}...")
    return 1


if __name__ == "__main__":
    sys.exit(main())
