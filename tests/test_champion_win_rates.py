import random

import pytest

from draft_fixtures import D1_VECTOR, E2_VECTOR, make_jungle_dataset
from random_forest.champion_win_rates import ChampionWinRates
from random_forest.feature_vector import FeatureVector
from random_forest.random_forest import _encode_out_of_fold

VI = ("Jungle", 254)
VI_RUNES = (*VI, 8000, 8100)
VI_SPELLS = (*VI, 4, 11)


def vi_rates(win_rates: ChampionWinRates, vector: list[float]) -> list[float]:
    features = win_rates.add_to(FeatureVector(list(vector))).features
    assert len(features) == 80
    assert features[:50] == vector
    return [features[51], features[61], features[71]]


def test_rates_are_smoothed(m20):
    win_rates = ChampionWinRates.from_dataset(m20)
    champion_rate = (11 + 10) / (20 + 20)
    setup_rate = (11 + 100 * champion_rate) / (20 + 100)
    assert win_rates.champion_rates[VI] == pytest.approx(champion_rate)
    assert win_rates.rune_rates[VI_RUNES] == pytest.approx(setup_rate)
    assert win_rates.spell_rates[VI_SPELLS] == pytest.approx(setup_rate)
    assert ("Top", 254) not in win_rates.champion_rates


def test_setup_rates_are_champion_specific():
    win_rates = ChampionWinRates({VI: 0.6}, {VI_RUNES: 0.7}, {VI_SPELLS: 0.8})
    features = win_rates.add_to(FeatureVector(list(D1_VECTOR))).features
    assert [features[51], features[61], features[71]] == [0.6, 0.7, 0.8]
    lee_sin_same_setup = [features[56], features[66], features[76]]
    assert lee_sin_same_setup == [0.5, 0.5, 0.5]


def test_spell_order_does_not_matter():
    win_rates = ChampionWinRates({VI: 0.6}, {}, {VI_SPELLS: 0.8})
    swapped = list(D1_VECTOR)
    swapped[8], swapped[9] = swapped[9], swapped[8]
    assert vi_rates(win_rates, swapped) == vi_rates(win_rates, D1_VECTOR)


def test_unknown_or_missing_setup_uses_the_champion_rate():
    win_rates = ChampionWinRates({VI: 0.6}, {VI_RUNES: 0.7}, {VI_SPELLS: 0.8})
    unseen_runes = list(D1_VECTOR)
    unseen_runes[7] = 8400.0
    assert vi_rates(win_rates, unseen_runes) == [0.6, 0.6, 0.8]
    champion_only = list(D1_VECTOR)
    champion_only[6:10] = [-1.0] * 4
    assert vi_rates(win_rates, champion_only) == [0.6, 0.6, 0.6]


def test_empty_slots_get_a_neutral_rate(m20):
    features = ChampionWinRates.from_dataset(m20).add_to(FeatureVector(list(E2_VECTOR))).features
    for empty_position in (0, 4, 5, 9):
        assert features[50 + empty_position] == 0.5
        assert features[60 + empty_position] == 0.5
        assert features[70 + empty_position] == 0.5


def test_training_rates_do_not_include_the_match_itself():
    data = make_jungle_dataset(size=30)
    for i, match in enumerate(data.records):
        for j, slot in enumerate(match.blue + match.red):
            slot.champion_id = 10 * i + j + 1
    vectors = _encode_out_of_fold(data, data, random.Random(42))
    assert len(vectors) == 30
    assert all(vector.features[50:] == [0.5] * 30 for vector in vectors.values())
