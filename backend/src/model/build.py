from dataclasses import dataclass


@dataclass
class Build:
    primary_rune_id: int
    secondary_rune_id: int
    spell1_id: int
    spell2_id: int

    def set_primary_rune_id(self, rune_id: int) -> None:
        raise NotImplementedError

    def set_secondary_rune_id(self, rune_id: int) -> None:
        raise NotImplementedError

    def set_spell1_id(self, spell_id: int) -> None:
        raise NotImplementedError

    def set_spell2_id(self, spell_id: int) -> None:
        raise NotImplementedError

    def get_build(self) -> str:
        raise NotImplementedError
