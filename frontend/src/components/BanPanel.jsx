function BanPanel({ bans = [], champions = [] }) {
  const blueBans = bans.filter((_, index) => index % 2 === 0);
  const redBans = bans.filter((_, index) => index % 2 !== 0);

  function renderBanSlots(teamBans) {
    return Array.from({ length: 5 }, (_, index) => {
      const champion = champions.find(
        (c) => Number(c.id) === Number(teamBans[index])
      );

      return (
        <div
          className={`ban-slot ${champion ? "filled" : ""}`}
          key={index}
          title={champion?.name || "Empty ban slot"}
        >
          {champion ? (
            <img
              src={champion.image}
              alt={champion.name}
            />
          ) : (
            <span>—</span>
          )}
        </div>
      );
    });
  }

  return (
    <section className="ban-panel">
      <div className="ban-team blue-bans">
        <h3>BLUE TEAM BANS</h3>
        <div className="ban-slots">
          {renderBanSlots(blueBans)}
        </div>
      </div>

      <div className="ban-progress">
        <h3>CHAMPION BANS</h3>
        <span>{bans.length} / 10</span>
      </div>

      <div className="ban-team red-bans">
        <h3>RED TEAM BANS</h3>
        <div className="ban-slots">
          {renderBanSlots(redBans)}
        </div>
      </div>
    </section>
  );
}

export default BanPanel;
