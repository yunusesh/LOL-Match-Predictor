function PredictionBar() {
  return (
    <section className="prediction-panel">
      <h3>Predicted Win Probability</h3>

      <div className="prediction-labels">
        <span className="blue-text">Blue Team —</span>
        <span className="red-text">Red Team —</span>
      </div>

      <div className="prediction-bar">
        <div className="blue-bar" />
        <div className="red-bar" />
      </div>

      <p>Waiting for draft selections...</p>
    </section>
  );
}

export default PredictionBar;
