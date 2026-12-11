import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend" / "src"))

from draft_fixtures import D1_VECTOR, make_d1_match, make_jungle_dataset, make_m20, make_slots
from random_forest.feature_vector import FeatureVector


@pytest.fixture
def d1_vector() -> FeatureVector:
    return FeatureVector(list(D1_VECTOR))


@pytest.fixture
def d1_match():
    return make_d1_match()


@pytest.fixture
def d2_slots():
    return make_slots(last_pick=6)


@pytest.fixture
def m20():
    return make_m20()


@pytest.fixture
def jungle_dataset():
    return make_jungle_dataset()
