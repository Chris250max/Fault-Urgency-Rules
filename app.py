"""Streamlit morning fault queue prototype."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from rules.batch import classify, load_env_file, read_csv as read_messages
from rules.booking import BookingTool, build_schedule, read_csv as read_rows
from rules.models import TriageDecision

TRIAGE_PATH = ROOT / "outputs" / "triage-results.csv"
SLOTS_PATH = ROOT / "data" / "open-service-slots-16-21-nov-2026.csv"
RULES_PATH = ROOT / "RULES.md"
SCHEDULE_PATH = ROOT / "outputs" / "service-schedule-16-21-nov-2026.csv"
PRIORITY = {"safety_urgent": 0, "soon": 1, "routine": 2}

st.set_page_config(page_title="Morning Fault Queue", page_icon="🚘", layout="wide")
st.title("Morning Fault Queue")
st.caption("Overnight fault triage • Safety-first service scheduling")

messages = read_messages(TRIAGE_PATH)
slots = read_rows(SLOTS_PATH)
schedule = read_rows(SCHEDULE_PATH)
schedule_by_id = {row["message_id"]: row for row in schedule}

st.subheader("Queue")
st.write(f"{len(messages)} overnight messages")
queue = sorted(
    messages,
    key=lambda row: (
        PRIORITY.get(row.get("urgency", ""), 99),
        row.get("received_at", ""),
        row.get("message_id", ""),
    ),
)
safety_count = sum(row.get("urgency") == "safety_urgent" for row in queue)
c1, c2, c3 = st.columns(3)
c1.metric("Safety urgent", safety_count)
c2.metric("Soon", sum(row.get("urgency") == "soon" for row in queue))
c3.metric("Routine", sum(row.get("urgency") == "routine" for row in queue))

with st.expander("View all queued messages", expanded=True):
    st.dataframe(
        [
            {
                "Message ID": row["message_id"],
                "Received": row.get("received_at", ""),
                "Customer": row.get("customer_name", ""),
                "Subject": row.get("message_subject", ""),
                "Urgency": row.get("urgency", ""),
                "Fix path": row.get("fix_path", ""),
                "Service slot": schedule_by_id.get(row["message_id"], {}).get("slot_id", ""),
                "Slot date": schedule_by_id.get(row["message_id"], {}).get("slot_date", ""),
                "Slot time": schedule_by_id.get(row["message_id"], {}).get("slot_start_time", ""),
            }
            for row in queue
        ],
        use_container_width=True,
        hide_index=True,
    )

st.divider()
st.subheader("Paste a message")
st.caption("The pasted text is classified using RULES.md, then scheduled against the supplied slot inventory. A safety-urgent result remains escalated if capacity is unavailable.")
with st.form("paste_message_form"):
    pasted_text = st.text_area("Message text", height=160, placeholder="Paste the customer's message here…")
    submitted = st.form_submit_button("Triage and find a service slot", type="primary")

if submitted:
    if not pasted_text.strip():
        st.warning("Paste a message first.")
    else:
        load_env_file()
        api_key = os.getenv("OPENROUTER_API_KEY")
        model = os.getenv("OPENROUTER_MODEL")
        if not api_key or not model:
            st.error("OpenRouter credentials are not configured. Add OPENROUTER_API_KEY and OPENROUTER_MODEL to your local .env file.")
        else:
            template = dict(messages[0])
            template.update({
                "message_id": "MSG-PASTED",
                "received_at": "2026-11-16T00:00:00",
                "channel": "paste_box",
                "customer_name": "Pasted message",
                "vehicle_alert_code": "NONE",
                "message_subject": "Pasted message",
                "message_text": pasted_text.strip(),
                "hand_checked": "FALSE",
                "hand_checked_safety_fault": "FALSE",
            })
            try:
                decision = classify(template, RULES_PATH.read_text(encoding="utf-8"), api_key, model)
                triaged = {**template, "urgency": decision.urgency.value,
                           "fix_path": decision.fix_path.value, "reason": decision.reason}
                combined = [*messages, triaged]
                fresh_schedule = build_schedule(combined, slots)
                booking = next(row for row in fresh_schedule if row["message_id"] == "MSG-PASTED")
                st.session_state["paste_result"] = (triaged, booking)
            except Exception as exc:
                st.error(f"Could not triage this message: {exc}")

result = st.session_state.get("paste_result")
if result:
    triaged, booking = result
    st.markdown("### Triage result")
    st.write(f"**Urgency:** {triaged['urgency']}")
    st.write(f"**Fix path:** {triaged['fix_path']}")
    st.write(f"**Reason:** {triaged['reason']}")
    st.markdown("### Service slot")
    if booking["slot_id"]:
        st.write(f"**{booking['slot_id']}** · {booking['slot_date']} at {booking['slot_start_time']} · {booking['slot_type']}")
        st.write(f"Booking status: {booking['booking_status']}")
    else:
        st.warning(f"No slot assigned: {booking['booking_status']}. {booking['exception']}")
    if triaged["urgency"] == "safety_urgent":
        st.error("Safety-urgent: advisor review and immediate customer safety guidance are required. The slot is not a substitute for escalation.")
