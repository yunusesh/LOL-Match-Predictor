from dataclasses import dataclass

from .ai_mode import AIMode
from .current_draft_state import CurrentDraftState


@dataclass
class AIDraftBot:
    mode: AIMode

    def request_pick_or_ban(self, draft: CurrentDraftState) -> int:
        raise NotImplementedError

    def choose_random_valid_candidate(self, valid: list) -> int:
        raise NotImplementedError

    def choose_best_candidate(self, candidates: list, draft: CurrentDraftState) -> int:
        raise NotImplementedError
