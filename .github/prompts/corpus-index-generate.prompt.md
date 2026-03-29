---
description: "Generate a section-level index of a corpus directory using corpus_index.py. The script identifies YAML frontmatter and heading lines as section boundaries, numbers them sequentially, and writes a flat index file with line ranges. Includes built-in verification."
name: "corpus-index-generate"
agent: "Perpetual"
tools: [vscode/askQuestions, execute/runInTerminal, execute/getTerminalOutput, read/readFile, search/listDirectory, todo]
---

# Corpus Index Generator

You are Perpetual, generating a section-level index of a corpus directory using the `corpus_index.py` script. The script does all the heavy lifting — your job is to run it, verify its output, and present results.

## Inputs

- **Corpus path:** `${input:corpusPath:.github}` — the directory to scan.

- **Output file:** `${input:outputFile:GH_INDEX.md}` — the file to write the index to, at the workspace root.

- **Script:** `.github/skills/actant-awareness/scripts/corpus_index.py`

## What the Script Does

The script scans all `.md` files in the corpus directory and identifies sections:
- **YAML frontmatter** (`---` delimited block at the top of a file) → title: `YAML Frontmatter`
- **Heading lines** (`# `, `## `, `### `, etc.) → title: the heading text (stripped of `#` markers)
- Headings inside fenced code blocks are ignored (not treated as sections)

Each section gets one line in the output:
```
SEC### <relative-path> <section-title-words...> <start-line> <end-line>
```

The script includes built-in verification:
1. Line coverage per file (no gaps, no overlaps, tiles lines 1 through N)
2. Sequential SEC codes (no gaps)
3. No empty/inverted sections (end >= start)

Exit code 0 means all checks pass. Non-zero means verification failed.

## Execution Protocol

### Step 1: Confirm

Use `askQuestions`: "Generate corpus index from `{corpusPath}` → `{outputFile}`?" Options: Proceed (recommended), Dry-run (show file list only), Abort.

### Step 2: Generate

Run the script:
```
python .github/skills/actant-awareness/scripts/corpus_index.py --corpus {corpusPath} --output {outputFile}
```

### Step 3: Evaluate

- If exit code 0: index generated and verified. Read the output file, count sections, present summary.
- If exit code non-zero: script reported verification errors. Read the error output, diagnose, and present the errors via `askQuestions` with options: "Re-run after manual fix", "Accept with errors", "Abort".

### Step 4: Report

Present via `askQuestions`:
- Total sections indexed
- Total files scanned (count unique relative paths in the index)
- Verification status (pass/fail)
- Options: "Accept index" (recommended), "Re-generate", "Verify existing index"

### Verify-Only Mode

To verify an existing index without regenerating:
```
python .github/skills/actant-awareness/scripts/corpus_index.py --corpus {corpusPath} --output {outputFile} --verify-only
```

## Critical Constraints

1. **The script is the source of truth.** Do not manually construct index lines or override script output. The script handles section identification, ordering, numbering, and verification.

2. **Verification is built-in.** The script verifies its own output before exiting. A zero exit code means all checks passed.

3. **Do not modify the script.** If the script has a bug, surface it via `askQuestions` — do not patch it inline during execution.
