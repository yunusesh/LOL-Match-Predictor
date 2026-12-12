import { useEffect, useState } from "react";
import { getChampions } from "../services/dataDragon";

function ChampionGrid({
    onChampionSelect,
    selectedChampionIds
}) {
    const [champions, setChampions] = useState([]);
    const [search, setSearch] = useState("");
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        async function loadChampions() {
            try {
                const data = await getChampions();
                setChampions(data);
            } catch (err) {
                setError(err.message);
            } finally {
                setLoading(false);
            }
        }

        loadChampions();
    }, []);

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
                        disabled={selectedChampionIds.includes(champion.id)}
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
