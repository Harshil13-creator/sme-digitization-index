import pytest

from analysis.power import minimum_detectable_r


def test_larger_n_detects_smaller_effects():
    assert minimum_detectable_r(80) < minimum_detectable_r(40)


def test_rejects_too_small_n():
    with pytest.raises(ValueError):
        minimum_detectable_r(3)


def test_matches_known_cohen_table_value_at_n80():
    # Standard reference value for alpha=0.05, power=0.80, two-tailed.
    assert minimum_detectable_r(80) == pytest.approx(0.31, abs=0.01)
