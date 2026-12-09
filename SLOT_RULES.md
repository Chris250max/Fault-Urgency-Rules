# Service-slot booking rules (16–21 November 2026)

1. Preserve the triage `urgency` and `fix_path`; booking never reclassifies a message.
2. Process `safety_urgent` first, then `soon`, then `routine`. Use message ID as a deterministic tie-break.
3. `safety_urgent` / `urgent_inspection` requires a same-day (16 November) `service_center_bay`.
4. Monday has 48 open slots, but only 24 are service-center bays. When those eligible same-day bays are exhausted, leave the safety fault unbooked with `safety_capacity_escalation`. Do not move it to a later date, downgrade it, or book it into a remote/mobile slot. Escalate for additional same-day capacity and advisor contact.
5. `soon` / `workshop_visit` uses the earliest remaining `service_center_bay` during the supplied week.
6. `routine` / `mobile_service` uses `mobile_service_visit`; `routine` / `remote_support` uses `remote_ota_or_diagnostic` or `support_callback`.
7. A slot may be assigned once. Only slots marked open in the supplied slot file are eligible.
8. If no suitable slot remains, record an explicit exception; never invent a slot.

This is a scheduling prototype. A booking is not a substitute for advisor review or customer safety instructions.
