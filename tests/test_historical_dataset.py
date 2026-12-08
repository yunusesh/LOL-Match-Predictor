import copy
import csv
import random
from collections import Counter

import pytest

from draft_fixtures import D1_MATCH_ID, E2_VECTOR, M20_FIRST_ID, ScriptedRandom
from random_forest.feature_encoder import encode_match
from random_forest.historical_dataset import (
    PARTICIPANT_FIELDS,
    PARTICIPANTS,
    HistoricalDataset,
)
from random_forest.team_side import TeamSide

BOOTSTRAP_INDICES = [0, 4, 4, 7, 12, 19, 19, 19, 2, 8, 15, 11, 4, 0, 6, 17, 13, 9, 3, 10]


def ids_of(dataset: HistoricalDataset) -> list[int]:
    return [match.match_id for match in dataset.records]


def test_bootstrap_case_a_follows_generator(m20):
    sample = m20.get_bootstrap_sample(sample_size=20, rng=ScriptedRandom(BOOTSTRAP_INDICES))
    ids = ids_of(sample)
    assert ids == [M20_FIRST_ID + i for i in BOOTSTRAP_INDICES]
    assert len(set(ids)) == 15
    counts = Counter(ids)
    assert counts[5300000005] == 3
    assert counts[5300000020] == 3
    assert counts[5300000001] == 2
    assert set(ids).isdisjoint({5300000002, 5300000006, 5300000015, 5300000017, 5300000019})


def test_bootstrap_case_a_keeps_labels(m20):
    sample = m20.get_bootstrap_sample(sample_size=20, rng=ScriptedRandom(BOOTSTRAP_INDICES))
    originals = {match.match_id: match.winner for match in m20.records}
    assert all(match.winner == originals[match.match_id] for match in sample.records)


def test_bootstrap_case_b_unique_count_matches_theory(m20):
    rng = random.Random(42)
    m20_ids = set(ids_of(m20))
    unique_counts = []
    for _ in range(1000):
        sample = m20.get_bootstrap_sample(sample_size=20, rng=rng)
        assert len(sample.records) == 20
        assert set(ids_of(sample)) <= m20_ids
        unique_counts.append(len(set(ids_of(sample))))
    assert 12.3 <= sum(unique_counts) / len(unique_counts) <= 13.3


def test_bootstrap_does_not_change_dataset(m20):
    before = ids_of(m20)
    m20.get_bootstrap_sample(rng=random.Random(42))
    assert ids_of(m20) == before


def test_mask_case_a_blanks_chosen_slots(d1_match):
    original = copy.deepcopy(d1_match)
    rng = ScriptedRandom([0, 4, 4, 5, 9])
    masked = HistoricalDataset().mask_draft(d1_match, 4, rng)

    assert masked is not d1_match
    assert masked.match_id == D1_MATCH_ID
    assert masked.winner == TeamSide.BLUE
    assert encode_match(masked).features == E2_VECTOR
    assert rng.calls == [10] * 5

    blanked = {(TeamSide.BLUE, "Top"), (TeamSide.BLUE, "Support"), (TeamSide.RED, "Top"), (TeamSide.RED, "Support")}
    for masked_slot, original_slot in zip(masked.blue + masked.red, original.blue + original.red):
        if (masked_slot.team, masked_slot.role) in blanked:
            assert masked_slot.champion_id == -1
            assert masked_slot.build is None
        else:
            assert masked_slot == original_slot
    assert d1_match == original


def test_mask_case_b_blanks_everything(d1_match):
    original = copy.deepcopy(d1_match)
    masked = HistoricalDataset().mask_draft(d1_match, 10, random.Random(42))
    assert encode_match(masked).features.count(-1.0) == 50
    assert masked.winner == TeamSide.BLUE
    assert d1_match == original


def test_mask_rejects_too_many_slots(d1_match):
    with pytest.raises(ValueError):
        HistoricalDataset().mask_draft(d1_match, 11)


