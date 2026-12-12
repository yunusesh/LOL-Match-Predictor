function DraftSlot({
  slot,
  team,
  isActive,
  onClick
}) {
  return (
    <button
      className={`draft-slot ${team} ${
        isActive ? "active" : ""
      }`}
      onClick={onClick}
      aria-pressed={isActive}
    >
      {slot.champion ? (
        <img
          className="slot-portrait"
          src={slot.champion.image}
          alt={slot.champion.name}
        />
      ) : (
        <div className="champion-placeholder">
          ?
        </div>
      )}

      <div className="slot-info">
        <span className="slot-role">
          {slot.role}
        </span>

        <span className="slot-name">
          {slot.champion
            ? slot.champion.name
            : "Select Champion"}
        </span>

        <div className="build-icons">
          <span />
          <span />
          <span />
          <span />
        </div>
      </div>
    </button>
  );
}

export default DraftSlot;
