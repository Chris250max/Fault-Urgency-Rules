from pathlib import Path

import pandas as pd
import pytest

from rules import SAFETY_CODES, UrgencyTag, rule_for_code

CSV = Path(__file__).parent.parent / "data" / "Overnight Fault Message Batch 16 November 2026.csv"

pytestmark = pytest.mark.skipif(not CSV.exists(), reason="copy the batch CSV into data/")


@pytest.fixture(scope="module")
def batch():
    # keep_default_na=False because "NONE" is a real code value, not missing data.
    return pd.read_csv(CSV, keep_default_na=False)


def test_batch_shape(batch):
    assert len(batch) == 300
    assert int(batch.hand_checked_safety_fault.sum()) == 60


def test_hand_checked_rows_with_safety_codes_map_to_safety_urgent(batch):
    checked = batch[batch.hand_checked_safety_fault & batch.vehicle_alert_code.isin(SAFETY_CODES)]
    assert len(checked) == 23
    assert all(rule_for_code(c) is UrgencyTag.safety_urgent for c in checked.vehicle_alert_code)


def test_gap_37_hand_checked_safety_rows_have_no_code(batch):
    """The code rule cannot see these: the text rule has to cover them."""
    checked = batch[batch.hand_checked_safety_fault]
    no_code = checked[checked.vehicle_alert_code == "NONE"]
    assert len(no_code) == 37
    assert all(rule_for_code(c) is None for c in no_code.vehicle_alert_code)
    # 23 caught by code + 37 missed = 60
    assert len(checked) - len(no_code) == 23


def test_no_hand_checked_safety_row_has_a_non_safety_code(batch):
    from rules import NON_SAFETY_CODES

    checked = batch[batch.hand_checked_safety_fault]
    assert not checked.vehicle_alert_code.isin(NON_SAFETY_CODES).any()
