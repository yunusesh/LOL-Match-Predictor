from fastapi.testclient import TestClient

from api.app import create_app
from random_forest.feature_vector import FeatureVector
from random_forest.prediction_result import PredictionResult
from random_forest.team_side import TeamSide

ROLES = ["TOP", "JUNGLE", "MID", "BOTTOM", "SUPPORT"]  # the frontend's spelling
CHAMPIONS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 100, 101]


class MockModel:
    """Blue is losing at 0.40, unless champion 100 is on the board."""

    def predict(self, feature_vector: FeatureVector) -> PredictionResult:
        blue = 0.60 if 100.0 in feature_vector.features[::5] else 0.40
        side = TeamSide.BLUE if blue > 0.5 else TeamSide.RED
        return PredictionResult(side, max(blue, 1 - blue), blue, 1 - blue)


client = TestClient(create_app(MockModel(), CHAMPIONS))


def draft(picks: int = 10, **extra) -> dict:
    """A draft in the frontend's shape: no runes or spells, `picks` champions chosen."""
    slots = [
        {
            "slotId": i % 5 + 1,
            "role": ROLES[i % 5],
            "championId": i + 1 if i < picks else None,
            "build": {"primaryRuneId": None, "secondaryRuneId": None,
                      "spell1Id": None, "spell2Id": None},
        }
        for i in range(10)
    ]
    return {"blueTeam": slots[:5], "redTeam": slots[5:], "bans": [], **extra}


def test_predict_accepts_frontend_draft():
    response = client.post("/api/predict", json=draft(picks=3))
    assert response.status_code == 200
    assert response.json()["blueWinProbability"] == 0.40
    assert response.json()["predictedOutcome"] == "RED"


def test_recommendations():
    body = client.post("/api/recommendations?limit=3", json=draft(team="BLUE")).json()
    assert body["recoveryFound"] and not body["alreadyWinning"]
    assert body["totalFound"] == 5  # champion 100 into any Blue slot; no builds to swap
    assert len(body["recommendations"]) == 3
    first = body["recommendations"][0]
    assert first["type"] == "CHAMPION_SWAP"
    assert (first["recommendedValue"], first["winProbability"]) == (100, 0.60)


def test_recommendations_for_winning_team():
    body = client.post("/api/recommendations", json=draft(team="RED")).json()
    assert body["alreadyWinning"] and body["recommendations"] == []


def test_optimal_bot_picks_best_champion():
    request = draft(picks=4, mode="OPTIMAL", team="BLUE", slotId=5)
    response = client.post("/api/bot/pick", json=request)
    body = response.json()
    assert (body["championId"], body["action"]) == (100, "PICK")
    assert None not in body["build"].values()


def test_random_bot_ban_is_available():
    request = draft(picks=4, mode="RANDOM", team="RED")
    request["bans"] = [100, 101]
    body = client.post("/api/bot/pick", json=request).json()
    assert body["action"] == "BAN"
    assert body["championId"] in {5, 6, 7, 8, 9, 10}


def test_bot_rejects_filled_slot():
    request = draft(picks=4, mode="RANDOM", team="BLUE", slotId=1)
    assert client.post("/api/bot/pick", json=request).status_code == 422


def test_invalid_draft_is_rejected():
    request = draft()
    request["blueTeam"][1]["championId"] = 1  # picked twice
    assert client.post("/api/predict", json=request).status_code == 422


def test_optimal_bot_ban_ignores_empty_slots():
    class Counting(MockModel):
        calls = 0

        def predict(self, feature_vector: FeatureVector) -> PredictionResult:
            Counting.calls += 1
            return super().predict(feature_vector)

    local = TestClient(create_app(Counting(), CHAMPIONS))
    request = draft(picks=4, mode="OPTIMAL", team="BLUE")
    assert local.post("/api/bot/pick", json=request).json()["action"] == "BAN"
    assert Counting.calls == 0


def test_practice_draft_from_first_ban_to_last_pick():
    local = TestClient(create_app(MockModel(), list(range(1, 31))))
    body = local.post("/api/drafts").json()
    url = f"/api/drafts/{body['draft']['id']}"
    assert body["draft"]["turn"] == {"team": "BLUE", "action": "BAN"}
    assert body["draft"]["blueTeam"][2]["role"] == "MID"

    for champion in range(1, 11):
        body = local.post(f"{url}/actions", json={"championId": champion}).json()
    assert body["draft"]["turn"] == {"team": "BLUE", "action": "PICK"}

    body = local.post(f"{url}/actions", json={"championId": 11, "slotId": 3}).json()
    assert body["draft"]["blueTeam"][2]["championId"] == 11
    assert body["draft"]["blueTeam"][2]["pickOrder"] == 1
    assert local.post(f"{url}/actions", json={"championId": 11}).status_code == 422

    while not body["draft"]["isComplete"]:
        response = local.post(f"{url}/bot", json={"mode": "RANDOM"})
        assert response.status_code == 200
        body = response.json()
    assert body["draft"]["turn"] is None and len(body["draft"]["unavailable"]) == 20
    assert local.get(url).json()["draft"] == body["draft"]


def test_editing_runes_keeps_the_turn_order():
    local = TestClient(create_app(MockModel(), list(range(1, 31))))
    body = local.post("/api/drafts").json()
    url = f"/api/drafts/{body['draft']['id']}"
    for champion in range(1, 12):
        body = local.post(f"{url}/actions", json={"championId": champion}).json()

    edited = body["draft"]
    edited["blueTeam"][0]["build"]["spell1Id"] = 4
    body = local.put(url, json=edited).json()
    assert body["draft"]["blueTeam"][0]["build"]["spell1Id"] == 4
    assert body["draft"]["blueTeam"][0]["pickOrder"] == 1
    assert body["draft"]["currentTurn"] == 2
    assert body["draft"]["turn"] == {"team": "RED", "action": "PICK"}


def test_unknown_draft_is_404():
    assert client.get("/api/drafts/999").status_code == 404
