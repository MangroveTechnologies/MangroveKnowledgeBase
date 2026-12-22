"""Extra price history required by other rules must not change AO signals."""
import pandas as pd
import pytest

from mangrove_kb.signals.momentum import ao_bearish, ao_bullish, ao_zero_cross


@pytest.mark.parametrize(
    "rule, params, level, penultimate, last, bars",
    [
        (ao_zero_cross, {"direction": "bullish"}, 9, 7, 13, 22),
        (ao_zero_cross, {"direction": "bearish"}, 13, 14, 11, 22),
        (ao_bullish, {"threshold": 0.0}, 9, 7, 13, 21),
        (ao_bearish, {"threshold": 0.0}, 11, 9, 15, 21),
    ],
)
def test_ao_at_a_tie_is_independent_of_other_rules_lookbacks(
    rule, params, level, penultimate, last, bars
):
    # At the last bar the two averages tie mathematically. Rounding can
    # change the sign when a rolling accumulator starts one bar earlier.
    mid = pd.Series([7] * 100 + [level] * 19 + [penultimate] * 2 + [last]) / 100
    frame = pd.DataFrame({"high": mid + .001, "low": mid - .001})
    params = dict(params, window_fast=3, window_slow=21)
    expected = rule(frame.iloc[-bars:], **params)
    for history in (23, 34, 100, len(frame)):
        assert rule(frame.iloc[-history:], **params) == expected
    assert not rule(frame.iloc[-bars + 1:], **params)


def test_ao_preserves_strict_thresholds_and_valid_crossings():
    mid = pd.Series([10.] * 21 + [17.])
    frame = pd.DataFrame({"high": mid + 1, "low": mid - 1})
    # AO is 0 at the previous bar and 7/3 - 7/21 = 2 at the current bar.
    assert ao_zero_cross(frame, 3, 21, "bullish")
    assert not ao_zero_cross(frame, 3, 21, "bearish")
    assert ao_zero_cross(frame, 21, 3, "bearish")
    assert ao_bullish(frame, 3, 21, threshold=1.9)
    assert ao_bearish(frame, 3, 21, threshold=2.1)
    assert not ao_bullish(frame, 3, 21, threshold=2.0)
    assert not ao_bearish(frame, 3, 21, threshold=2.0)
