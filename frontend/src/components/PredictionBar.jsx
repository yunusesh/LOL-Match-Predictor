function PredictionBar({ prediction, loading, error }) {
  const blue = prediction
    ? prediction.blueWinProbability * 100
    : 50;

  const red = prediction
    ? prediction.redWinProbability * 100
    : 50;

  return (
    <section className="prediction-panel">
      <h3>Predicted Win Probability</h3>

      <div className="prediction-labels">
        <span className="blue-text">
          Blue Team — {prediction ? `${blue.toFixed(2)}%` : "—"}
        </span>

        <span className="red-text">
          Red Team — {prediction ? `${red.toFixed(2)}%` : "—"}
        </span>
      </div>

      <div className="prediction-bar">
        <div
          className="blue-bar"
          style={{ width: `${blue}%` }}
        />

        <div
          className="red-bar"
          style={{ width: `${red}%` }}
        />
      </div>

      <p aria-live="polite">
        {error
          ? error
          : loading
          ? "Calculating prediction..."
          : prediction
          ? blue === red
            ? "Both teams are equally favored"
            : `${blue > red ? "Blue" : "Red"} Team favored`
          : "Waiting for draft selections..."}
      </p>
    </section>
  );
}

export default PredictionBar;
