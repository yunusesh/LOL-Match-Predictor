function DraftControls({ mode, onModeChange }) {
  const modes = [
    { id: "MANUAL", label: "Manual Draft" },
    { id: "AI", label: "AI Practice" },
    //{ id: "IMPORT", label: "Match to Draft" }
  ];

  return (
    <nav className="draft-controls">
      {modes.map((item) => (
        <button
          key={item.id}
          className={mode === item.id ? "active-mode" : ""}
          onClick={() => onModeChange(item.id)}
        >
          {item.label}
        </button>
      ))}
    </nav>
  );
}

export default DraftControls;
