"""Urgency tags, fix paths and the TriageDecision model.

A later step will validate LLM output against TriageDecision, so every
rule that must never be broken lives in a validator here.
"""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class UrgencyTag(str, Enum):
    safety_urgent = "safety_urgent"
    soon = "soon"
    routine = "routine"


class FixPath(str, Enum):
    urgent_inspection = "urgent_inspection"  # advisor call + earliest workshop slot
    workshop_visit = "workshop_visit"  # normal workshop booking within days
    mobile_service = "mobile_service"  # technician comes to the customer
    remote_support = "remote_support"  # fixed through app or call, no visit


# Which fix paths each tag is allowed to use.
ALLOWED_PATHS: dict[UrgencyTag, frozenset[FixPath]] = {
    UrgencyTag.safety_urgent: frozenset({FixPath.urgent_inspection}),
    UrgencyTag.soon: frozenset({FixPath.workshop_visit}),
    UrgencyTag.routine: frozenset({FixPath.mobile_service, FixPath.remote_support}),
}


class TriageDecision(BaseModel):
    """One triage result for one customer message."""

    model_config = ConfigDict(extra="forbid")

    message_id: str = Field(min_length=1)
    urgency: UrgencyTag
    fix_path: FixPath
    reason: str = Field(min_length=1, max_length=300)

    @model_validator(mode="after")
    def tag_and_path_must_match(self) -> "TriageDecision":
        # Covers all four rules: safety_urgent only gets urgent_inspection,
        # urgent_inspection only goes with safety_urgent, soon only gets
        # workshop_visit, routine only gets mobile_service or remote_support.
        if self.fix_path not in ALLOWED_PATHS[self.urgency]:
            allowed = ", ".join(sorted(p.value for p in ALLOWED_PATHS[self.urgency]))
            raise ValueError(
                f"{self.urgency.value} must use one of [{allowed}], "
                f"got {self.fix_path.value}"
            )
        return self
