from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional

from .feature_encoder import FIELDS_PER_SLOT, ROLES, SLOTS_PER_TEAM, encode_match
from .feature_vector import FeatureVector
from .team_side import TeamSide

if TYPE_CHECKING:
    from .historical_dataset import HistoricalDataset

TOTAL_SLOTS = 2 * SLOTS_PER_TEAM
# Each slot gets a champion rate, a champion + runes rate and a champion + spells rate.
WIN_RATE_COUNT = 3 * TOTAL_SLOTS
NEUTRAL_RATE = 0.5
EMPTY_ID = -1

# Smoothing counts as extra games, so rare picks don't get extreme rates. Champions
# are pulled toward 50%, and setups toward their champion's own rate.
CHAMPION_SMOOTHING_GAMES = 20
SETUP_SMOOTHING_GAMES = 100

ChampionKey = tuple[str, int]
SetupKey = tuple[str, int, int, int]


@dataclass
class ChampionWinRates:
    champion_rates: dict[ChampionKey, float] = field(default_factory=dict)
    rune_rates: dict[SetupKey, float] = field(default_factory=dict)
    spell_rates: dict[SetupKey, float] = field(default_factory=dict)

    @classmethod
    def from_dataset(cls, data: HistoricalDataset) -> ChampionWinRates:
        # One (games, wins) pair of counters each for champions, runes and spells.
        counts = [(Counter(), Counter()) for _ in range(3)]
        for match in data.records:
            vector = encode_match(match)
            for position in range(TOTAL_SLOTS):
                side = TeamSide.BLUE if position < SLOTS_PER_TEAM else TeamSide.RED
                won = match.winner == side
                for (games, wins), key in zip(counts, _slot_keys(vector, position)):
                    if key is not None:
                        games[key] += 1
                        wins[key] += won

        (champion_games, champion_wins), runes, spells = counts
        champion_rates = {
            key: _smooth(champion_wins[key], games, NEUTRAL_RATE, CHAMPION_SMOOTHING_GAMES)
            for key, games in champion_games.items()
        }
        rune_rates, spell_rates = (
            {
                key: _smooth(wins[key], count, champion_rates[key[:2]], SETUP_SMOOTHING_GAMES)
                for key, count in games.items()
            }
            for games, wins in (runes, spells)
        )
        return cls(champion_rates, rune_rates, spell_rates)

    def add_to(self, vector: FeatureVector) -> FeatureVector:
        champions, runes, spells = [], [], []
        for position in range(TOTAL_SLOTS):
            champion_key, rune_key, spell_key = _slot_keys(vector, position)
            champion_rate = self.champion_rates.get(champion_key, NEUTRAL_RATE)
            champions.append(champion_rate)
            runes.append(self.rune_rates.get(rune_key, champion_rate))
            spells.append(self.spell_rates.get(spell_key, champion_rate))
        return FeatureVector(vector.features + champions + runes + spells)


def _slot_keys(
    vector: FeatureVector, position: int
) -> tuple[Optional[ChampionKey], Optional[SetupKey], Optional[SetupKey]]:
    """Lookup keys for a slot's champion, runes and spells; None where not chosen yet."""
    start = position * FIELDS_PER_SLOT
    champion, primary, secondary, spell1, spell2 = (
        int(value) for value in vector.features[start:start + FIELDS_PER_SLOT]
    )
    if champion == EMPTY_ID:
        return None, None, None
    champion_key = (ROLES[position % SLOTS_PER_TEAM], champion)
    rune_key = None if EMPTY_ID in (primary, secondary) else (*champion_key, primary, secondary)
    # Spell order is only a key binding, so both orders share one key.
    spells = sorted((spell1, spell2))
    spell_key = None if EMPTY_ID in spells else (*champion_key, *spells)
    return champion_key, rune_key, spell_key


def _smooth(wins: int, games: int, prior: float, prior_games: int) -> float:
    return (wins + prior_games * prior) / (games + prior_games)
