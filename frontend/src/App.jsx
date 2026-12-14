import { useState, useEffect, useRef } from "react";
import { getChampions, getRunes, getSummonerSpells } from "./services/dataDragon";
import TeamPanel from "./components/TeamPanel";
import ChampionGrid from "./components/ChampionGrid";
import { predictDraft } from "./services/api";
import { createDraft } from "./services/api";
import { takeDraftTurn } from "./services/api";
import { takeBotTurn } from "./services/api";
import { updateDraftSession } from "./services/api";
import PredictionBar from "./components/PredictionBar";
import BuildSelector from "./components/BuildSelector";
import RecommendationPanel from "./components/RecommendationPanel";
import DraftControls from "./components/DraftControls";
import AIPracticeSetup from "./components/AIPracticeSetup";
import BanPanel from "./components/BanPanel";
import DraftSummary from "./components/DraftSummary";

import "./App.css";

const roles = [
  "TOP",
  "JUNGLE",
  "MID",
  "BOTTOM",
  "SUPPORT"
];

function createTeam(team) {
  return roles.map((role, index) => ({
    slotId: index + 1,
    team: team,
    role: role,
    championId: null,
    champion: null,
    build: {
      primaryRuneId: null,
      secondaryRuneId: null,
      spell1Id: null,
      spell2Id: null
    },
    isBan: false,
    isLocked: false,
    pickOrder: null
  }));
}

function resolveTeamChampions(slots, champions) {
  return slots.map((slot) => ({
    ...slot,
    champion: champions.find(
      (champion) =>
        Number(champion.id) === Number(slot.championId)
    ) || null
  }));
}

function createDraftUpdatePayload(draft) {
  function formatTeam(slots) {
    return slots.map((slot) => ({
      slotId: slot.slotId,
      role: slot.role,
      championId: slot.championId,
      build: {
        primaryRuneId: slot.build.primaryRuneId,
        secondaryRuneId: slot.build.secondaryRuneId,
        spell1Id: slot.build.spell1Id,
        spell2Id: slot.build.spell2Id
      },
      isLocked: slot.isLocked,
      pickOrder: slot.pickOrder
    }));
  }

  return {
    blueTeam: formatTeam(draft.blueTeam),
    redTeam: formatTeam(draft.redTeam),
    bans: draft.bans || []
  };
}

