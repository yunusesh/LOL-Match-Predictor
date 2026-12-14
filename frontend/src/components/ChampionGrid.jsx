import { useState } from "react";

function ChampionGrid({
    champions = [],
    loading,
    error,
    onChampionSelect,
    selectedChampionIds = [],
    unavailableChampionIds = []
}) {
    const [search, setSearch] = useState("");

    const filteredChampions = champions.filter((champion) =>
        champion.name.toLowerCase().includes(search.toLowerCase())
    );

    return (
        <section className="champion-panel">
            <input
                className="champion-search"
                type="search"
                placeholder="Search champions..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
            />

            {loading && <p>Loading champions...</p>}

            {error && <p className="error-message">{error}</p>}

            <div className="champion-grid">
                {filteredChampions.map((champion) => (
                    <button
                        className="champion-card"
                        key={champion.id}
                        title={champion.title}
                        onClick={() => onChampionSelect(champion)}
                        disabled={
                            selectedChampionIds.includes(champion.id) ||
                            unavailableChampionIds.some(
                                (id) => Number(id) === Number(champion.id)
                            )
                        }
                    >
                        <img
                            className="champion-image"
                            src={champion.image}
                            alt={champion.name}
                            loading="lazy"
                        />

                        <span>{champion.name}</span>
                    </button>
                ))}
            </div>

            {!loading && !error && filteredChampions.length === 0 && (
                <p>No champions found.</p>
            )}
        </section>
    );
}

export default ChampionGrid;
