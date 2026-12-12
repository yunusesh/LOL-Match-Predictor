import { useState } from "react";
import TeamPanel from "./components/TeamPanel";
import ChampionGrid from "./components/ChampionGrid";
import PredictionBar from "./components/PredictionBar";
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
  const [draft, setDraft] = useState(() => ({
    blueTeam: createTeam("BLUE"),
    redTeam: createTeam("RED"),
    bans: []
  }));

  const [activeSlot, setActiveSlot] = useState({
    team: "blueTeam",
    slotId: 1
  });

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
        />

        <ChampionGrid
          onChampionSelect={handleChampionSelect}
          selectedChampionIds={selectedChampionIds}
        />

        <TeamPanel
          team="red"
          slots={draft.redTeam}
          activeSlot={activeSlot}
          onSlotSelect={setActiveSlot}
        />
      </section>

      <PredictionBar />
    </main>
  );
}

export default App;
