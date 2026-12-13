function DraftSlot({
    slot,
    team,
    isActive,
    onClick,
    runes,
    spells
}) {
    const buildAssets = [
        runes.find(
            (rune) =>
                rune.id === slot.build.primaryRuneId
        ),
        runes.find(
            (rune) =>
                rune.id === slot.build.secondaryRuneId
        ),
        spells.find(
            (spell) =>
                spell.id === slot.build.spell1Id
        ),
        spells.find(
            (spell) =>
                spell.id === slot.build.spell2Id
        )
    ];

    return (
        <button
            className={`draft-slot ${team} ${isActive ? "active" : ""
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
                    {buildAssets.map((asset, index) => (
                        asset ? (
                            <img
                                key={index}
                                src={asset.image}
                                alt={asset.name}
                                title={asset.name}
                            />
                        ) : (
                            <span key={index} />
                        )
                    ))}
                </div>
            </div>
        </button>
    );
}

export default DraftSlot;
