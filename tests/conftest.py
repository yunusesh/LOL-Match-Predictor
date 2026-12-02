import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend" / "src"))

from random_forest.feature_vector import FeatureVector


@pytest.fixture
def d1_vector() -> FeatureVector:
    return FeatureVector([
        897.0, 8400.0, 8300.0, 4.0, 12.0,
        254.0, 8000.0, 8100.0, 4.0, 11.0,
        61.0, 8200.0, 8300.0, 4.0, 12.0,
        222.0, 8000.0, 8200.0, 4.0, 7.0,
        412.0, 8400.0, 8300.0, 4.0, 14.0,
        122.0, 8000.0, 8400.0, 4.0, 6.0,
        64.0, 8000.0, 8100.0, 4.0, 11.0,
        103.0, 8100.0, 8200.0, 4.0, 14.0,
        81.0, 8000.0, 8300.0, 4.0, 7.0,
        99.0, 8200.0, 8300.0, 4.0, 14.0,
    ])
