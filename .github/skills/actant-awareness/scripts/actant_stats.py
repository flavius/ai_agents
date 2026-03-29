#!/usr/bin/env python3
"""Collect numerical statistics from ACTANT_MAP markdown files."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


class MarkdownTableParser:
    """Parse markdown table lines into list of dicts with uppercase column keys."""

    def __init__(self, raw_lines: list[str], start_line: int = 1) -> None:
        self._raw = raw_lines
        self._start_line = start_line
        self._headers: list[str] = []
        self._rows: list[dict[str, str]] = []
        self._row_lines: list[int] = []  # global line number per row
        self._parse()

    def _parse(self) -> None:
        # Find table lines with their global line numbers
        table_entries: list[tuple[int, str]] = []
        for offset, line in enumerate(self._raw):
            stripped = line.strip()
            if stripped.startswith("|"):
                table_entries.append((self._start_line + offset, stripped))

        if len(table_entries) < 2:
            return

        self._headers = [
            cell.strip().upper()
            for cell in table_entries[0][1].strip("|").split("|")
        ]

        for lineno, row_line in table_entries[2:]:  # skip header + separator
            cells = [cell.strip() for cell in row_line.strip("|").split("|")]
            row = {}
            for i, header in enumerate(self._headers):
                row[header] = cells[i] if i < len(cells) else ""
            self._rows.append(row)
            self._row_lines.append(lineno)

    @property
    def headers(self) -> list[str]:
        return list(self._headers)

    @property
    def rows(self) -> list[dict[str, str]]:
        return list(self._rows)

    @property
    def row_lines(self) -> list[int]:
        return list(self._row_lines)

    def __len__(self) -> int:
        return len(self._rows)


class ActantRegistryStats:
    """Accumulate statistics across multiple Actant Registry sections."""

    EXPECTED_HEADERS = [
        "CODE", "NAME", "TYPE", "FORCE",
        "OBSERVABILITY", "RELEVANCE", "DESCRIPTION",
    ]

    VALID_TYPE = {"Autonomous", "Reactive", "Passive-Constraining", "Passive-Affording"}
    VALID_FORCE = {"Driving", "Restraining", "Enabling"}
    VALID_OBSERVABILITY = {"Explicit", "Tacit", "Shadow", "Latent", "Absent"}
    VALID_RELEVANCE = {"Active", "Background", "Dormant"}

    def __init__(self) -> None:
        self._file_count = 0
        self._total_rows = 0
        self._type_counts: dict[str, int] = {}
        self._force_counts: dict[str, int] = {}
        self._observability_counts: dict[str, int] = {}
        self._relevance_counts: dict[str, int] = {}
        self._errors: list[str] = []
        self._rows_per_file: list[int] = []

    def accumulate(
        self,
        raw_lines: list[str],
        filename: str = "",
        section_start_line: int = 1,
    ) -> None:
        self._file_count += 1
        table = MarkdownTableParser(raw_lines, start_line=section_start_line)

        if table.headers and table.headers != self.EXPECTED_HEADERS:
            self._errors.append(
                f"{filename}: header mismatch — "
                f"got {table.headers}, "
                f"expected {self.EXPECTED_HEADERS}"
            )

        self._rows_per_file.append(len(table))
        self._total_rows += len(table)

        for row, lineno in zip(table.rows, table.row_lines):
            typ = row.get("TYPE", "").strip("* ")
            force = row.get("FORCE", "").strip("* ")
            obs = row.get("OBSERVABILITY", "").strip("* ")
            rel = row.get("RELEVANCE", "").strip("* ")

            if typ:
                self._type_counts[typ] = self._type_counts.get(typ, 0) + 1
                if typ not in self.VALID_TYPE:
                    self._errors.append(
                        f"{filename}:L{lineno}: invalid Type "
                        f"'{typ}' (expected: {sorted(self.VALID_TYPE)})"
                    )
            if force:
                self._force_counts[force] = self._force_counts.get(force, 0) + 1
                if force not in self.VALID_FORCE:
                    self._errors.append(
                        f"{filename}:L{lineno}: invalid Force "
                        f"'{force}' (expected: {sorted(self.VALID_FORCE)})"
                    )
            if obs:
                self._observability_counts[obs] = (
                    self._observability_counts.get(obs, 0) + 1
                )
                if obs not in self.VALID_OBSERVABILITY:
                    self._errors.append(
                        f"{filename}:L{lineno}: invalid Observability "
                        f"'{obs}' (expected: {sorted(self.VALID_OBSERVABILITY)})"
                    )
            if rel:
                self._relevance_counts[rel] = (
                    self._relevance_counts.get(rel, 0) + 1
                )
                if rel not in self.VALID_RELEVANCE:
                    self._errors.append(
                        f"{filename}:L{lineno}: invalid Relevance "
                        f"'{rel}' (expected: {sorted(self.VALID_RELEVANCE)})"
                    )

    def errors(self) -> list[str]:
        return list(self._errors)

    def print_summary(self) -> None:
        print("=" * 60)
        print("ACTANT REGISTRY STATISTICS")
        print("=" * 60)
        print(f"  Files accumulated: {self._file_count}")
        print(f"  Total actant rows: {self._total_rows}")
        if self._rows_per_file:
            avg = self._total_rows / self._file_count
            print(
                f"  Rows per file: "
                f"avg={avg:.1f}  "
                f"min={min(self._rows_per_file)}  "
                f"max={max(self._rows_per_file)}"
            )
        print()

        for label, counts in [
            ("Type", self._type_counts),
            ("Force", self._force_counts),
            ("Observability", self._observability_counts),
            ("Relevance", self._relevance_counts),
        ]:
            if counts:
                total = sum(counts.values())
                print(f"  {label} distribution ({total} values):")
                for k, v in sorted(counts.items(), key=lambda x: -x[1]):
                    pct = v / total * 100
                    print(f"    {k:<25} {v:>5}  ({pct:>5.1f}%)")
                print()

        if self._errors:
            print(f"  ERRORS ({len(self._errors)}):")
            for e in self._errors:
                print(f"    ! {e}")
            print()


class RelationshipsStats:
    """Accumulate statistics across multiple Relationships sections."""

    EXPECTED_HEADERS = ["FROM", "TO", "RELATIONSHIP", "DESCRIPTION"]
    VALID_RELATIONSHIP = {
        "depends-on", "constrains", "enables",
        "conflicts-with", "part-of", "uses",
    }

    def __init__(self) -> None:
        self._file_count = 0
        self._total_rows = 0
        self._rel_counts: dict[str, int] = {}
        self._errors: list[str] = []
        self._rows_per_file: list[int] = []
        self._codes_in_relationships: dict[str, set[str]] = {}

    def accumulate(
        self,
        raw_lines: list[str],
        filename: str = "",
        section_start_line: int = 1,
        registry_codes: set[str] | None = None,
    ) -> None:
        self._file_count += 1
        table = MarkdownTableParser(raw_lines, start_line=section_start_line)

        if table.headers and table.headers != self.EXPECTED_HEADERS:
            self._errors.append(
                f"{filename}: header mismatch — "
                f"got {table.headers}, "
                f"expected {self.EXPECTED_HEADERS}"
            )

        self._rows_per_file.append(len(table))
        self._total_rows += len(table)

        codes_seen: set[str] = set()
        for row, lineno in zip(table.rows, table.row_lines):
            from_code = row.get("FROM", "").strip()
            to_code = row.get("TO", "").strip()
            rel_type = row.get("RELATIONSHIP", "").strip()

            codes_seen.add(from_code)
            codes_seen.add(to_code)

            if rel_type:
                self._rel_counts[rel_type] = self._rel_counts.get(rel_type, 0) + 1
                if rel_type not in self.VALID_RELATIONSHIP:
                    self._errors.append(
                        f"{filename}:L{lineno}: invalid Relationship "
                        f"'{rel_type}' (expected: {sorted(self.VALID_RELATIONSHIP)})"
                    )

            if registry_codes is not None:
                if from_code and from_code not in registry_codes:
                    self._errors.append(
                        f"{filename}:L{lineno}: FROM code "
                        f"'{from_code}' not in Registry"
                    )
                if to_code and to_code not in registry_codes:
                    self._errors.append(
                        f"{filename}:L{lineno}: TO code "
                        f"'{to_code}' not in Registry"
                    )

        self._codes_in_relationships[filename] = codes_seen

        # Detect isolated actants (in registry but not in any relationship)
        if registry_codes is not None:
            isolated = registry_codes - codes_seen
            for code in sorted(isolated):
                self._errors.append(
                    f"{filename}: isolated actant {code} "
                    f"(in Registry but no Relationships)"
                )

    def errors(self) -> list[str]:
        return list(self._errors)

    def print_summary(self) -> None:
        print("=" * 60)
        print("RELATIONSHIPS STATISTICS")
        print("=" * 60)
        print(f"  Files accumulated: {self._file_count}")
        print(f"  Total relationship rows: {self._total_rows}")
        if self._rows_per_file:
            avg = self._total_rows / self._file_count
            print(
                f"  Rows per file: "
                f"avg={avg:.1f}  "
                f"min={min(self._rows_per_file)}  "
                f"max={max(self._rows_per_file)}"
            )
        print()

        if self._rel_counts:
            total = sum(self._rel_counts.values())
            print(f"  Relationship type distribution ({total} values):")
            for k, v in sorted(self._rel_counts.items(), key=lambda x: -x[1]):
                pct = v / total * 100
                print(f"    {k:<25} {v:>5}  ({pct:>5.1f}%)")
            print()

        if self._errors:
            print(f"  ERRORS ({len(self._errors)}):")
            for e in self._errors:
                print(f"    ! {e}")
            print()


def count_lines(filepath: Path) -> int:
    """Return total line count of a file."""
    with open(filepath, encoding="utf-8") as f:
        return sum(1 for _ in f)


def parse_sections(filepath: Path) -> list[dict]:
    """Extract markdown heading sections with line spans from a file."""
    total_lines = count_lines(filepath)
    all_lines: list[str] = []
    sections = []
    with open(filepath, encoding="utf-8") as f:
        for lineno, line in enumerate(f, start=1):
            all_lines.append(line)
            if re.match(r"^#{1,6}\s", line):
                level = len(line) - len(line.lstrip("#"))
                title = line.strip().lstrip("#").strip()
                sections.append({"line": lineno, "level": level, "title": title})
    ACT_PATTERN = re.compile(r"^\|\s*\**ACT\d+\**\s*\|")

    # Compute spans and non-empty line counts
    for i, s in enumerate(sections):
        if i + 1 < len(sections):
            s["end"] = sections[i + 1]["line"] - 1
        else:
            s["end"] = total_lines
        s["span"] = s["end"] - s["line"] + 1
        # Count non-empty lines (after stripping whitespace) in this section
        section_lines = all_lines[s["line"] - 1 : s["end"]]
        s["content_lines"] = sum(1 for ln in section_lines if ln.strip())
        s["raw_lines"] = section_lines
        # Count table rows with ACT### in first column
        s["act_rows"] = sum(
            1 for ln in section_lines if ACT_PATTERN.match(ln.strip())
        )
    return sections


def collect_stats(directory: Path) -> list[dict]:
    """Collect stats for all ACTANT_MAP*.md files in a directory."""
    results = []
    for filepath in sorted(directory.glob("ACTANT_MAP*.md")):
        sections = parse_sections(filepath)
        results.append({
            "file": filepath.name,
            "section_count": len(sections),
            "sections": sections,
        })
    return results


def build_histogram(results: list[dict]) -> dict:
    """Build a histogram of line spans per section position across all files."""
    max_sections = max(r["section_count"] for r in results) if results else 0
    buckets: dict[int, list[int]] = {i: [] for i in range(max_sections)}
    titles: dict[int, list[str]] = {i: [] for i in range(max_sections)}

    content_buckets: dict[int, list[int]] = {i: [] for i in range(max_sections)}
    act_buckets: dict[int, list[int]] = {i: [] for i in range(max_sections)}

    for r in results:
        for i, s in enumerate(r["sections"]):
            buckets[i].append(s["span"])
            content_buckets[i].append(s["content_lines"])
            act_buckets[i].append(s["act_rows"])
            titles[i].append(s["title"])

    return {
        "max_sections": max_sections,
        "buckets": buckets,
        "content_buckets": content_buckets,
        "act_buckets": act_buckets,
        "titles": titles,
    }


def print_stats(results: list[dict]) -> None:
    """Print collected statistics."""
    total_files = len(results)
    total_sections = sum(r["section_count"] for r in results)

    print(f"Files scanned: {total_files}")
    print(f"Total heading sections: {total_sections}")
    if total_files:
        print(f"Avg sections per file: {total_sections / total_files:.1f}")
    print()

    # Per-file detail
    for r in results:
        print(f"--- {r['file']} ({r['section_count']} sections) ---")
        for s in r["sections"]:
            indent = "  " * (s["level"] - 1)
            print(
                f"  L{s['line']:>4}-L{s['end']:>4}  "
                f"({s['span']:>3} raw, {s['content_lines']:>3} content, "
                f"{s['act_rows']:>2} ACT rows)  "
                f"{indent}{'#' * s['level']} {s['title']}"
            )
        print()

    # Histograms — separate tables per metric
    hist = build_histogram(results)

    def _title_label(pos: int) -> str:
        title_counts: dict[str, int] = {}
        for t in hist["titles"][pos]:
            title_counts[t] = title_counts.get(t, 0) + 1
        top_title = max(title_counts, key=title_counts.get)  # type: ignore[arg-type]
        pct = title_counts[top_title] / len(hist["titles"][pos]) * 100
        return f'"{top_title}" ({pct:.0f}%)'

    print("=" * 60)
    print("RAW LINE SPANS (by section position)")
    print("=" * 60)
    for pos in range(hist["max_sections"]):
        spans = hist["buckets"][pos]
        if not spans:
            continue
        avg = sum(spans) / len(spans)
        print(
            f"  Position {pos + 1:>2}  |  "
            f"files={len(spans):>3}  "
            f"avg={avg:>5.1f}  min={min(spans):>3}  max={max(spans):>3}  "
            f"| {_title_label(pos)}"
        )
    print()

    print("=" * 60)
    print("CONTENT LINES (non-empty, by section position)")
    print("=" * 60)
    for pos in range(hist["max_sections"]):
        cspans = hist["content_buckets"][pos]
        if not cspans:
            continue
        avg = sum(cspans) / len(cspans)
        print(
            f"  Position {pos + 1:>2}  |  "
            f"files={len(cspans):>3}  "
            f"avg={avg:>5.1f}  min={min(cspans):>3}  max={max(cspans):>3}  "
            f"| {_title_label(pos)}"
        )
    print()

    print("=" * 60)
    print("ACT ROWS (table rows with ACT### in first column)")
    print("=" * 60)
    for pos in range(hist["max_sections"]):
        aspans = hist["act_buckets"][pos]
        if not aspans:
            continue
        avg = sum(aspans) / len(aspans)
        total = sum(aspans)
        print(
            f"  Position {pos + 1:>2}  |  "
            f"files={len(aspans):>3}  "
            f"total={total:>5}  "
            f"avg={avg:>5.1f}  min={min(aspans):>3}  max={max(aspans):>3}  "
            f"| {_title_label(pos)}"
        )
    print()

    # Actant Registry deep stats
    registry_pos = 1  # 0-indexed: position 2 = Actant Registry
    registry_stats = ActantRegistryStats()
    for r in results:
        if len(r["sections"]) > registry_pos:
            s = r["sections"][registry_pos]
            registry_stats.accumulate(
                s["raw_lines"], r["file"], section_start_line=s["line"]
            )
    registry_stats.print_summary()

    # Relationships deep stats
    relationships_pos = 2  # 0-indexed: position 3 = Relationships
    rel_stats = RelationshipsStats()
    for r in results:
        if len(r["sections"]) > relationships_pos:
            s = r["sections"][relationships_pos]
            # Collect registry codes for cross-validation
            reg_codes: set[str] | None = None
            if len(r["sections"]) > registry_pos:
                reg_sec = r["sections"][registry_pos]
                reg_table = MarkdownTableParser(
                    reg_sec["raw_lines"], start_line=reg_sec["line"]
                )
                reg_codes = set()
                for row in reg_table.rows:
                    code = row.get("CODE", "").strip()
                    if code:
                        reg_codes.add(code)
            rel_stats.accumulate(
                s["raw_lines"], r["file"],
                section_start_line=s["line"],
                registry_codes=reg_codes,
            )
    rel_stats.print_summary()


def main() -> None:
    parser = argparse.ArgumentParser(description="ACTANT_MAP statistics collector")
    parser.add_argument(
        "--dir",
        required=True,
        type=Path,
        help="Directory containing ACTANT_MAP*.md files",
    )
    args = parser.parse_args()

    if not args.dir.is_dir():
        print(f"Error: {args.dir} is not a directory", file=sys.stderr)
        sys.exit(1)

    results = collect_stats(args.dir)
    if not results:
        print(f"No ACTANT_MAP*.md files found in {args.dir}", file=sys.stderr)
        sys.exit(1)

    print_stats(results)


if __name__ == "__main__":
    main()
