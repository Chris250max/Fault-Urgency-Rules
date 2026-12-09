"""Deterministic service-slot booking with explicit safety overflow handling."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TRIAGE = ROOT / "outputs" / "triage-results.csv"
DEFAULT_SLOTS = ROOT / "data" / "open-service-slots-16-21-nov-2026.csv"
DEFAULT_SCHEDULE = ROOT / "outputs" / "service-schedule-16-21-nov-2026.csv"
DEFAULT_EXCEPTIONS = ROOT / "outputs" / "booking-exceptions-16-21-nov-2026.csv"
SAME_DAY = "2026-11-16"

PATH_SLOT_TYPES = {
    "urgent_inspection": {"service_center_bay"},
    "workshop_visit": {"service_center_bay"},
    "mobile_service": {"mobile_service_visit"},
    "remote_support": {"remote_ota_or_diagnostic", "support_callback"},
}
PRIORITY = {"safety_urgent": 0, "soon": 1, "routine": 2}


class BookingTool:
    """Assign one eligible open slot per message; never reuses a slot."""

    def __init__(self, slots: Iterable[dict[str, str]], same_day: str = SAME_DAY):
        self.same_day = same_day
        self.slots = sorted(
            (dict(s) for s in slots if s.get("status") == "open"),
            key=lambda s: (s["slot_date"], s["slot_start_time"], s["slot_id"]),
        )
        self.used: set[str] = set()

    def book_message(self, message: dict[str, str]) -> dict[str, str]:
        mid, urgency, path = message["message_id"], message["urgency"], message["fix_path"]
        if urgency not in PRIORITY or path not in PATH_SLOT_TYPES:
            raise ValueError(f"{mid}: invalid urgency or fix_path")
        if (urgency == "safety_urgent") != (path == "urgent_inspection"):
            raise ValueError(f"{mid}: urgency/fix_path combination is invalid")
        eligible = PATH_SLOT_TYPES[path]
        candidates = [
            s for s in self.slots
            if s["slot_id"] not in self.used and s["slot_type"] in eligible
            and (urgency != "safety_urgent" or s["slot_date"] == self.same_day)
        ]
        fallback = False
        if not candidates and urgency == "safety_urgent":
            # Preserve same-day as first choice; overflow remains escalated but gets
            # the earliest later service-center bay as a visible provisional slot.
            candidates = [
                s for s in self.slots
                if s["slot_id"] not in self.used
                and s["slot_type"] == "service_center_bay"
                and s["slot_date"] > self.same_day
            ]
            fallback = bool(candidates)
        elif not candidates and urgency != "safety_urgent":
            # After the requested compatible types are exhausted, use a workshop bay
            # as the closest in-person fallback rather than leaving a routine item
            # without a visible slot.
            candidates = [
                s for s in self.slots
                if s["slot_id"] not in self.used and s["slot_type"] == "service_center_bay"
            ]
            fallback = bool(candidates)
        if not candidates:
            status = "safety_capacity_escalation" if urgency == "safety_urgent" else "unbooked_no_eligible_slot"
            return {"message_id": mid, "urgency": urgency, "fix_path": path,
                    "booking_status": status, "slot_id": "", "slot_date": "",
                    "slot_start_time": "", "slot_type": "", "bay_id": "",
                    "technician_id": "", "exception": (
                        "No same-day or later service-center bay available; immediate advisor escalation required."
                        if urgency == "safety_urgent" else
                        "No remaining compatible or service-center fallback slot during the supplied week."
                    )}
        slot = candidates[0]
        self.used.add(slot["slot_id"])
        note = (
            "Same-day capacity was full; provisional later slot assigned and safety escalation remains required."
            if fallback and urgency == "safety_urgent" else
            "Preferred compatible slot types exhausted; assigned closest in-person service-center fallback."
            if fallback else ""
        )
        status = "booked_safety_fallback_escalated" if fallback and urgency == "safety_urgent" else "booked_fallback" if fallback else "booked"
        return {"message_id": mid, "urgency": urgency, "fix_path": path,
                "booking_status": status, "slot_id": slot["slot_id"],
                "slot_date": slot["slot_date"], "slot_start_time": slot["slot_start_time"],
                "slot_type": slot["slot_type"], "bay_id": slot.get("bay_id", ""),
                "technician_id": slot.get("technician_id", ""), "exception": note}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0]) if rows else []
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def build_schedule(messages: list[dict[str, str]], slots: list[dict[str, str]]) -> list[dict[str, str]]:
    # Safety first, then soon, then routine; stable message_id tie-break.
    ordered = sorted(messages, key=lambda m: (PRIORITY.get(m.get("urgency", ""), 99), m["message_id"]))
    tool = BookingTool(slots)
    return [tool.book_message(m) for m in ordered]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--triage", type=Path, default=DEFAULT_TRIAGE)
    parser.add_argument("--slots", type=Path, default=DEFAULT_SLOTS)
    parser.add_argument("--schedule", type=Path, default=DEFAULT_SCHEDULE)
    parser.add_argument("--exceptions", type=Path, default=DEFAULT_EXCEPTIONS)
    args = parser.parse_args()
    schedule = build_schedule(read_csv(args.triage), read_csv(args.slots))
    write_csv(args.schedule, schedule)
    exceptions = [r for r in schedule if r["booking_status"] != "booked"]
    write_csv(args.exceptions, exceptions or [{
        "message_id": "", "urgency": "", "fix_path": "", "booking_status": "none",
        "slot_id": "", "slot_date": "", "slot_start_time": "", "slot_type": "",
        "bay_id": "", "technician_id": "", "exception": "No booking exceptions."
    }])
    print(f"Messages: {len(schedule)}; booked: {len(schedule)-len(exceptions)}; exceptions: {len(exceptions)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
