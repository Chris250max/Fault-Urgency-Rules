import pytest

from rules import NON_SAFETY_CODES, SAFETY_CODES, UrgencyTag, rule_for_code


def test_code_lists_do_not_overlap_and_cover_ten_codes():
    assert SAFETY_CODES.isdisjoint(NON_SAFETY_CODES)
    assert len(SAFETY_CODES) == 6
    assert len(NON_SAFETY_CODES) == 4


@pytest.mark.parametrize("code", sorted(SAFETY_CODES))
def test_safety_codes_are_safety_urgent(code):
    assert rule_for_code(code) is UrgencyTag.safety_urgent


@pytest.mark.parametrize("code", sorted(NON_SAFETY_CODES))
def test_non_safety_codes_do_not_decide(code):
    # A comfort code is not proof the text is safe, so no tag is returned.
    assert rule_for_code(code) is None


@pytest.mark.parametrize("code", ["NONE", "", "XYZ_a999", "brk_w003"])
def test_none_and_unknown_codes_do_not_decide(code):
    assert rule_for_code(code) is None
