"""Draft rules and practice-mode state.

Rules (see backend/API.md):
- All 10 bans first, alternating, then picks in snake order B R R B B R R B B R.
- On its pick turn a team may fill any of its open roles.
- Turn order only binds process_pick_or_ban; update_draft allows free editing.
- Drafts live in memory and are lost when the process stops.

`current_turn` is the number of the next pick (1-10, 11 when complete), matching
the test plan's D2 (currentTurn 7 after six picks). It is 0 while banning.
"""

import copy
from dataclasses import dataclass
from typing import Collection, Optional, Sequence

from model.ai_draft_bot import AIDraftBot
from model.build import Build
from model.current_draft_state import CurrentDraftState
from model.draft_slot import DraftSlot
from random_forest.feature_encoder import EMPTY, ROLES, encode_slots
from random_forest.team_side import TeamSide

EMPTY_ID = int(EMPTY)
BAN_TURN = 0
UNASSIGNED = -1  # pick_order of a slot nobody has picked yet; never equals a turn
PICKS_PER_DRAFT = 10
BANS_PER_DRAFT = 10


@dataclass(frozen=True)
class Turn:
    team: TeamSide
    is_ban: bool


_B, _R = TeamSide.BLUE, TeamSide.RED
DEFAULT_TURN_ORDER: tuple[Turn, ...] = tuple(
    [Turn(team, True) for team in (_B, _R) * (BANS_PER_DRAFT // 2)]
    + [Turn(team, False) for team in (_B, _R, _R, _B, _B, _R, _R, _B, _B, _R)]
)


class DraftController:
    def __init__(self, champion_ids: Optional[Collection[int]] = None) -> None:
        # Not in the UML stub. When given, unknown champion IDs are rejected.
        self.champion_ids = None if champion_ids is None else frozenset(champion_ids)
        self._drafts: dict[int, CurrentDraftState] = {}
        self._turn_orders: dict[int, tuple[Turn, ...]] = {}
        self._next_id = 1

    # ------------------------------------------------------------------ public

    def initialize_draft(self, turn_order: Sequence[Turn] = DEFAULT_TURN_ORDER) -> CurrentDraftState:
        order = tuple(turn_order)
        for team in TeamSide:
            if sum(t.team == team and not t.is_ban for t in order) > len(ROLES):
                raise ValueError(f"The turn order gives {team.value} more than 5 picks")
        draft = CurrentDraftState(
            id=self._next_id,
            current_turn=BAN_TURN,
            red_team=_empty_team(TeamSide.RED),
            blue_team=_empty_team(TeamSide.BLUE),
        )
        self._next_id += 1
        self._turn_orders[draft.id] = order
        self._sync_turn(draft, order)
        self._drafts[draft.id] = copy.deepcopy(draft)
        return draft

    def update_draft(self, draft: CurrentDraftState) -> None:
        """Save a freely edited draft (any slot, any order); reject impossible ones."""
        self.check_draft(draft)
        order = self._turn_orders.setdefault(draft.id, DEFAULT_TURN_ORDER)
        picks = _picked(draft)
        draft.unavailable = list(draft.bans) + picks
        draft.is_complete = len(picks) == PICKS_PER_DRAFT
        self._sync_turn(draft, order)
        self._next_id = max(self._next_id, draft.id + 1)
        self._drafts[draft.id] = copy.deepcopy(draft)

    def validate_selection(
        self, draft: CurrentDraftState, slot_id: int, champion_id: Optional[int] = None
    ) -> bool:
        """Can the current turn act on this slot (and champion, if given)?

        slot_id is ignored on ban turns, which fill no slot.
        """
        turn = self.current_turn_of(draft)
        if turn is None:
            return False
        if champion_id is not None and self._champion_problem(draft, champion_id) is not None:
            return False
        return turn.is_ban or any(s.slot_id == slot_id for s in _open_slots(draft, turn.team))

    def process_pick_or_ban(
        self,
        draft: CurrentDraftState,
        champion_id: int,
        slot_id: Optional[int] = None,
        build: Optional[Build] = None,
    ) -> None:
        """Apply the current turn to `draft` and save it; raise ValueError if illegal.

        slot_id (not in the UML stub) says which role the team is filling. If left
        out, the team's first open role from Top to Support is used. build (also not
        in the stub) sets the pick's runes and spells; they start unselected without it.
        """
        turn = self.current_turn_of(draft)
        if turn is None:
            raise ValueError("The draft is complete, or no longer follows the turn order")
        problem = self._champion_problem(draft, champion_id)
        if problem is not None:
            raise ValueError(problem)

        if turn.is_ban:
            draft.bans.append(champion_id)
        else:
            slot = _choose_slot(draft, turn.team, slot_id)
            slot.champion_id = champion_id
            # Without a build they start unselected and are set later via update_draft.
            slot.build = copy.copy(build) or Build(EMPTY_ID, EMPTY_ID, EMPTY_ID, EMPTY_ID)
            slot.is_locked = True
            slot.pick_order = draft.current_turn
        self.update_draft(draft)

    def request_pick_or_ban(
        self, draft: CurrentDraftState, bot: AIDraftBot, slot_id: Optional[int] = None
    ) -> int:
        """Ask the bot for this turn's champion without changing the draft.

        Pass the answer (and the same slot_id) to process_pick_or_ban.
        """
        turn = self.current_turn_of(draft)
        if turn is None:
            raise ValueError("The draft is complete, or no longer follows the turn order")
        if bot.team is not None and bot.team != turn.team:
            raise ValueError(f"It is {turn.team.value}'s turn, not the bot's")
        return bot.request_pick_or_ban(self._bot_view(draft, turn, slot_id))

    def request_build(
        self,
        draft: CurrentDraftState,
        bot: AIDraftBot,
        champion_id: int,
        slot_id: Optional[int] = None,
    ) -> Optional[Build]:
        """The bot's runes and spells for its champion; None on a ban turn."""
        turn = self.current_turn_of(draft)
        if turn is None or turn.is_ban:
            return None
        return bot.choose_build(champion_id, self._bot_view(draft, turn, slot_id))

    def get_draft_state(self, draft_id: int) -> CurrentDraftState:
        """A copy of the saved draft; raise KeyError if there is none."""
        return copy.deepcopy(self._drafts[draft_id])

    def current_turn_of(self, draft: CurrentDraftState) -> Optional[Turn]:
        """Whose turn it is, or None if complete or edited out of turn order."""
        order = self._turn_orders.get(draft.id, DEFAULT_TURN_ORDER)
        position = len(draft.bans) + len(_picked(draft))
        if position >= len(order):
            return None
        done = order[:position]
        if len(draft.bans) != sum(t.is_ban for t in done):
            return None
        for team, slots in ((TeamSide.BLUE, draft.blue_team), (TeamSide.RED, draft.red_team)):
            filled = sum(s.champion_id != EMPTY_ID for s in slots)
            if filled != sum(t.team == team and not t.is_ban for t in done):
                return None
        return order[position]

    @staticmethod
    def check_draft(draft: CurrentDraftState) -> None:
        """Raise ValueError for a board that could not exist."""
        for team in (draft.blue_team, draft.red_team):
            if len({slot.slot_id for slot in team}) != len(team):
                raise ValueError("Two slots on the same team share a slotId")
        encode_slots(draft.blue_team, draft.red_team)  # rejects bad or repeated roles
        picks = _picked(draft)
        if len(set(picks)) != len(picks) or set(picks) & set(draft.bans):
            raise ValueError("A champion is picked twice, or is both picked and banned")
        if len(set(draft.bans)) != len(draft.bans):
            raise ValueError("A champion is banned twice")

    # ----------------------------------------------------------------- helpers

    @staticmethod
    def _bot_view(
        draft: CurrentDraftState, turn: Turn, slot_id: Optional[int]
    ) -> CurrentDraftState:
        """A copy of the draft as the bot needs to see it."""
        view = copy.deepcopy(draft)
        view.unavailable = list(draft.bans) + _picked(draft)
        if not turn.is_ban:
            # The bot finds the slot it is filling by pick_order.
            _choose_slot(view, turn.team, slot_id).pick_order = view.current_turn
        return view

    def _champion_problem(self, draft: CurrentDraftState, champion_id: int) -> Optional[str]:
        if champion_id <= 0 or (
            self.champion_ids is not None and champion_id not in self.champion_ids
        ):
            return f"Unknown champion {champion_id}"
        if champion_id in draft.bans or champion_id in _picked(draft):
            return f"Champion {champion_id} is unavailable"
        return None

    def _sync_turn(self, draft: CurrentDraftState, order: tuple[Turn, ...]) -> None:
        self._turn_orders[draft.id] = order
        turn = self.current_turn_of(draft)
        if turn is not None:
            draft.current_turn = BAN_TURN if turn.is_ban else len(_picked(draft)) + 1
        elif draft.is_complete:
            draft.current_turn = PICKS_PER_DRAFT + 1


def _empty_team(team: TeamSide) -> list[DraftSlot]:
    return [
        DraftSlot(
            slot_id=number,
            team=team,
            role=role,
            champion_id=EMPTY_ID,
            build=None,
            is_ban=False,
            is_locked=False,
            pick_order=UNASSIGNED,
        )
        for number, role in enumerate(ROLES, start=1)
    ]


def _picked(draft: CurrentDraftState) -> list[int]:
    return [s.champion_id for s in draft.blue_team + draft.red_team if s.champion_id != EMPTY_ID]


def _open_slots(draft: CurrentDraftState, team: TeamSide) -> list[DraftSlot]:
    slots = draft.blue_team if team == TeamSide.BLUE else draft.red_team
    return sorted((s for s in slots if s.champion_id == EMPTY_ID), key=lambda s: s.slot_id)


def _choose_slot(draft: CurrentDraftState, team: TeamSide, slot_id: Optional[int]) -> DraftSlot:
    for slot in _open_slots(draft, team):
        if slot_id is None or slot.slot_id == slot_id:
            return slot
    raise ValueError(f"Slot {slot_id} is not an open {team.value} slot")
