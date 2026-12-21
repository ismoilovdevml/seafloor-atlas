import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
import mask_retention as mr  # noqa: E402


def test_pair_areas_counts_shared_bits_weighted_by_row_area():
    # row 0 (area 2): cell A measured 2019+2020, cell B measured 2019 only
    # row 1 (area 3): cell C measured 2020+2026
    flags = np.array([[0b011, 0b001], [0b10000010, 0]], dtype=np.int16)
    both = mr.pair_areas(flags, np.array([2.0, 3.0]))
    assert both[0, 0] == 4.0          # 2019: A + B in row 0
    assert both[1, 1] == 5.0          # 2020: A (2) + C (3)
    assert both[0, 1] == both[1, 0] == 2.0
    assert both[1, 7] == 3.0          # 2020 and 2026: C
    assert both[0, 7] == 0.0
    assert np.allclose(both, both.T)


def test_bit7_is_read_from_signed_int16():
    flags = np.array([[np.int16(0b10000000)]], dtype=np.int16)
    both = mr.pair_areas(flags, np.array([1.0]))
    assert both[7, 7] == 1.0 and both.sum() == 1.0
