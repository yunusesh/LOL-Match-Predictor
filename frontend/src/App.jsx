import { useState, useEffect } from "react";
import { getRunes, getSummonerSpells } from "./services/dataDragon";
import TeamPanel from "./components/TeamPanel";
import ChampionGrid from "./components/ChampionGrid";
import { predictDraft } from "./services/api";
import PredictionBar from "./components/PredictionBar";
import BuildSelector from "./components/BuildSelector";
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

function App() {

  const [runes, setRunes] = useState([]);
  const [spells, setSpells] = useState([]);
  const [buildError, setBuildError] = useState(null);
  const [prediction, setPrediction] = useState(null);
  const [predictionLoading, setPredictionLoading] = useState(false);
  const [predictionError, setPredictionError] = useState(null);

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
  }, [draft]);

  const [activeSlot, setActiveSlot] = useState({
    team: "blueTeam",
    slotId: 1
  });

  const currentSlot = draft[activeSlot.team].find(
    (slot) => slot.slotId === activeSlot.slotId
  );

  const selectedChampionIds = [
    ...draft.blueTeam,
    ...draft.redTeam
  ]
    .map((slot) => slot.championId)
    .filter((id) => id !== null);

  function handleChampionSelect(champion) {
    if (selectedChampionIds.includes(champion.id)) {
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

  function handleBuildChange(field, value) {
    const oppositeFields = {
      primaryRuneId: "secondaryRuneId",
      secondaryRuneId: "primaryRuneId",
      spell1Id: "spell2Id",
      spell2Id: "spell1Id"
    };

    setDraft((previousDraft) => ({
      ...previousDraft,

      [activeSlot.team]: previousDraft[activeSlot.team].map(
        (slot) => {
          if (slot.slotId !== activeSlot.slotId) {
            return slot;
          }

          // Prevent duplicate rune paths or spells.
          if (
            value !== null &&
            slot.build[oppositeFields[field]] === value
          ) {
            return slot;
          }

          return {
            ...slot,
            build: {
              ...slot.build,
              [field]: value
            }
          };
        }
      )
    }));
  }


  return (
    <main className="draft-app">
      <header className="draft-header">
        <span className="patch-label">PATCH 25.14</span>
        <h1>Choose Your Champion</h1>
        <p>League of Legends Match Predictor</p>
      </header>

      <section className="draft-layout">
        <TeamPanel
          team="blue"
          slots={draft.blueTeam}
          activeSlot={activeSlot}
          onSlotSelect={setActiveSlot}
          runes={runes}
          spells={spells}
        />

        <div className="draft-center">
          <ChampionGrid
            onChampionSelect={handleChampionSelect}
            selectedChampionIds={selectedChampionIds}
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
          slots={draft.redTeam}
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
    </main>
  );
}

export default App;
