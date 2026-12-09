# Service-slot booking rules (16–21 November 2026)

1. Preserve the triage `urgency` and `fix_path`; booking never reclassifies a message.
2. Process `safety_urgent` first, then `soon`, then `routine`. Within each urgency, process earlier `received_at` first, then lower `message_id`. This is the same ordering used by the Morning Fault Queue, so displayed queue order and slot assignment are consistent and deterministic.
3. `safety_urgent` / `urgent_inspection` requires a same-day (16 November) `service_center_bay`.
4. Monday has 48 open slots, but only 24 are service-center bays. Assign safety faults to those same-day bays first. If they are exhausted, assign the earliest remaining `service_center_bay` on 17 November or later as a provisional fallback, while retaining a safety-capacity escalation note and status. Never downgrade the safety tag or use a remote/mobile slot for `urgent_inspection`.
5. `soon` / `workshop_visit` uses the earliest remaining `service_center_bay` during the supplied week.
6. `routine` / `mobile_service` prefers `mobile_service_visit`; `routine` / `remote_support` prefers `remote_ota_or_diagnostic` or `support_callback`. If preferred compatible slots are exhausted, assign the earliest remaining `service_center_bay` as a visible in-person fallback and mark it `booked_fallback`.
7. A slot may be assigned once. Only slots marked open in the supplied slot file are eligible. Fallback assignments must retain an exception note so advisors can see why the preferred slot type was unavailable.
8. If no eligible or fallback slot remains, record an explicit exception; never invent a slot.

This is a scheduling prototype. A booking is not a substitute for advisor review or customer safety instructions.
