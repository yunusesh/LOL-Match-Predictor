import { useState } from "react";

const fields = [
  {
    key: "primaryRuneId",
    label: "Primary Rune",
    type: "rune",
    opposite: "secondaryRuneId"
  },
  {
    key: "secondaryRuneId",
    label: "Secondary Rune",
    type: "rune",
    opposite: "primaryRuneId"
  },
  {
    key: "spell1Id",
    label: "Spell 1",
    type: "spell",
    opposite: "spell2Id"
  },
  {
    key: "spell2Id",
    label: "Spell 2",
    type: "spell",
    opposite: "spell1Id"
  }
];

function BuildSelector({
  slot,
  runes,
  spells,
  onBuildChange,
  error
}) {
  const [activeField, setActiveField] =
    useState("primaryRuneId");

  const field = fields.find(
    (item) => item.key === activeField
  );

  const options =
    field.type === "rune" ? runes : spells;

  return (
    <section className="build-selector">
      <div className="build-header">
        <h3>Champion Build</h3>

        <span>
          {slot.team} — {slot.role}
        </span>
      </div>

      {error && (
        <p className="error-message">{error}</p>
      )}

      <div className="build-fields">
        {fields.map((item) => {
          const assets =
            item.type === "rune" ? runes : spells;

          const selected = assets.find(
            (asset) =>
              asset.id === slot.build[item.key]
          );

          return (
            <button
              key={item.key}
              className={`build-field ${
                activeField === item.key
                  ? "active"
                  : ""
              }`}
              onClick={() =>
                setActiveField(item.key)
              }
              aria-pressed={
                activeField === item.key
              }
            >
              {selected ? (
                <img
                  src={selected.image}
                  alt={selected.name}
                />
              ) : (
                <div className="build-placeholder">
                  ?
                </div>
              )}

              <span>{item.label}</span>

              <strong>
                {selected?.name || "Select"}
              </strong>
            </button>
          );
        })}
      </div>

      <h4>Select {field.label}</h4>

      <div className="build-options">
        {options.map((option) => (
          <button
            key={option.id}
            className={`build-option ${
              slot.build[activeField] === option.id
                ? "selected"
                : ""
            }`}
            onClick={() =>
              onBuildChange(activeField, option.id)
            }
            disabled={
              slot.build[field.opposite] === option.id
            }
            title={option.name}
          >
            <img
              src={option.image}
              alt={option.name}
            />

            <span>{option.name}</span>
          </button>
        ))}
      </div>

      <button
        className="clear-build"
        onClick={() =>
          onBuildChange(activeField, null)
        }
        disabled={slot.build[activeField] === null}
      >
        Clear Selection
      </button>
    </section>
  );
}

export default BuildSelector;
