# Urgency rules for Tesla Service fault messages

Every message gets one urgency tag and one fix path.

## Tags and fix paths

| Tag | Fix path | What happens |
|---|---|---|
| `safety_urgent` | `urgent_inspection` | An advisor calls the customer the same morning, says whether to keep driving (tow if needed) and books the earliest workshop slot. Never an auto-reply. |
| `soon` | `workshop_visit` | A normal workshop booking within days, for faults that need a lift or diagnostic equipment. |
| `routine` | `mobile_service` | A technician comes to the customer for small physical repairs (wiper arm, door handle, charge-port latch, tyre pressure). |
| `routine` | `remote_support` | Fixed through the app or a call with no visit (app login, phone key, screen reboot, range questions). |

`safety_urgent` only ever uses `urgent_inspection`, and `urgent_inspection`
is only ever used with `safety_urgent`. This is enforced in `TriageDecision`.

## What makes a message safety_urgent

1. **Safety alert code.** BRK_a001, BRK_w003, EPAS_a191, EPAS_w202, ABS_w002
   and ESP_w003. A single flicker of an ABS or ESP light that has cleared,
   with a normal pedal and no other symptom, may be tagged `soon`. This needs
   the message text, so it is not part of `rule_for_code`.
2. **The text rule (no code needed).** Any message describing a brake or
   steering symptom is `safety_urgent`, whatever the code field says:
   - soft, sinking, long or grabbing brake pedal
   - grinding when stopping
   - car pulling or drifting when braking or stopping
   - steering that is heavy, loose, catching or wobbling
3. **Tone and warning lights never lower the tag.** "No rush", "sorry to
   bother you", "nothing on the screen" and "the car is still driveable" do
   not downgrade a message. A customer asking whether to keep driving raises it.
4. **When unsure about a brake or steering message, choose `safety_urgent`.**
   A false alarm costs an advisor a few minutes; a miss costs far more.

## Not safety_urgent

- Grinding or pulling about a wiper arm or a door handle.
- Suspension clunks where the customer says brakes and steering feel normal.
- Wiper streaking or noise. A wiper stuck mid-sweep in the rain is an edge
  case; decide separately whether it goes to `soon`.

## Known gap

An alert code alone is not enough. In the 16 Nov 2026 batch, 37 of the 60
hand-checked safety messages have code `NONE`, so a rule that only reads
the code would leave them in the normal queue. The text rule above covers
them. Also, `hand_checked_safety_fault = False` means "not hand-checked", not
"verified safe": the other 240 rows were never reviewed.

## Code lists

- Safety: BRK_a001, BRK_w003, ABS_w002, EPAS_a191, EPAS_w202, ESP_w003
- Non-safety: HVAC_w003, UI_a004, WIP_w001, CP_a004