function App() {

  const [runes, setRunes] = useState([]);
  const [spells, setSpells] = useState([]);
  const [buildError, setBuildError] = useState(null);
  const [prediction, setPrediction] = useState(null);
  const [predictionLoading, setPredictionLoading] = useState(false);
  const [predictionError, setPredictionError] = useState(null);
  const [draftMode, setDraftMode] = useState("MANUAL");
  const [aiMode, setAiMode] = useState("RANDOM");
  const [playerTeam, setPlayerTeam] = useState("BLUE");
  const [aiStarted, setAiStarted] = useState(false);
  const [draftId, setDraftId] = useState(null);
  const [currentTurn, setCurrentTurn] = useState(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState(null);
  const botRequestInProgress = useRef(false);
  const buildRequestInProgress = useRef(false);
  const [champions, setChampions] = useState([]);
  const [championsLoading, setChampionsLoading] = useState(true);
  const [championsError, setChampionsError] = useState(null);

  async function handleStartAIDraft() {
    setAiLoading(true);
    setAiError(null);

    try {
      const data = await createDraft();

      setDraftId(data.draft.id);
      setDraft(data.draft);
      setCurrentTurn(data.draft.turn);
      setPrediction(data.prediction);
      setAiStarted(true);

      console.log("Draft session:", data.draft);
      console.log("Current turn:", data.draft.turn);
    } catch (error) {
      setAiError(error.message);
      console.error(error);
    } finally {
      setAiLoading(false);
    }
  }

  async function handlePlayerTurn(championId, slotId) {
    if (
      !aiStarted ||
      !draftId ||
      aiLoading ||
      buildRequestInProgress.current ||
      draft.isComplete ||
      currentTurn?.team !== playerTeam
    ) {
      return;
    }

    if (draft.unavailable.includes(championId)) {
      return;
    }

    setAiLoading(true);
    setAiError(null);

    try {
      const data = await takeDraftTurn(
        draftId,
        championId,
        slotId
      );

      setDraft(data.draft);
      setCurrentTurn(data.draft.turn);
      setPrediction(data.prediction);

      console.log("Updated draft:", data.draft);
    } catch (error) {
      setAiError(error.message);
      console.error(error);
    } finally {
      setAiLoading(false);
    }
  }

  useEffect(() => {
    async function loadBuildData() {
      try {
        const [runeData, spellData] = await Promise.all([
          getRunes(),
          getSummonerSpells()
        ]);

        setRunes(runeData);
        setSpells(spellData);
      } catch (err) {
        setBuildError(err.message);
      }
    }

    loadBuildData();
  }, []);

  const [draft, setDraft] = useState(() => ({
    blueTeam: createTeam("BLUE"),
    redTeam: createTeam("RED"),
    bans: []
  }));

  useEffect(() => {
    if (draftMode === "AI") {
      return;
    }

    let cancelled = false;

    const hasChampion = [
      ...draft.blueTeam,
      ...draft.redTeam
    ].some((slot) => slot.championId !== null);

    setPrediction(null);
    setPredictionError(null);

    if (!hasChampion) {
      setPredictionLoading(false);
      return;
    }

    setPredictionLoading(true);

    async function updatePrediction() {
      try {
        const result = await predictDraft(draft);

        if (!cancelled) {
          setPrediction(result);
        }
      } catch (err) {
        if (!cancelled) {
          setPredictionError("Unable to generate prediction.");
          console.error(err);
        }
      } finally {
        if (!cancelled) {
          setPredictionLoading(false);
        }
      }
    }

    const timer = setTimeout(updatePrediction, 250);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [draft, draftMode]);

  useEffect(() => {
    if (
      draftMode !== "AI" ||
      !aiStarted ||
      !draftId ||
      !currentTurn ||
      draft.isComplete ||
      buildRequestInProgress.current ||
      aiLoading ||
      aiError ||
      botRequestInProgress.current ||
      currentTurn.team === playerTeam
    ) {
      return;
    }

    async function handleBotTurn() {
      const botTeam =
        currentTurn.team === "BLUE"
          ? "blueTeam"
          : "redTeam";

      const nextSlot = draft[botTeam].find(
        (slot) =>
          slot.championId === null && !slot.isLocked
      );

      const slotId =
        currentTurn.action === "BAN"
          ? 0
          : nextSlot?.slotId;

      if (slotId == null) {
        setAiError("No available slot for AI selection");
        return;
      }

      botRequestInProgress.current = true;
      setAiLoading(true);
      setAiError(null);

      try {
        const data = await takeBotTurn(
          draftId,
          aiMode,
          slotId
        );

        setDraft(data.draft);
        setCurrentTurn(data.draft.turn);
        setPrediction(data.prediction);

        console.log("AI selected:", data.championId);
        console.log("Updated draft:", data.draft);

      } catch (error) {
        setAiError(error.message);
        console.error(error);
      } finally {
        botRequestInProgress.current = false;
        setAiLoading(false);
      }
    }

    handleBotTurn();

  }, [
    draftMode,
    aiStarted,
    draftId,
    currentTurn,
    playerTeam,
    aiMode,
    aiLoading,
    aiError,
    draft,
  ]);

  useEffect(() => {
    async function loadChampions() {
      try {
        const data = await getChampions();
        setChampions(data);
      } catch (err) {
        setChampionsError(err.message);
      } finally {
        setChampionsLoading(false);
      }
    }

    loadChampions();
  }, []);

  useEffect(() => {
    if (
      draftMode !== "AI" ||
      !aiStarted ||
      draft.isComplete ||
      currentTurn?.action !== "PICK" ||
      currentTurn?.team !== playerTeam
    ) {
      return;
    }

    const teamKey =
      playerTeam === "BLUE" ? "blueTeam" : "redTeam";

    const nextSlot = draft[teamKey].find(
      (slot) => slot.championId === null && !slot.isLocked
    );

    if (nextSlot) {
      setActiveSlot({
        team: teamKey,
        slotId: nextSlot.slotId
      });
    }
  }, [
    draft.currentTurn,
    draft.isComplete,
    draftMode,
    aiStarted,
    currentTurn,
    playerTeam
  ]);

  const [activeSlot, setActiveSlot] = useState({
    team: "blueTeam",
    slotId: 1
  });

  const currentSlot = resolveTeamChampions(
    draft[activeSlot.team],
    champions
  ).find(
    (slot) => slot.slotId === activeSlot.slotId
  );

  const selectedChampionIds = [
    ...draft.blueTeam,
    ...draft.redTeam
  ]
    .map((slot) => slot.championId)
    .filter((id) => id !== null);

  function handleChampionSelect(champion) {

    if (draftMode === "AI") {
      if (
        aiLoading ||
        !aiStarted ||
        draft.isComplete ||
        currentTurn?.team !== playerTeam ||
        draft.unavailable?.some(
          (id) => Number(id) === Number(champion.id)
        )
      ) {
        return;
      }

      // Handle ban phase
      if (currentTurn.action === "BAN") {
        handlePlayerTurn(Number(champion.id), 1);
        return;
      }

      // Handle pick phase
      const teamKey =
        playerTeam === "BLUE" ? "blueTeam" : "redTeam";

      if (activeSlot.team !== teamKey) {
        setAiError("Please select a slot on your own team.");
        return;
      }

      const slot = draft[teamKey].find(
        (slot) => slot.slotId === activeSlot.slotId
      );

      if (!slot || slot.isLocked || slot.championId !== null) {
        setAiError("Please select an empty champion slot.");
        return;
      }

      setAiError(null);

      handlePlayerTurn(
        Number(champion.id),
        activeSlot.slotId
      );
      if (selectedChampionIds.includes(champion.id)) {
        return;
      }
      return;
    }

    const updatedDraft = {
      ...draft,
      [activeSlot.team]: draft[activeSlot.team].map(
        (slot) =>
          slot.slotId === activeSlot.slotId
            ? {
              ...slot,
              championId: champion.id,
              champion: champion
            }
            : slot
      )
    };

    setDraft(updatedDraft);

    // Find the next empty slot.
    for (const team of ["blueTeam", "redTeam"]) {
      const nextSlot = updatedDraft[team].find(
        (slot) => slot.championId === null
      );

      if (nextSlot) {
        setActiveSlot({
          team: team,
          slotId: nextSlot.slotId
        });
        break;
      }
    }
  }

  async function handleBuildChange(field, value) {
    const oppositeFields = {
      primaryRuneId: "secondaryRuneId",
      secondaryRuneId: "primaryRuneId",
      spell1Id: "spell2Id",
      spell2Id: "spell1Id"
    };

    const isAI = draftMode === "AI";

    if (isAI) {
      if (
        !aiStarted ||
        !draftId ||
        aiLoading ||
        botRequestInProgress.current ||
        buildRequestInProgress.current
      ) {
        return;
      }

      const teamKey =
        playerTeam === "BLUE" ? "blueTeam" : "redTeam";

      if (activeSlot.team !== teamKey) {
        return;
      }
    }

    const slot = draft[activeSlot.team].find(
      (slot) => slot.slotId === activeSlot.slotId
    );

    if (!slot || !oppositeFields[field]) return;

    // Prevent duplicate rune paths or spells.
    if (
      value !== null &&
      slot.build[oppositeFields[field]] === value
    ) {
      return;
    }

    const updatedDraft = {
      ...draft,
      [activeSlot.team]: draft[activeSlot.team].map(
        (slot) =>
          slot.slotId === activeSlot.slotId
            ? {
              ...slot,
              build: {
                ...slot.build,
                [field]: value
              }
            }
            : slot
      )
    };

    // Manual mode only needs local state.
    if (!isAI) {
      setDraft(updatedDraft);
      return;
    }

    // AI mode synchronizes with the backend.
    buildRequestInProgress.current = true;
    setAiLoading(true);
    setBuildError(null);

    try {
      const payload = createDraftUpdatePayload(updatedDraft);

      const data = await updateDraftSession(
        draftId,
        payload
      );

      setDraft(data.draft);
      setPrediction(data.prediction);

      console.log("Build synchronized:", data.draft);
    } catch (error) {
      setBuildError(error.message);
      console.error("Build update failed:", error);
    } finally {
      buildRequestInProgress.current = false;
      setAiLoading(false);
    }
  }

  function handleApplyRecommendation(team, recommendation, champion) {
    const teamKey = team === "BLUE" ? "blueTeam" : "redTeam";

    const fieldMap = {
      primary_rune: "primaryRuneId",
      secondary_rune: "secondaryRuneId",
      spell1: "spell1Id",
      spell2: "spell2Id"
    };

    setDraft((previousDraft) => {
      const targetSlot = previousDraft[teamKey].find(
        (slot) => slot.slotId === recommendation.targetSlotId
      );

      if (!targetSlot) return previousDraft;

      if (recommendation.type === "CHAMPION_SWAP") {
        const unavailable = [
          ...previousDraft.blueTeam.map((slot) => slot.championId),
          ...previousDraft.redTeam.map((slot) => slot.championId),
          ...previousDraft.bans
        ];

        if (
          !champion ||
          targetSlot.isLocked ||
          unavailable.includes(champion.id)
        ) {
          return previousDraft;
        }
      }

      return {
        ...previousDraft,
        [teamKey]: previousDraft[teamKey].map((slot) => {
          if (slot.slotId !== recommendation.targetSlotId) {
            return slot;
          }

          if (recommendation.type === "CHAMPION_SWAP") {
            return {
              ...slot,
              championId: champion.id,
              champion: champion
            };
          }

          const field = fieldMap[recommendation.field];

          if (!field) return slot;

          return {
            ...slot,
            build: {
              ...slot.build,
              [field]: Number(recommendation.recommendedValue)
            }
          };
        })
      };
    });
  }
console.log("Draft summary status:", {
  draftMode,
  aiStarted,
  isComplete: draft.isComplete,
  prediction
});
  return (
    <main className="draft-app">
      <header className="draft-header">
        <span className="patch-label">PATCH 25.14</span>
        <h1>Choose Your Champion</h1>
        <p>League of Legends Match Predictor</p>
      </header>

      <DraftControls
        mode={draftMode}
        onModeChange={setDraftMode}
      />

      {draftMode === "AI" && (
        <AIPracticeSetup
          aiMode={aiMode}
          setAiMode={setAiMode}
          playerTeam={playerTeam}
          setPlayerTeam={setPlayerTeam}
          onStart={handleStartAIDraft}
          started={aiStarted}
        />
      )}

      {draftMode === "AI" && (
        <>
          {aiLoading && <p>Creating draft session...</p>}

          {aiError && (
            <p className="recommendation-error">{aiError}</p>
          )}

          {aiStarted && currentTurn && (
            <div className="draft-turn-indicator">
              <span className="turn-phase">
                {currentTurn.action === "BAN"
                  ? "BAN PHASE"
                  : "PICK PHASE"}
              </span>

              <h2>
                {currentTurn.team === playerTeam
                  ? "Your Turn"
                  : aiLoading
                    ? "AI is thinking..."
                    : "AI's Turn"}
              </h2>

              <span
                className={
                  currentTurn.team === "BLUE"
                    ? "blue-turn"
                    : "red-turn"
                }
              >
                {currentTurn.team} TEAM
              </span>
            </div>
          )}
        </>
      )}

      {draftMode === "AI" && aiStarted && draft.isComplete && (
        <DraftSummary
          draft={draft}
          prediction={prediction}
        />
      )}
      {draftMode === "AI" && aiStarted && (
        <BanPanel
          bans={draft.bans || []}
          champions={champions}
        />
      )}
      {draftMode === "IMPORT" && (
        <section className="ai-practice-panel">
          <h3>Match to Draft</h3>
          <p>Match importing coming soon.</p>
        </section>
      )}
      <section className="draft-layout">
        <TeamPanel
          team="blue"
          slots={resolveTeamChampions(draft.blueTeam, champions)}
          activeSlot={activeSlot}
          onSlotSelect={setActiveSlot}
          runes={runes}
          spells={spells}
        />

        <div className="draft-center">
          <ChampionGrid
            champions={champions}
            loading={championsLoading}
            error={championsError}
            onChampionSelect={handleChampionSelect}
            selectedChampionIds={selectedChampionIds}
            unavailableChampionIds={
              draftMode === "AI" ? draft.unavailable || [] : []
            }
          />

          <BuildSelector
            slot={currentSlot}
            runes={runes}
            spells={spells}
            onBuildChange={handleBuildChange}
            error={buildError}
          />
        </div>

        <TeamPanel
          team="red"
          slots={resolveTeamChampions(draft.redTeam, champions)}
          activeSlot={activeSlot}
          onSlotSelect={setActiveSlot}
          runes={runes}
          spells={spells}
        />
      </section>

      <PredictionBar
        prediction={prediction}
        loading={predictionLoading}
        error={predictionError}
      />
      <RecommendationPanel
        draft={draft}
        runes={runes}
        spells={spells}
        onApplyRecommendation={handleApplyRecommendation}
      />
    </main>
  );
}

export default App;
