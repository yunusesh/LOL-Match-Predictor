
function AIPracticeSetup({
  aiMode,
  setAiMode,
  playerTeam,
  setPlayerTeam,
  onStart,
  started
}) {
  return (
    <section className="ai-practice-panel">
      <h3>AI Draft Practice</h3>

      <div className="ai-setup-grid">
        <div className="ai-setup-group">
          <h4>Choose your opponent</h4>

          <div className="ai-options">
            <button
              className={aiMode === "RANDOM" ? "selected" : ""}
              onClick={() => setAiMode("RANDOM")}
              disabled={started}
            >
              <strong>Random</strong>
              <small>Random valid champion selections</small>
            </button>

            <button
              className={aiMode === "OPTIMAL" ? "selected" : ""}
              onClick={() => setAiMode("OPTIMAL")}
              disabled={started}
            >
              <strong>Optimal</strong>
              <small>Model-driven champion selections</small>
            </button>
          </div>
        </div>

        <div className="ai-setup-group">
          <h4>Choose your team</h4>

          <div className="ai-options">
            <button
              className={
                playerTeam === "BLUE" ? "selected-blue" : ""
              }
              onClick={() => setPlayerTeam("BLUE")}
              disabled={started}
            >
              Blue Team
            </button>

            <button
              className={
                playerTeam === "RED" ? "selected-red" : ""
              }
              onClick={() => setPlayerTeam("RED")}
              disabled={started}
            >
              Red Team
            </button>
          </div>
        </div>
      </div>

      <button
        className="start-draft-btn"
        onClick={onStart}
        disabled={started}
      >
        {started ? "Draft in Progress" : "Start Draft"}
      </button>
    </section>
  );
}

export default AIPracticeSetup;