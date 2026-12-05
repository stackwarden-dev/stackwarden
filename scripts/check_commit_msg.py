from __future__ import annotations

import re
import sys
from collections.abc import Sequence
from pathlib import Path

MAX_SUBJECT_LENGTH = 72
TYPES = ("build", "chore", "ci", "docs", "feat", "fix", "perf", "refactor", "style", "test")
SUBJECT = re.compile(rf"({'|'.join(TYPES)})(\([a-z0-9-]+\))?!?: \S.*")
EXEMPT_PREFIXES = ("Merge ", "Revert ")
PERSON_TRAILER = re.compile(r"[A-Za-z]+(-[A-Za-z]+)*-by: \S")
TOOL_ATTRIBUTION = (
    re.compile(r"^\W*generated (with|by)\b", re.IGNORECASE),
    re.compile(r"^assisted-by:", re.IGNORECASE),
    re.compile(r"^co-authored-by:.*<noreply@", re.IGNORECASE),
)


def find_problems(message: str) -> list[str]:
    lines = [line for line in message.splitlines() if not line.startswith("#")]
    subject = lines[0].strip() if lines else ""
    if subject.startswith(EXEMPT_PREFIXES):
        return []
    return [
        *_subject_problems(subject),
        *_layout_problems(lines),
        *_character_problems(lines),
        *_attribution_problems(lines[1:]),
    ]


def _subject_problems(subject: str) -> list[str]:
    problems = []
    if not SUBJECT.fullmatch(subject):
        problems.append(f"subject must look like `type(scope): summary`; types: {', '.join(TYPES)}")
    if len(subject) > MAX_SUBJECT_LENGTH:
        problems.append(f"subject is longer than {MAX_SUBJECT_LENGTH} characters")
    if subject.endswith("."):
        problems.append("subject must not end with a period")
    return problems


def _layout_problems(lines: Sequence[str]) -> list[str]:
    if len(lines) > 1 and lines[1].strip():
        return ["leave a blank line between the subject and the body"]
    return []


def _character_problems(lines: Sequence[str]) -> list[str]:
    prose = [line for line in lines if not PERSON_TRAILER.match(line)]
    if all(line.isascii() for line in prose):
        return []
    return ["use plain ASCII outside of name trailers: no emojis or decorative characters"]


def _attribution_problems(body: Sequence[str]) -> list[str]:
    credited = any(pattern.match(line) for line in body for pattern in TOOL_ATTRIBUTION)
    return ["remove tool attribution: the author of record is a person"] if credited else []


def main(argv: Sequence[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: check_commit_msg.py <commit-message-file>", file=sys.stderr)
        return 2
    problems = find_problems(Path(args[0]).read_text(encoding="utf-8"))
    for problem in problems:
        print(f"commit message: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
