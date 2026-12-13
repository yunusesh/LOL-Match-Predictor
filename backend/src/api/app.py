"""HTTP API for the draft predictor.

Run from the project root:
    uvicorn api.app:load_app --factory --app-dir backend/src --port 8000 --reload

/api/predict, /api/recommendations and /api/bot/pick are stateless: the client sends
the whole draft. /api/drafts keeps drafts on the server. See backend/API.md.
"""

import os
import threading
from pathlib import Path
from typing import Literal, Optional, Protocol, Sequence

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from controllers.draft_controller import UNASSIGNED, DraftController
from controllers.prediction_controller import PredictionController
from controllers.recommendation_controller import RecommendationController, StaticCatalog
from model.ai_draft_bot import AIDraftBot
from model.ai_mode import AIMode
from model.build import Build
from model.current_draft_state import CurrentDraftState
from model.draft_slot import DraftSlot
from random_forest.feature_encoder import normalize_role
from random_forest.feature_vector import FeatureVector
from random_forest.prediction_result import PredictionResult
from random_forest.random_forest import RandomForest
from random_forest.team_side import TeamSide

DEFAULT_MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "random_forest.pkl"
FRONTEND_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
EMPTY = -1
ROLE_ALIASES = {"MID": "Middle"}  # the frontend's spelling
FRONTEND_ROLES = {"Middle": "MID"}


class Model(Protocol):
    def predict(self, feature_vector: FeatureVector) -> PredictionResult: ...


# ------------------------------------------------------------- request bodies
# Field names match the frontend's draft object. null means "not selected".


class BuildIn(BaseModel):
    primaryRuneId: Optional[int] = None
    secondaryRuneId: Optional[int] = None
    spell1Id: Optional[int] = None
    spell2Id: Optional[int] = None


class SlotIn(BaseModel):
    slotId: int = Field(ge=1, le=5)
    role: str
    championId: Optional[int] = None
    build: Optional[BuildIn] = None
    isLocked: bool = False
    pickOrder: Optional[int] = None


class DraftIn(BaseModel):
    blueTeam: list[SlotIn] = Field(max_length=5)
    redTeam: list[SlotIn] = Field(max_length=5)
    bans: list[int] = Field(default_factory=list)


class RecommendationRequest(DraftIn):
    team: TeamSide = TeamSide.BLUE  # who is asking for help


class BotRequest(DraftIn):
    mode: AIMode
    team: TeamSide  # the side the bot drafts for
    slotId: Optional[int] = None  # the slot being picked; null means a ban turn


class ActionRequest(BaseModel):
    championId: int
    slotId: Optional[int] = None  # role being filled; ignored on ban turns


class DraftBotRequest(BaseModel):
    mode: AIMode
    slotId: Optional[int] = None


# ----------------------------------------------------------------- conversion


def _value(number: Optional[int]) -> int:
    return EMPTY if number is None else number


def _to_slot(slot: SlotIn, team: TeamSide) -> DraftSlot:
    role = normalize_role(ROLE_ALIASES.get(slot.role.upper(), slot.role))
    if role is None:
        raise ValueError(f"Unknown role: {slot.role!r}")
    champion_id = _value(slot.championId)
    build = None
    if champion_id != EMPTY:
        picked = slot.build or BuildIn()
        build = Build(
            _value(picked.primaryRuneId),
            _value(picked.secondaryRuneId),
            _value(picked.spell1Id),
            _value(picked.spell2Id),
        )
    return DraftSlot(
        slot_id=slot.slotId,
        team=team,
        role=role,
        champion_id=champion_id,
        build=build,
        is_ban=False,
        is_locked=slot.isLocked,
        pick_order=slot.pickOrder or UNASSIGNED,
    )


