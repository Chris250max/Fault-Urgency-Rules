import pytest
from pydantic import ValidationError

from rules import FixPath, TriageDecision, UrgencyTag


def make(urgency, fix_path, **kw):
    return TriageDecision(
        message_id=kw.pop("message_id", "MSG-1"),
        urgency=urgency,
        fix_path=fix_path,
        reason=kw.pop("reason", "test"),
        **kw,
    )


@pytest.mark.parametrize(
    "urgency,path",
    [
        (UrgencyTag.safety_urgent, FixPath.urgent_inspection),
        (UrgencyTag.soon, FixPath.workshop_visit),
        (UrgencyTag.routine, FixPath.mobile_service),
        (UrgencyTag.routine, FixPath.remote_support),
    ],
)
def test_valid_pairs(urgency, path):
    assert make(urgency, path).urgency == urgency


@pytest.mark.parametrize(
    "urgency,path",
    [
        # safety_urgent with any other path
        (UrgencyTag.safety_urgent, FixPath.workshop_visit),
        (UrgencyTag.safety_urgent, FixPath.mobile_service),
        (UrgencyTag.safety_urgent, FixPath.remote_support),
        # urgent_inspection with any other tag
        (UrgencyTag.soon, FixPath.urgent_inspection),
        (UrgencyTag.routine, FixPath.urgent_inspection),
        # soon with anything but workshop_visit
        (UrgencyTag.soon, FixPath.mobile_service),
        (UrgencyTag.soon, FixPath.remote_support),
        # routine with workshop_visit
        (UrgencyTag.routine, FixPath.workshop_visit),
    ],
)
def test_invalid_pairs_rejected(urgency, path):
    with pytest.raises(ValidationError):
        make(urgency, path)


def test_unknown_tag_or_path_rejected():
    with pytest.raises(ValidationError):
        TriageDecision(
            message_id="MSG-1", urgency="urgent", fix_path="urgent_inspection", reason="x"
        )
    with pytest.raises(ValidationError):
        TriageDecision(
            message_id="MSG-1", urgency="safety_urgent", fix_path="ignore", reason="x"
        )


def test_reason_length_limits():
    with pytest.raises(ValidationError):
        make(UrgencyTag.routine, FixPath.remote_support, reason="")
    with pytest.raises(ValidationError):
        make(UrgencyTag.routine, FixPath.remote_support, reason="x" * 301)
    assert make(UrgencyTag.routine, FixPath.remote_support, reason="x" * 300)


def test_empty_message_id_rejected():
    with pytest.raises(ValidationError):
        make(UrgencyTag.routine, FixPath.remote_support, message_id="")


def test_extra_fields_rejected():
    with pytest.raises(ValidationError):
        TriageDecision(
            message_id="MSG-1",
            urgency="routine",
            fix_path="remote_support",
            reason="x",
            notes="sneaky extra field",
        )
