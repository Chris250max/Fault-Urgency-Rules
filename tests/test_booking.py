import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/"src"))
from rules.booking import BookingTool, build_schedule

def slot(i,date="2026-11-16",kind="service_center_bay"):
    return {"slot_id":f"S{i}","slot_date":date,"slot_start_time":"09:00","slot_type":kind,"status":"open","bay_id":"B","technician_id":"T"}
def msg(i,u="safety_urgent",p="urgent_inspection"):
    return {"message_id":str(i),"urgency":u,"fix_path":p}
def test_safety_same_day_only():
    r=BookingTool([slot(1),slot(2,"2026-11-17")]).book_message(msg(1));assert r["slot_date"]=="2026-11-16"
def test_safety_overflow_gets_later_slot_and_keeps_escalation():
    t=BookingTool([slot(1),slot(2,"2026-11-17"),slot(3,"2026-11-18")])
    t.book_message(msg(1))
    r=t.book_message(msg(2))
    assert r["booking_status"]=="booked_safety_fallback_escalated"
    assert r["slot_id"]=="S2" and r["slot_date"]=="2026-11-17"
    assert "escalation" in r["exception"]
def test_soon_before_routine():
    rows=build_schedule([msg("r","routine","mobile_service"),msg("s","soon","workshop_visit")],[slot(1,kind="service_center_bay"),slot(2,kind="mobile_service_visit")]);assert rows[0]["message_id"]=="s"
def test_no_slot_reuse_and_type_match():
    t=BookingTool([slot(1,kind="mobile_service_visit")]);a=t.book_message(msg(1,"routine","mobile_service"));b=t.book_message(msg(2,"routine","mobile_service"));assert a["slot_id"]=="S1" and b["booking_status"]=="unbooked_no_eligible_slot"
def test_remote_support_slot():
    assert BookingTool([slot(1,kind="support_callback")]).book_message(msg(1,"routine","remote_support"))["booking_status"]=="booked"
def test_invalid_tag_path_pair_rejected():
    import pytest
    with pytest.raises(ValueError): BookingTool([slot(1)]).book_message(msg(1,"soon","urgent_inspection"))

def test_safety_fallback_uses_earliest_later_service_bay_not_remote():
    t=BookingTool([slot(1),slot(2,"2026-11-17","remote_ota_or_diagnostic"),
                   slot(3,"2026-11-17","service_center_bay"),slot(4,"2026-11-18")])
    t.book_message(msg(1))
    r=t.book_message(msg(2))
    assert r["slot_id"]=="S3" and r["slot_date"]=="2026-11-17"

def test_routine_uses_service_bay_fallback_when_preferred_type_full():
    t=BookingTool([slot(1,kind="service_center_bay")])
    r=t.book_message(msg(1,"routine","mobile_service"))
    assert r["booking_status"]=="booked_fallback" and r["slot_id"]=="S1"