def _to_state(draft: DraftIn) -> CurrentDraftState:
    blue = [_to_slot(slot, TeamSide.BLUE) for slot in draft.blueTeam]
    red = [_to_slot(slot, TeamSide.RED) for slot in draft.redTeam]
    picks = [slot.champion_id for slot in blue + red if slot.champion_id != EMPTY]
    state = CurrentDraftState(
        id=0,
        current_turn=0,
        red_team=red,
        blue_team=blue,
        unavailable=draft.bans + picks,
        bans=list(draft.bans),
        is_complete=len(picks) == 10,
    )
    DraftController.check_draft(state)
    return state


def _or_none(number: int) -> Optional[int]:
    return None if number == EMPTY else number


def _build_out(build: Build) -> dict:
    return {
        "primaryRuneId": _or_none(build.primary_rune_id),
        "secondaryRuneId": _or_none(build.secondary_rune_id),
        "spell1Id": _or_none(build.spell1_id),
        "spell2Id": _or_none(build.spell2_id),
    }


def _slot_out(slot: DraftSlot) -> dict:
    return {
        "slotId": slot.slot_id,
        "team": slot.team.value,
        "role": FRONTEND_ROLES.get(slot.role, slot.role.upper()),
        "championId": _or_none(slot.champion_id),
        "build": _build_out(slot.build or Build(EMPTY, EMPTY, EMPTY, EMPTY)),
        "isBan": slot.is_ban,
        "isLocked": slot.is_locked,
        "pickOrder": slot.pick_order if slot.pick_order > 0 else None,
    }


def _probabilities(result: PredictionResult) -> dict:
    return {
        "predictedOutcome": result.predicted_outcome.value,
        "confidenceScore": result.confidence_score,
        "blueWinProbability": result.blue_win_probability,
        "redWinProbability": result.red_win_probability,
    }


# ------------------------------------------------------------------------ app


