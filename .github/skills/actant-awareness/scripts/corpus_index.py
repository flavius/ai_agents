#!/usr/bin/env python3
"""Generate a section-level index of markdown files in a corpus directory.

Identifies YAML frontmatter and heading lines as section boundaries.
Outputs one line per section: SEC### <relative-path> <title> <start> <end>
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def collect_md_files(corpus: Path) -> list[Path]:
    """Collect .md files sorted: root first (alpha), then subdirs (alpha)."""
    files = sorted(corpus.rglob("*.md"))
    root_files = sorted(f for f in files if f.parent == corpus)
    sub_files = sorted(f for f in files if f.parent != corpus)
    return root_files + sub_files


def identify_sections(lines: list[str]) -> list[tuple[str, int, int]]:
    """Return list of (title, start_line_1based, end_line_1based)."""
    sections: list[tuple[str, int]] = []  # (title, start_line_1based)

    i = 0
    # Check for YAML frontmatter
    if lines and lines[0].rstrip() == "---":
        for j in range(1, len(lines)):
            if lines[j].rstrip() == "---":
                sections.append(("YAML Frontmatter", 1))
                i = j + 1
                break

    # Scan for heading lines (skip fenced code blocks)
    heading_re = re.compile(r"^(#{1,6})\s+(.*)")
    fence_re = re.compile(r"^(`{3,}|~{3,})")
    in_fence = False
    fence_marker = ""
    while i < len(lines):
        fence_match = fence_re.match(lines[i])
        if fence_match:
            marker_char = fence_match.group(1)[0]
            marker_len = len(fence_match.group(1))
            if not in_fence:
                in_fence = True
                fence_marker = marker_char * marker_len
            elif lines[i].rstrip().startswith(fence_marker) and marker_char == fence_marker[0]:
                in_fence = False
                fence_marker = ""
            i += 1
            continue
        if not in_fence:
            m = heading_re.match(lines[i])
            if m:
                title = m.group(2).strip()
                sections.append((title, i + 1))  # 1-based
        i += 1

    if not sections:
        return []

    # Compute end lines: each section ends at the line before the next section starts (or EOF)
    result: list[tuple[str, int, int]] = []
    for idx, (title, start) in enumerate(sections):
        if idx + 1 < len(sections):
            end = sections[idx + 1][1] - 1
        else:
            end = len(lines)
        result.append((title, start, end))

    return result


def generate_index(corpus: Path) -> list[str]:
    """Generate index lines for all markdown files in the corpus."""
    files = collect_md_files(corpus)
    index_lines: list[str] = []
    sec_counter = 1

    for fpath in files:
        rel = fpath.relative_to(corpus)
        lines = fpath.read_text(encoding="utf-8").splitlines()
        sections = identify_sections(lines)

        for title, start, end in sections:
            sec_id = f"SEC{sec_counter:03d}"
            index_lines.append(f"{sec_id} {rel} {title} {start} {end}")
            sec_counter += 1

    return index_lines


def verify_index(index_lines: list[str], corpus: Path) -> list[str]:
    """Verify the index for correctness. Returns list of error messages."""
    errors: list[str] = []

    # Parse index lines
    entries: list[tuple[str, str, int, int]] = []
    for line in index_lines:
        parts = line.split()
        sec_id = parts[0]
        rel_path = parts[1]
        start = int(parts[-2])
        end = int(parts[-1])
        entries.append((sec_id, rel_path, start, end))

    # Check 1: Sequential SEC codes
    for i, (sec_id, _, _, _) in enumerate(entries):
        expected = f"SEC{i + 1:03d}"
        if sec_id != expected:
            errors.append(f"Sequential gap: expected {expected}, got {sec_id}")

    # Check 2: Line coverage per file
    from collections import defaultdict
    file_sections: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for sec_id, rel_path, start, end in entries:
        file_sections[rel_path].append((start, end))

    for rel_path, ranges in file_sections.items():
        fpath = corpus / rel_path
        if not fpath.exists():
            errors.append(f"{rel_path}: file not found")
            continue
        total_lines = len(fpath.read_text(encoding="utf-8").splitlines())
        ranges.sort()

        # First section must start at line 1
        if ranges[0][0] != 1:
            errors.append(f"{rel_path}: first section starts at {ranges[0][0]}, expected 1")

        # Last section must end at total_lines
        if ranges[-1][1] != total_lines:
            errors.append(f"{rel_path}: last section ends at {ranges[-1][1]}, expected {total_lines}")

        # Contiguous check
        for i in range(1, len(ranges)):
            if ranges[i][0] != ranges[i - 1][1] + 1:
                errors.append(
                    f"{rel_path}: gap between sections ending at {ranges[i - 1][1]} "
                    f"and starting at {ranges[i][0]}"
                )

    # Check 3: No empty/inverted sections
    for sec_id, rel_path, start, end in entries:
        if end < start:
            errors.append(f"{sec_id}: end ({end}) < start ({start})")

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate corpus section index")
    parser.add_argument("--corpus", type=Path, required=True, help="Corpus directory to scan")
    parser.add_argument("--output", type=Path, required=True, help="Output index file path")
    parser.add_argument("--verify-only", action="store_true", help="Verify existing index without regenerating")
    args = parser.parse_args()

    if args.verify_only:
        if not args.output.exists():
            print(f"ERROR: {args.output} does not exist", file=sys.stderr)
            sys.exit(1)
        index_lines = args.output.read_text(encoding="utf-8").strip().splitlines()
        errors = verify_index(index_lines, args.corpus)
        if errors:
            print(f"VERIFICATION FAILED: {len(errors)} errors")
            for e in errors:
                print(f"  ERROR: {e}")
            sys.exit(1)
        else:
            print(f"VERIFIED: {len(index_lines)} sections, all checks pass")
            sys.exit(0)

    index_lines = generate_index(args.corpus)

    # Write output
    args.output.write_text("\n".join(index_lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(index_lines)} sections to {args.output}")

    # Verify
    errors = verify_index(index_lines, args.corpus)
    if errors:
        print(f"\nVERIFICATION FAILED: {len(errors)} errors")
        for e in errors:
            print(f"  ERROR: {e}")
        sys.exit(1)
    else:
        print(f"VERIFIED: all checks pass")
        sys.exit(0)


if __name__ == "__main__":
    main()
