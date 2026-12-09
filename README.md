# fault-queue-rules

Urgency rules for the Tesla Service morning fault queue, encoded as a Pydantic model, with a resumable OpenRouter batch runner.

- `src/rules/models.py`: `UrgencyTag`, `FixPath`, and `TriageDecision` with the tag/path validator
- `src/rules/codes.py`: safety and non-safety alert codes, and `rule_for_code`
- `src/rules/batch.py`: OpenRouter batch runner; starts with 20 rows, supports all rows and retrying failures
- `RULES.md`: the rules in plain language, including the text rule for messages with no alert code
- `tests/`: model tests, code tests, and tests against the 16 Nov 2026 batch

## Run the tests

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

The data tests need `data/Overnight Fault Message Batch 16 November 2026.csv`. They skip if it is missing.

## Run batch triage

1. Copy `.env.example` to `.env` and set `OPENROUTER_API_KEY` and `OPENROUTER_MODEL`. Keep the real key private; `.env` is ignored by Git.
2. Run the first 20 records: `python -m rules.batch`.
3. Review `outputs/triage-results.csv` and `outputs/triage-failures.csv`.
4. Process all remaining records: `python -m rules.batch --all`.
5. Retry only failed IDs: `python -m rules.batch --retry-failures`.

Results are suggestions for human review, not automatic repair bookings. The source CSV is never modified.

## How this was built

I wrote the prompt below and gave it to Claude (chat), because I do not have Claude Code. Claude produced the files, and I ran the tests myself.

<details>
<summary>Prompt used</summary>

```text
Create a new Python project in a new folder called fault-queue-rules. Use Python 3.11+, pydantic v2 and pytest. Initialize git but do not push.

Goal: encode our urgency rules as a Pydantic model that a later step can use to validate LLM output. Do not call any LLM yet.

Context: Tesla Service fault messages sort into three urgency tags and four fix paths.

1. In src/rules/models.py define two string enums:
   - UrgencyTag: safety_urgent, soon, routine
   - FixPath: urgent_inspection, workshop_visit, mobile_service, remote_support

2. Define a Pydantic model TriageDecision with fields:
   message_id (str), urgency (UrgencyTag), fix_path (FixPath), reason (str, 1 to 300 chars).

3. Add model validators that reject:
   - safety_urgent paired with any path other than urgent_inspection
   - urgent_inspection paired with a tag other than safety_urgent
   - soon paired with anything other than workshop_visit
   - routine paired with anything other than mobile_service or remote_support

4. In src/rules/codes.py define SAFETY_CODES (BRK_a001, BRK_w003, ABS_w002, EPAS_a191, EPAS_w202, ESP_w003), NON_SAFETY_CODES (HVAC_w003, UI_a004, WIP_w001, CP_a004), and rule_for_code(code) -> UrgencyTag | None.

5. Write RULES.md covering tags, fix paths, the text rule for brake and steering symptoms, tone never lowering the tag, exclusions, and the known gap for messages with no alert code.

6. Add tests for all validators and rule_for_code, plus a data test on the batch CSV (read with keep_default_na=False).

7. Add a short README with how to run the tests.
```

</details>

## One change I made to Claude's output

<!-- TODO (Chris): write ONE real change you made after reading the generated code, and why.
     Be honest: pick something you actually changed or decided, e.g. a tier you moved, a validator you tightened, a code you reclassified. Delete this comment when done. -->

_To be filled in by me before submitting._


## Service-slot booking and safety-tag validation

- `SLOT_RULES.md` documents the deterministic priority and capacity rules for 16–21 November 2026.
- `src/rules/booking.py` assigns only open, compatible slots, one slot per message. Safety-urgent cases are restricted to same-day service-center bays; overflow is explicitly escalated and never moved later or downgraded.
- `src/rules/safety_report.py` compares AI safety tags with the 60 hand-checked labels by `message_id`, and highlights missed checked safety faults.

Run the tools from the repository root:

```bash
python -m rules.booking
python -m rules.safety_report
pytest
```

The validation sample contains 60 safety-positive hand-checked messages and no hand-checked negatives. It supports recall/sensitivity measurement, but not specificity, precision, or false-positive-rate estimates. The other 240 rows are unreviewed, not verified negatives. Scheduling outputs include explicit exceptions for capacity or slot-type shortages; this prototype does not automatically confirm customer bookings or replace advisor review.
