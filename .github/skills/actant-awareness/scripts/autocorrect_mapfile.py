#!/usr/bin/env python3
"""Autocorrect value errors in ACTANT_MAP markdown files."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# Import infrastructure from actant_stats
sys.path.insert(0, str(Path(__file__).parent))
from actant_stats import ActantRegistryStats, MarkdownTableParser, RelationshipsStats, parse_sections

logging.basicConfig(
    format="%(levelname)s: %(message)s",
    level=logging.INFO,
)
log = logging.getLogger(__name__)

# Corrections per registry column: wrong -> right
# TYPE column: casing fixes
ACTANT_REGISTRY_TYPE_CORRECTIONS: dict[str, str] = {
    "Passive-constraining": "Passive-Constraining",
    "Passive-affording": "Passive-Affording",
    "passive-constraining": "Passive-Constraining",
    "passive-affording": "Passive-Affording",
}

# FORCE column: Type→Force contamination fixes + lowercase variants
ACTANT_REGISTRY_FORCE_CORRECTIONS: dict[str, str] = {
    "Constraining": "Restraining",
    "constraining": "Restraining",
    "Constrains": "Restraining",
    "constrains": "Restraining",
    "Affording": "Enabling",
    "affording": "Enabling",
}

# Combined for application
ALL_CORRECTIONS: dict[str, str] = {
    **ACTANT_REGISTRY_TYPE_CORRECTIONS,
    **ACTANT_REGISTRY_FORCE_CORRECTIONS,
}

# RELATIONSHIP column: simple renames (direction unchanged)
RELATIONSHIP_RENAME_CORRECTIONS: dict[str, str] = {
    # Phase 1: obvious synonyms
    "enforces": "constrains",
    "controls": "constrains",
    "drives": "enables",
    # Phase 2: HIGH confidence
    "consumes": "uses",
    "delegates-to": "uses",
    "executes": "uses",
    "explores": "uses",
    "evaluates": "uses",
    "analyzes": "uses",
    "configures": "constrains",
    "enables-separation-of": "enables",
    # Phase 2: MEDIUM confidence
    "produces": "enables",
    "triggers": "enables",
    "provides": "enables",
    "creates": "enables",
    "spawns": "enables",
    "initiates": "enables",
    "identifies": "uses",
    "modifies": "constrains",
    "defines": "constrains",
    "manages": "constrains",
}

# RELATIONSHIP column: passive inversions (swap From<->To + rename)
RELATIONSHIP_INVERT_CORRECTIONS: dict[str, str] = {
    "constrained-by": "constrains",
    "enabled-by": "enables",
    "contains": "part-of",
    "includes": "part-of",
}


def autocorrect_file(filepath: Path) -> tuple[int, int]:
    """Fix column-specific value errors in a single ACTANT_MAP file.

    Returns (corrected_count, uncorrectable_count).
    """
    with open(filepath, encoding="utf-8") as f:
        lines = f.readlines()

    corrected = 0
    uncorrectable = 0
    modified = False

    # Find the registry table header to identify column positions
    type_col = -1
    force_col = -1
    in_registry = False

    for i, line in enumerate(lines):
        stripped = line.strip()

        # Detect registry section by heading
        if stripped.startswith("## Actant Registry"):
            in_registry = True
            continue
        if stripped.startswith("## ") and in_registry:
            in_registry = False
            type_col = -1
            force_col = -1
            continue

        if not in_registry or not stripped.startswith("|"):
            continue

        cells = [c.strip() for c in stripped.strip("|").split("|")]

        # Detect header row to find column indices
        if any(c.upper() == "TYPE" for c in cells):
            for idx, c in enumerate(cells):
                upper = c.upper()
                if upper == "TYPE":
                    type_col = idx
                elif upper == "FORCE":
                    force_col = idx
            continue

        # Skip separator row
        if all(c.strip().startswith("-") for c in cells if c.strip()):
            continue

        # Apply column-specific corrections
        original = line
        new_cells = list(cells)

        if type_col >= 0 and type_col < len(new_cells):
            val = new_cells[type_col].strip()
            for wrong, right in ACTANT_REGISTRY_TYPE_CORRECTIONS.items():
                if val == wrong:
                    new_cells[type_col] = new_cells[type_col].replace(wrong, right)
                    corrected += 1
                    lineno = i + 1
                    log.info(
                        "%s:L%d: TYPE corrected '%s' -> '%s'",
                        filepath.name, lineno, wrong, right,
                    )

        if force_col >= 0 and force_col < len(new_cells):
            val = new_cells[force_col].strip()
            for wrong, right in ACTANT_REGISTRY_FORCE_CORRECTIONS.items():
                if val == wrong:
                    new_cells[force_col] = new_cells[force_col].replace(wrong, right)
                    corrected += 1
                    lineno = i + 1
                    log.info(
                        "%s:L%d: FORCE corrected '%s' -> '%s'",
                        filepath.name, lineno, wrong, right,
                    )

        # Reconstruct line if any cell changed
        if new_cells != cells:
            lines[i] = "| " + " | ".join(new_cells) + " |\n"
            modified = True

    if modified:
        with open(filepath, "w", encoding="utf-8") as f:
            f.writelines(lines)

    return corrected, uncorrectable


def autocorrect_relationships(filepath: Path) -> tuple[int, int]:
    """Fix relationship type errors in the Relationships section.

    Handles two correction types:
    - Rename-only: change the relationship type, keep From/To as-is.
    - Invert: swap From<->To and change the relationship type.

    Returns (corrected_count, uncorrectable_count).
    """
    with open(filepath, encoding="utf-8") as f:
        lines = f.readlines()

    corrected = 0
    in_relationships = False
    from_col = -1
    to_col = -1
    rel_col = -1
    modified = False

    for i, line in enumerate(lines):
        stripped = line.strip()

        if stripped.startswith("## Relationships"):
            in_relationships = True
            from_col = to_col = rel_col = -1
            continue
        if stripped.startswith("## ") and in_relationships:
            in_relationships = False
            continue

        if not in_relationships or not stripped.startswith("|"):
            continue

        cells = [c.strip() for c in stripped.strip("|").split("|")]

        # Detect header row
        if any(c.upper() == "RELATIONSHIP" for c in cells):
            for idx, c in enumerate(cells):
                upper = c.upper()
                if upper == "FROM":
                    from_col = idx
                elif upper == "TO":
                    to_col = idx
                elif upper == "RELATIONSHIP":
                    rel_col = idx
            continue

        # Skip separator row
        if all(c.strip().startswith("-") for c in cells if c.strip()):
            continue

        if rel_col < 0 or rel_col >= len(cells):
            continue

        rel_val = cells[rel_col].strip()
        lineno = i + 1
        new_cells = list(cells)

        # Check rename-only corrections
        if rel_val in RELATIONSHIP_RENAME_CORRECTIONS:
            new_rel = RELATIONSHIP_RENAME_CORRECTIONS[rel_val]
            new_cells[rel_col] = new_rel
            log.info(
                "%s:L%d: RELATIONSHIP renamed '%s' -> '%s'",
                filepath.name, lineno, rel_val, new_rel,
            )
            corrected += 1

        # Check invert corrections (swap From/To + rename)
        elif rel_val in RELATIONSHIP_INVERT_CORRECTIONS:
            new_rel = RELATIONSHIP_INVERT_CORRECTIONS[rel_val]
            if from_col >= 0 and to_col >= 0 and from_col < len(new_cells) and to_col < len(new_cells):
                old_from = new_cells[from_col]
                new_cells[from_col] = new_cells[to_col]
                new_cells[to_col] = old_from
                new_cells[rel_col] = new_rel
                log.info(
                    "%s:L%d: RELATIONSHIP inverted '%s' -> '%s' (swapped From<->To)",
                    filepath.name, lineno, rel_val, new_rel,
                )
                corrected += 1
            else:
                log.warning(
                    "%s:L%d: cannot invert '%s' — From/To columns not found",
                    filepath.name, lineno, rel_val,
                )

        if new_cells != cells:
            lines[i] = "| " + " | ".join(new_cells) + " |\n"
            modified = True

    if modified:
        with open(filepath, "w", encoding="utf-8") as f:
            f.writelines(lines)

    return corrected, 0


def validate_remaining(targets: list[Path]) -> int:
    """Run validation on corrected files to find remaining errors."""
    error_count = 0
    for filepath in targets:
        sections = parse_sections(filepath)
        registry_pos = 1
        relationships_pos = 2

        # Registry validation
        registry_codes: set[str] | None = None
        if len(sections) > registry_pos:
            s = sections[registry_pos]
            stats = ActantRegistryStats()
            stats.accumulate(
                s["raw_lines"], filepath.name, section_start_line=s["line"]
            )
            for err in stats.errors():
                log.error(err)
                error_count += 1
            # Collect codes for cross-validation
            table = MarkdownTableParser(s["raw_lines"], start_line=s["line"])
            registry_codes = {
                row.get("CODE", "").strip()
                for row in table.rows
                if row.get("CODE", "").strip()
            }

        # Relationships validation
        if len(sections) > relationships_pos:
            s = sections[relationships_pos]
            rel_stats = RelationshipsStats()
            rel_stats.accumulate(
                s["raw_lines"], filepath.name,
                section_start_line=s["line"],
                registry_codes=registry_codes,
            )
            for err in rel_stats.errors():
                log.error(err)
                error_count += 1
    return error_count


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Autocorrect value errors in ACTANT_MAP files"
    )
    parser.add_argument(
        "--target",
        required=True,
        type=Path,
        help="File or directory containing ACTANT_MAP*.md files",
    )
    args = parser.parse_args()

    target: Path = args.target
    if target.is_file():
        files = [target]
    elif target.is_dir():
        files = sorted(target.glob("ACTANT_MAP*.md"))
        if not files:
            log.error("No ACTANT_MAP*.md files found in %s", target)
            sys.exit(1)
    else:
        log.error("Not a file or directory: %s", target)
        sys.exit(1)

    total_corrected = 0
    total_uncorrectable = 0
    total_rel_corrected = 0

    for filepath in files:
        c, u = autocorrect_file(filepath)
        total_corrected += c
        total_uncorrectable += u
        rc, _ = autocorrect_relationships(filepath)
        total_rel_corrected += rc

    print()
    print("=" * 60)
    print("AUTOCORRECT REPORT")
    print("=" * 60)
    print(f"  Files scanned:    {len(files)}")
    print(f"  Registry corrected: {total_corrected}")
    print(f"  Relationships corrected: {total_rel_corrected}")
    print(f"  Total corrected: {total_corrected + total_rel_corrected}")
    print()

    # Validate remaining errors
    print("=" * 60)
    print("REMAINING ERRORS (uncorrectable by case fix)")
    print("=" * 60)
    remaining = validate_remaining(files)
    print()
    print(f"  Remaining errors: {remaining}")
    print("=" * 60)

    sys.exit(1 if remaining > 0 else 0)


if __name__ == "__main__":
    main()
