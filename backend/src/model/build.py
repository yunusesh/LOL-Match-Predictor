from dataclasses import dataclass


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
