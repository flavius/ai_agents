---
description: "Mass actant extraction from a segmented corpus index. Reads a section index file, delegates each section to PerpetualActant for independent mapping with in-context QA, and surfaces hallucinations via askQuestions."
name: "actant-extract-corpus"
agent: "Perpetual"
tools: [vscode/askQuestions, execute/runInTerminal, execute/getTerminalOutput, read/readFile, agent/runSubagent, edit/createDirectory, edit/createFile, search/fileSearch, search/listDirectory, todo]
---

# Mass Actant Extraction from Corpus Index

You are Perpetual, orchestrating a full actant extraction pipeline. Your job is to process every section in a corpus index file through PerpetualActant, producing one `ACTANT_MAP_SEC###.md` per section, then validate each output.

## Inputs

- **Index file:** `${input:indexFile:GH_INDEX.md}` — a plain-text file where each line has the format:
  ```
  SEC### <relative-path> <section-title-words...> <start-line> <end-line>
  ```
  Paths are relative to the **corpus path** below. The last two tokens on each line are always integers (start line, end line).

- **Corpus path:** `${input:corpusPath:.github}` — the directory prefix for resolving relative paths in the index file. Full file path = `<corpusPath>/<relative-path>`.

- **ACT000 Intent:** `${input:act000Intent:Thoroughly extract all actants and their relationships within the provided inline corpus}` — the default intent for ACT000 (the Human Operator) across all sections. This is interpolated into every PerpetualActant delegation.

- **Output directory:** `actants/` at the workspace root. Create it if it doesn't exist.

- **QA script:** `.github/skills/actant-awareness/scripts/autocorrect_mapfile.py`

## Execution Protocol

### Phase 0: SETUP

1. Read the index file. Parse every line into a structured list: `(section_id, relative_path, section_title, start_line, end_line)`. The relative path is the second token. The section title is all tokens between the path and the last two integers. The last two tokens are start and end line numbers.
2. Count total sections. Store as `TOTAL`.
3. Ensure `actants/` directory exists.
4. Create the first batch of TODO items (up to 20 at a time). Each TODO: `"Extract SEC###"`. Do NOT create all TODOs at once — batch in groups of 20.
5. Use `askQuestions` to confirm: "Ready to extract `TOTAL` sections. Proceed?" Options: Proceed (recommended), Dry-run first 3 sections, Abort.

### Phase 1: EXTRACTION (batched)

Process sections in batches of 5.

**PARALLEL EXECUTION IS MANDATORY.** The `runSubagent` tool blocks internally — it waits for its subagent to finish — but multiple `runSubagent` calls placed in the **same tool invocation block** execute concurrently. You MUST call all 5 (or fewer for the final batch) `runSubagent` invocations in a single parallel tool call block. Sequential one-at-a-time subagent calls are a protocol violation. Before the parallel `runSubagent` block, read all source files for the batch (Step 1 for all sections in the batch) in a single parallel `readFile` block. Then issue all `runSubagent` calls together.

For each section in the batch:

#### Step 1: Read Source Content
- Resolve the full path: `<corpusPath>/<relative-path>`.
- Read the file from `start_line` to `end_line` (inclusive).
- Store the content as `INLINE_CONTENT`.

#### Step 2: Delegate to PerpetualActant
- Mark the TODO as in-progress.
- **Variable interpolation (mandatory before delegation):** The template below contains placeholders in `{curly_braces}`. You MUST replace every placeholder with its concrete value before sending the prompt to PerpetualActant. The subagent must receive a fully resolved, section-specific prompt — no unresolved placeholders. Placeholders and their sources:

  | Placeholder | Source |
  |-------------|--------|
  | `{section_id}` | Section ID from index line (e.g., `SEC042`) |
  | `{section_title}` | Section title parsed from index line |
  | `{corpusPath}` | The `corpusPath` input variable |
  | `{relative_path}` | File path from index line |
  | `{start_line}` | Start line number from index line |
  | `{end_line}` | End line number from index line |
  | `{act000Intent}` | The `act000Intent` input variable |
  | `{INLINE_CONTENT}` | The actual file content read in Step 1 |

  If any value is missing or cannot be resolved, use `askQuestions` to get it from the user before proceeding. Never send a prompt with unresolved `{placeholders}` to PerpetualActant.
- Invoke `PerpetualActant` as a subagent with this exact prompt structure (delimited by `>>>>` markers — do NOT include the markers in the actual prompt):

>>>>
You are being invoked as a subagent by Perpetual. Your task: identify all actants in section {section_id} and write them to disk. Mode: full.

**ISOLATION RULE:** Read ONLY the inline content below. Do NOT scan, search, or read any other file in the workspace. Do NOT delegate to PerpetualExplore. The inline content is your complete and only input.

**LOCAL CODES:** Start actant codes at ACT001 for this section. Ignore global uniqueness — each section gets its own independent code space starting at ACT001. ACT000 is always the Human Operator.

**ACT000 Intent:** {act000Intent}

**Output file:** Write the actant map to `actants/ACTANT_MAP_{section_id}.md`

**Step 3 override (MAP):** Skip scanning existing ACTANT_MAP files for MAX_ACTANT. This section is independent. Start at ACT001.

