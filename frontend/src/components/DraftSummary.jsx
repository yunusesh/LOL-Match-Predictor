function DraftSummary({ draft, prediction }) {
  if (!draft.isComplete || !prediction) {
    return null;
  }

  const blue = prediction.blueWinProbability * 100;
  const red = prediction.redWinProbability * 100;

  const isTie = blue === red;
  const winner = blue > red ? "BLUE" : "RED";

  return (
    <section className="draft-summary">
      <h3>DRAFT COMPLETE</h3>

      <h2 className={
        isTie ? "even-result" :
        winner === "BLUE" ? "blue-result" : "red-result"
      }>
        {isTie ? "EVEN MATCHUP" : `${winner} TEAM FAVORED`}
      </h2>

      <div className="summary-probabilities">
        <div className="blue-result">
          <span>BLUE TEAM</span>
          <strong>{blue.toFixed(2)}%</strong>
        </div>

        <div className="red-result">
          <span>RED TEAM</span>
          <strong>{red.toFixed(2)}%</strong>
        </div>
      </div>

      <div className="summary-bar">
        <div style={{ width: `${blue}%` }} />
        <div style={{ width: `${red}%` }} />
      </div>

      <p>
        All 10 champions selected · {draft.bans.length} bans completed
      </p>
    </section>
  );
}

export default DraftSummary;