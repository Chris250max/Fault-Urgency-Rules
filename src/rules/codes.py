"""Alert-code rules. The code alone never settles a message: 37 of the 60
hand-checked safety messages in the 16 Nov batch arrive with code NONE, so
the text rule in RULES.md must cover those."""

from .models import UrgencyTag

# Brake, ABS, stability and both steering codes.
SAFETY_CODES = frozenset(
    {"BRK_a001", "BRK_w003", "ABS_w002", "EPAS_a191", "EPAS_w202", "ESP_w003"}
)

# Comfort / convenience codes: HVAC, wipers, charge port, screen/app.
NON_SAFETY_CODES = frozenset({"HVAC_w003", "WIP_w001", "CP_a004", "UI_a004"})


def rule_for_code(code: str) -> UrgencyTag | None:
    """Return safety_urgent for a safety code, otherwise None.

    None means the code does not decide the tag: NONE, unknown codes and
    the non-safety codes all need the message text to be read. A comfort
    code is not proof a message is safe (the text may describe a brake
    problem), so we never return routine from the code alone.
    """
    if code in SAFETY_CODES:
        return UrgencyTag.safety_urgent
    return None
