import DraftSlot from "./DraftSlot";

function TeamPanel({
    team,
    slots,
    activeSlot,
    onSlotSelect,
    runes,
    spells
}) {
    const teamKey = `${team}Team`;

    return (
        <aside className={`team-panel ${team}`}>
            <h2>{team.toUpperCase()} TEAM</h2>

            <div className="team-slots">
                {slots.map((slot) => (
                    <DraftSlot
                        key={slot.slotId}
                        slot={slot}
                        team={team}
                        runes={runes}
                        spells={spells}
                        isActive={
                            activeSlot.team === teamKey &&
                            activeSlot.slotId === slot.slotId
                        }
                        onClick={() =>
                            onSlotSelect({
                                team: teamKey,
                                slotId: slot.slotId
                            })
                        }
                    />
                ))}
            </div>
        </aside>
    );
}

export default TeamPanel;