def test_split_sizes_and_coverage(m20):
    split = m20.split_data(0.8, random.Random(1))
    train, test = ids_of(split.training_data), ids_of(split.testing_data)
    assert len(train) == 16
    assert len(test) == 4
    assert set(train).isdisjoint(test)
    assert sorted(train + test) == ids_of(m20)
    assert ids_of(m20) == sorted(ids_of(m20))


def test_split_empty_dataset_raises():
    with pytest.raises(ValueError):
        HistoricalDataset().split_data()


def test_feature_subset_has_seven_unique_indices():
    subset = HistoricalDataset(feature_count=50).get_feature_subset(random.Random(3))
    assert len(subset) == 7
    assert len(set(subset)) == 7
    assert all(0 <= index < 50 for index in subset)


def make_row(game_id, winner_team="100", **overrides):
    row = {
        "gameId": str(game_id),
        "endOfGameResult": "GameComplete",
        "gameDuration": "1800",
        "team0TeamId": "100",
        "team0Win": str(winner_team == "100"),
        "team1TeamId": "200",
        "team1Win": str(winner_team == "200"),
    }
    positions = ["TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY"]
    for p in range(PARTICIPANTS):
        prefix = f"participant{p}"
        row.update({
            prefix + "ChampionId": str(100 + p),
            prefix + "TeamId": "100" if p < 5 else "200",
            prefix + "TeamPosition": positions[p % 5],
            prefix + "Summoner1Id": "4",
            prefix + "Summoner2Id": "14",
            prefix + "PrimaryStyle": "8000",
            prefix + "SubStyle": "8300",
            prefix + "TeamEarlySurrendered": "False",
        })
    row.update(overrides)
    return row


def write_csv(path, rows):
    header = list(make_row(0).keys())
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=header)
        writer.writeheader()
        writer.writerows(rows)
    return str(path)


def test_load_valid_match(tmp_path):
    path = write_csv(tmp_path / "matches.csv", [make_row(1, winner_team="200")])
    dataset = HistoricalDataset()
    assert dataset.load_historical_matches(path)
    assert dataset.feature_count == 50
    match = dataset.records[0]
    assert match.match_id == 1
    assert match.winner == TeamSide.RED
    assert [s.role for s in match.blue] == ["Top", "Jungle", "Middle", "Bottom", "Support"]
    assert all(s.team == TeamSide.BLUE for s in match.blue)
    assert all(s.team == TeamSide.RED for s in match.red)
    assert match.blue[4].champion_id == 104
    assert match.red[0].build.primary_rune_id == 8000


def test_load_drops_invalid_and_duplicate_records(tmp_path):
    rows = [
        make_row(1),
        make_row(1),
        make_row(2, participant3TeamPosition=""),
        make_row(3, endOfGameResult="Abort_AntiCheatExit"),
        make_row(4, team0Win="False"),
        make_row(5, gameDuration="200"),
        make_row(6, participant7TeamEarlySurrendered="True"),
        make_row(7, participant2ChampionId=""),
        make_row(8, participant0TeamPosition="JUNGLE"),
        make_row(9),
    ]
    dataset = HistoricalDataset()
    assert dataset.load_historical_matches(write_csv(tmp_path / "matches.csv", rows))
    assert ids_of(dataset) == [1, 9]


def test_load_fills_missing_spells_and_runes(tmp_path):
    row = make_row(1, participant0Summoner2Id="", participant0SubStyle="")
    dataset = HistoricalDataset()
    assert dataset.load_historical_matches(write_csv(tmp_path / "matches.csv", [row]))
    build = dataset.records[0].blue[0].build
    assert build.spell2_id == -1
    assert build.secondary_rune_id == -1
    assert build.spell1_id == 4


def test_load_missing_file_returns_false(tmp_path):
    assert not HistoricalDataset().load_historical_matches(str(tmp_path / "missing.csv"))


def test_load_file_with_no_valid_rows_returns_false(tmp_path):
    path = write_csv(tmp_path / "matches.csv", [make_row(1, team0Win="False")])
    dataset = HistoricalDataset()
    assert not dataset.load_historical_matches(path)
    assert dataset.records == []
