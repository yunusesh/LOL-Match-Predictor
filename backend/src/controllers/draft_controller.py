from model.current_draft_state import CurrentDraftState


class DraftController:
    def initialize_draft(self, turn_order: list) -> CurrentDraftState:
        raise NotImplementedError

    def update_draft(self, draft: CurrentDraftState) -> None:
        raise NotImplementedError

    def validate_selection(self, draft: CurrentDraftState, slot_id: int) -> bool:
        raise NotImplementedError

    def process_pick_or_ban(self, draft: CurrentDraftState, champion_id: int) -> None:
        raise NotImplementedError

    def get_draft_state(self, draft_id: int) -> CurrentDraftState:
        raise NotImplementedError