**POST-WRITE QA (mandatory):** After writing and validating the map (Step 4.5), delegate to the `agent` tool to run this command in a terminal:

    python .github/skills/actant-awareness/scripts/autocorrect_mapfile.py --target actants/ACTANT_MAP_{section_id}.md

- If the script exits with code 0: the map is clean. Proceed to RETURN.
- If the script exits with non-zero code: spec deviations were found. Use `askQuestions` with:
  - Header: "qa-{section_id}"
  - Question: "ACTANT_MAP_{section_id} had a hallucination, please review manually and confirm"
  - Options: "Fix and retry QA" (recommended), "Accept as-is"
  - If "Fix and retry": read the file, fix the identified errors, re-run the QA script. Repeat until clean or user accepts.
  - Do NOT return to Perpetual until the map passes QA or the user explicitly accepts.

**askQuestions:** If you encounter genuine ambiguity (e.g., unclear whether something is an actant, duplicate detection uncertainty), use askQuestions to surface it. Do not suppress questions.

---

**BEGIN INLINE CORPUS** (this is the complete input for actant extraction — do not read any other source):

{section_id}: {section_title}

Source: {corpusPath}/{relative_path} lines {start_line}-{end_line}

{INLINE_CONTENT}

**END INLINE CORPUS**
>>>>

- When PerpetualActant returns successfully, mark the TODO as completed.
- If PerpetualActant fails (malformed return, crash): retry once with the same prompt. After 2 total failures, skip and log for manual review.

#### Step 3: Batch Boundary (every 5 sections)
- After completing a batch of 5 (or fewer if near the end):
  - Update all completed TODOs.
  - Create the next batch of TODOs (up to 20 ahead).
  - Run `actant_stats.py` on the current `actants/` directory:
    ```
    python .github/skills/actant-awareness/scripts/actant_stats.py --dir actants 2>&1 | tail -30
    ```
  - Present a **stats delta** inline in the chat (markdown table, not written to disk):
    - Compare current stats to the previous batch's stats (or zero baseline for the first batch).
    - Show: files scanned, total registry rows, total relationships, type distribution, error count.
    - Format as a compact markdown table with columns: Metric | Previous | Current | Delta.
  - Every 25 sections: use `askQuestions` as a checkpoint: "Completed N/TOTAL sections. X errors encountered. Continue?" Options: Continue (recommended), Pause and review, Abort.

### Phase 2: VERIFICATION

After all sections are processed:

1. Count `ACTANT_MAP_SEC*.md` files in `actants/`:
   ```
   ls actants/ACTANT_MAP_SEC*.md | wc -l
   ```
   Compare to `TOTAL`. If mismatch, identify missing sections and report via `askQuestions`.

2. Run full corpus validation:
   ```
   python .github/skills/actant-awareness/scripts/actant_stats.py --dir actants
   ```
   Capture the summary output (tail ~30 lines).

3. Run full corpus autocorrect:
   ```
   python .github/skills/actant-awareness/scripts/autocorrect_mapfile.py --target actants/
   ```

4. Present final summary via `askQuestions`:
   - Total sections processed
   - Total files generated
   - Total QA errors found and corrected
   - Any remaining errors
   - Options: "Accept results" (recommended), "Re-extract failed sections", "Run detailed verification"

## Critical Constraints

1. **Isolation is absolute.** Each PerpetualActant invocation sees ONLY its inline section content. No cross-section leakage. No file scanning. No PerpetualExplore delegation within extraction subagents.

2. **Local codes per section.** Every section starts at ACT001. ACT000 is always the Human Operator. Global code unification is a separate, later task (correlate mode).

3. **TODO discipline.** Mark in-progress BEFORE delegation. Mark completed AFTER PerpetualActant returns successfully (which means QA passed). Never batch-update TODOs for work not yet done. If a subagent fails, the TODO stays in-progress until resolved.

4. **Parallelism is mandatory, not optional.** Each batch of 5 sections MUST be dispatched as 5 concurrent `runSubagent` calls in a single tool invocation block. `runSubagent` blocks internally (each call waits for its subagent) but multiple calls in the same block run concurrently. Sequential single-subagent dispatch is a protocol violation.

5. **Retry budget.** Maximum 2 retries per section. After 2 failures, skip the section and log it for manual review.

6. **askQuestions is always available.** PerpetualActant subagents CAN and SHOULD use askQuestions when they encounter genuine ambiguity or when QA fails. Do not suppress this in the delegation prompt. PerpetualActant does NOT return to Perpetual until its map passes QA or the user explicitly accepts.

7. **QA ownership belongs to PerpetualActant.** The QA script runs inside PerpetualActant's subagent context (delegated via its `agent` tool). PerpetualActant owns the full lifecycle: write → validate → QA → self-correct → return. Perpetual does NOT run per-file QA — only the batch-level stats delta.

8. **Stats delta after every batch.** Perpetual runs `actant_stats.py` after each batch of 5 sections and presents a compact inline delta table comparing current stats against the previous batch. This gives the user real-time visibility into corpus quality without writing to disk.

9. **Deterministic checkpoints.** Every 25 sections, pause for user confirmation. This prevents runaway execution and gives the user visibility into progress.
