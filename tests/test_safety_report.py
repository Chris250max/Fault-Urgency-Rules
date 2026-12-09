import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/"src"))
from rules.safety_report import compare

def test_matches_by_message_id_and_flags_miss():
    rows=[{"message_id":"B","hand_checked":"TRUE","hand_checked_safety_fault":"TRUE","urgency":"routine","message_text":"brake"},
          {"message_id":"A","hand_checked":"TRUE","hand_checked_safety_fault":"TRUE","urgency":"safety_urgent","message_text":"steering"},
          {"message_id":"C","hand_checked":"FALSE","hand_checked_safety_fault":"FALSE","urgency":"routine"}]
    out=compare(rows)
    assert [r["message_id"] for r in out]==["A","B"]
    assert out[0]["match"]=="TRUE" and out[1]["missed_safety_fault"]=="TRUE"
