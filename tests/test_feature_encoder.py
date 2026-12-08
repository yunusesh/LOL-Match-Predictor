import copy

import pytest

from draft_fixtures import D1_VECTOR, E2_VECTOR
from random_forest.feature_encoder import encode_match, encode_slots


def test_d2_encodes_to_e2(d2_slots):
    blue, red = d2_slots
    fv = encode_slots(blue, red)
    assert len(fv.features) == 50
    assert fv.features == E2_VECTOR
    assert fv.features.count(-1.0) == 20
    assert fv.get_feature(5) == 254.0
    assert fv.get_feature(20) == -1.0


def test_encoding_does_not_modify_draft(d2_slots):
    before = copy.deepcopy(d2_slots)
    encode_slots(*d2_slots)
    assert d2_slots == before


def test_d1_encodes_with_no_empty_values(d1_match):
    fv = encode_match(d1_match)
    assert fv.features == D1_VECTOR
    assert fv.features.count(-1.0) == 0


def test_two_slots_with_same_role_raise(d1_match):
    d1_match.blue[0].role = "Jungle"
    with pytest.raises(ValueError):
        encode_match(d1_match)
