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
<summary>Prompt used for the urgency rules</summary>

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

<details>
<summary>Prompt used to build the Morning Fault Queue page</summary>

```text
In the existing fault-queue-rules repository, build a working Streamlit page in app.py called "Morning Fault Queue".

Use the existing triage results at outputs/triage-results.csv, the open slot inventory at data/open-service-slots-16-21-nov-2026.csv, RULES.md, and the existing scheduling logic in src/rules/booking.py. Do not duplicate or replace the existing urgency rules or booking implementation.

The page must:
1. Show the 300 overnight messages, with counts for safety_urgent, soon, and routine.
2. Show all queued messages in a table with message ID, received time, customer, subject, urgency, fix path, service slot, slot date, and slot time.
3. Sort the queue by urgency (safety_urgent first, then soon, then routine), then earlier received_at, then lower message_id. Make the same ordering available to the booking logic so queue order and slot assignment are consistent.
4. Include a paste-message form. Let the user provide a message ID and message text; use MSG-10309 for the acceptance test. Classify the pasted message using RULES.md and the existing classify function, then add it to the displayed queue and schedule using the existing slot inventory and booking logic.
5. Show the pasted message's urgency, fix path, reason, assigned slot, booking status, and any exception. Safety-urgent cases must remain explicitly escalated if same-day capacity is unavailable; never imply a fallback slot resolves the escalation.
6. Include booking_status and exception in the queue table so advisors can identify fallback bookings and capacity exceptions.
7. Explain the chosen tiebreak on the page: urgency, earlier received_at, then lower message_id.
8. Keep credentials in the local .env file and do not expose secrets.

Use the existing project conventions, keep the interface clear and usable, and add Streamlit to the project dependencies if needed. Do not claim the app has been tested unless it has actually been run.
```

</details>

## Queue-page implementation notes

The queue page was iterated to address the acceptance feedback:

- The paste form lets the tester provide an ID and message text; the successful pasted record is added to the displayed queue and included in the schedule for the current session.
- The queue table includes `booking_status` and `exception` so fallback bookings and capacity issues are visible.
- Queue display and schedule generation share `queue_sort_key`: urgency, earlier `received_at`, then lower `message_id`. This makes the order deterministic and keeps slot assignment consistent with the displayed queue.
- The page explains that ordering directly below the queue heading.
- The acceptance test was manually checked in the running page: `MSG-10309` was classified `safety_urgent` and the page showed 300 overnight messages + 1 pasted message. The screenshot was saved as `evidence.png` by the project owner.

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