def create_app(model: Model, champion_ids: Sequence[int]) -> FastAPI:
    app = FastAPI(title="LoL Match Predictor")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=FRONTEND_ORIGINS,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    catalog = StaticCatalog(champion_ids=tuple(champion_ids))
    predictor = PredictionController(model)

    drafts = DraftController(champion_ids)
    lock = threading.Lock()  # requests run in parallel threads

    def saved(draft_id: int) -> CurrentDraftState:
        try:
            return drafts.get_draft_state(draft_id)
        except KeyError as error:
            raise HTTPException(status_code=404, detail=f"No draft {draft_id}") from error

    def draft_out(draft: CurrentDraftState) -> dict:
        turn = drafts.current_turn_of(draft)
        return {
            "draft": {
                "id": draft.id,
                "currentTurn": draft.current_turn,
                "turn": None if turn is None
                else {"team": turn.team.value, "action": "BAN" if turn.is_ban else "PICK"},
                "isComplete": draft.is_complete,
                "bans": draft.bans,
                "unavailable": draft.unavailable,
                "blueTeam": [_slot_out(slot) for slot in draft.blue_team],
                "redTeam": [_slot_out(slot) for slot in draft.red_team],
            },
            "prediction": _probabilities(predictor.refresh_prediction(draft)),
        }

    def state(draft: DraftIn) -> CurrentDraftState:
        try:
            return _to_state(draft)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    @app.post("/api/predict")
    def predict(request: DraftIn) -> dict:
        return _probabilities(predictor.refresh_prediction(state(request)))

    @app.post("/api/recommendations")
    def recommendations(
        request: RecommendationRequest, limit: int = Query(10, ge=1, le=100)
    ) -> dict:
        draft = state(request)
        controller = RecommendationController(model, catalog, request.team)
        plan = controller.get_recovery_plan(draft)
        key = "blueWinProbability" if request.team == TeamSide.BLUE else "redWinProbability"
        items = []
        for adjustment in plan.recommendations[:limit]:
            updated = controller.apply_recommendation(draft, adjustment)
            items.append(
                {
                    "rank": adjustment.rank,
                    "type": adjustment.type.value,
                    "targetSlotId": adjustment.target_slot_id,
                    "field": adjustment.build_field,
                    "originalValue": int(adjustment.original_value),
                    "recommendedValue": int(adjustment.recommended_value),
                    "winProbability": _probabilities(predictor.predict_draft_outcome(updated))[key],
                }
            )
        return {
            "team": request.team.value,
            "currentWinProbability": plan.current_outcome,
            "alreadyWinning": plan.current_outcome >= 0.5,
            "recoveryFound": plan.recovery_found,
            "totalFound": len(plan.recommendations),
            "recommendations": items,
        }

    @app.post("/api/bot/pick")
    def bot_pick(request: BotRequest) -> dict:
        draft = state(request)
        action: Literal["PICK", "BAN"] = "BAN"
        for other in draft.blue_team + draft.red_team:
            other.pick_order = UNASSIGNED
        if request.slotId is not None:
            team = draft.blue_team if request.team == TeamSide.BLUE else draft.red_team
            slot = next((s for s in team if s.slot_id == request.slotId), None)
            if slot is None or slot.champion_id != EMPTY:
                raise HTTPException(status_code=422, detail="slotId must be an empty slot")
            # The bot finds its slot by pick order; mark this one as the current turn.
            draft.current_turn = slot.pick_order = 1
            action = "PICK"
        bot = AIDraftBot(
            request.mode, team=request.team, model=model, champion_pool=list(champion_ids)
        )
        try:
            champion_id = bot.request_pick_or_ban(draft)
            build = bot.choose_build(champion_id, draft) if action == "PICK" else None
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        return {
            "championId": champion_id,
            "action": action,
            "build": None if build is None else _build_out(build),
        }

    @app.post("/api/drafts", status_code=201)
    def new_draft() -> dict:
        with lock:
            return draft_out(drafts.initialize_draft())

    @app.get("/api/drafts/{draft_id}")
    def get_draft(draft_id: int) -> dict:
        return draft_out(saved(draft_id))

    @app.put("/api/drafts/{draft_id}")
    def edit_draft(draft_id: int, request: DraftIn) -> dict:
        draft = state(request)
        with lock:
            draft.id, draft.current_turn = draft_id, saved(draft_id).current_turn
            drafts.update_draft(draft)
        return draft_out(draft)

    @app.post("/api/drafts/{draft_id}/actions")
    def take_turn(draft_id: int, request: ActionRequest) -> dict:
        with lock:
            draft = saved(draft_id)
            try:
                drafts.process_pick_or_ban(draft, request.championId, request.slotId)
            except ValueError as error:
                raise HTTPException(status_code=422, detail=str(error)) from error
        return draft_out(draft)

    @app.post("/api/drafts/{draft_id}/bot")
    def bot_turn(draft_id: int, request: DraftBotRequest) -> dict:
        bot = AIDraftBot(request.mode, model=model, champion_pool=list(champion_ids))
        with lock:
            draft = saved(draft_id)
            try:
                champion_id = drafts.request_pick_or_ban(draft, bot, request.slotId)
                build = drafts.request_build(draft, bot, champion_id, request.slotId)
                drafts.process_pick_or_ban(draft, champion_id, request.slotId, build)
            except ValueError as error:
                raise HTTPException(status_code=422, detail=str(error)) from error
        return {"championId": champion_id, **draft_out(draft)}

    return app


def load_app() -> FastAPI:
    """Build the app around the trained model (MODEL_PATH overrides its location)."""
    path = os.environ.get("MODEL_PATH", str(DEFAULT_MODEL_PATH))
    forest = RandomForest(model_version="", tree_count=1)
    # Loading unpickles the file, so only point this at model files you created.
    if not forest.load_model(path) or forest.win_rates is None:
        raise RuntimeError(f"No usable model at {path}; run backend/scripts/train_model.py first")
    champions = sorted({champion for _, champion in forest.win_rates.champion_rates})
    return create_app(forest, champions)
