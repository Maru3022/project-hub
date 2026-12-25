#!/usr/bin/env python3
"""Dependency-free structural checks for the project-hub README."""

from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

README = Path("README.md")


def fail(message: str) -> None:
    print(f"README validation failed: {message}", file=sys.stderr)
    raise SystemExit(1)


if not README.is_file():
    fail("README.md is missing")

content = README.read_text(encoding="utf-8")
if not content.strip():
    fail("README.md is empty")
if not content.endswith("\n"):
    fail("README.md must end with a newline")

# Check fenced blocks using either backticks (U+0060) or tildes.
fence_char = None
fence_size = 0
for line in content.splitlines():
    match = re.match(r"^\s*(\x60{3,}|~{3,})(.*)$", line)
    if not match:
        continue
    marker, tail = match.groups()
    if fence_char is None:
        fence_char = marker[0]
        fence_size = len(marker)
    elif marker[0] == fence_char and len(marker) >= fence_size and not tail.strip():
        fence_char = None
        fence_size = 0
if fence_char is not None:
    fail("unclosed fenced code block")

# Ensure <details> sections are properly nested.
details_stack = []
for match in re.finditer(r"</?details\b[^>]*>", content, flags=re.IGNORECASE):
    if match.group(0).lower().startswith("</"):
        if not details_stack:
            fail("closing </details> has no matching opening tag")
        details_stack.pop()
    else:
        details_stack.append(match.start())
if details_stack:
    fail("one or more <details> sections are not closed")

# Validate relative Markdown links and embedded images.
checked_links = 0
for match in re.finditer(r"!?(?:\[[^\]]*\])\(([^)]+)\)", content):
    destination = match.group(1).strip()
    if not destination:
        fail("empty Markdown link destination")
    destination = destination.split(maxsplit=1)[0].strip("<>")
    if destination.startswith("#"):
        continue
    parsed = urlsplit(destination)
    if parsed.scheme or parsed.netloc:
        continue
    relative_path = unquote(parsed.path)
    if not relative_path:
        continue
    target = (Path(".") / relative_path).resolve()
    if not target.exists():
        fail(f"broken relative link: {destination}")
    checked_links += 1

if len(re.findall(r"^\s*\x60{3,}mermaid\s*$", content, flags=re.MULTILINE | re.IGNORECASE)) < 1:
    fail("at least one Mermaid diagram is expected")

headings = re.findall(r"^#{1,3}\s+\S", content, flags=re.MULTILINE)
if len(headings) < 5:
    fail("README is missing its main documentation sections")

print(
    "README validation passed: "
    f"{len(headings)} headings, {checked_links} relative links, "
    "balanced code fences/details, Mermaid diagram present."
)
