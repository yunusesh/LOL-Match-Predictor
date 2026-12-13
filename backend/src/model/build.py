from dataclasses import dataclass

DEFAULT_RUNE_TREE_IDS: tuple[int, ...] = (8000, 8100, 8200, 8300, 8400)
DEFAULT_SPELL_IDS: tuple[int, ...] = (1, 3, 4, 6, 7, 11, 12, 14, 21)
SMITE_ID = 11


@dataclass(slots=True)
class Build:
    primary_rune_id: int
    secondary_rune_id: int
    spell1_id: int
    spell2_id: int

    def set_primary_rune_id(self, rune_id: int) -> None:
        self.primary_rune_id = rune_id

    def set_secondary_rune_id(self, rune_id: int) -> None:
        self.secondary_rune_id = rune_id

    def set_spell1_id(self, spell_id: int) -> None:
        self.spell1_id = spell_id

    def set_spell2_id(self, spell_id: int) -> None:
        self.spell2_id = spell_id

    def get_build(self) -> str:
        return (
            f"Runes {self.primary_rune_id}/{self.secondary_rune_id} | "
            f"Spells {self.spell1_id}/{self.spell2_id}"
        )
