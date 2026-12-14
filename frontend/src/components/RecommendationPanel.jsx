
import { useState, useEffect, useRef } from "react";
import { getRecommendations } from "../services/api";
import { getChampions } from "../services/dataDragon";

function RecommendationPanel({ draft, runes, spells, onApplyRecommendation }) {
    const [team, setTeam] = useState("BLUE");
    const [result, setResult] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);
    const [champions, setChampions] = useState([]);
    const requestId = useRef(0);

    useEffect(() => {
        getChampions()
            .then(setChampions)
            .catch(console.error);
    }, []);

    // Clear outdated recommendations when the draft changes.
    useEffect(() => {
        requestId.current += 1;
        setResult(null);
        setError(null);
        setLoading(false);
    }, [draft, team]);

    async function handleAnalyze() {
        const id = ++requestId.current;

        setLoading(true);
        setError(null);
        setResult(null);

        try {
            const data = await getRecommendations(draft, team);

            if (id === requestId.current) {
                setResult(data);
            }
        } catch (err) {
            if (id === requestId.current) {
                setError(err.message);
            }
        } finally {
            if (id === requestId.current) {
                setLoading(false);
            }
        }
    }

    function getName(type, id) {
        const items =
            type === "CHAMPION_SWAP"
                ? champions
                : type === "RUNE_SWAP"
                    ? runes
                    : spells;

        return items.find(
            (item) => Number(item.id) === Number(id)
        )?.name ?? `ID ${id}`;
    }

    function getRole(slotId) {
        const slots =
            team === "BLUE" ? draft.blueTeam : draft.redTeam;

        return slots.find(
            (slot) => slot.slotId === slotId
        )?.role ?? `Slot ${slotId}`;
    }

    function percentage(value) {
        return `${(value * 100).toFixed(2)}%`;
    }

    const hasChampion = [
        ...draft.blueTeam,
        ...draft.redTeam
    ].some((slot) => slot.championId != null);

    return (
        <section className="recommendation-panel">
            <h3>Draft Recommendations</h3>

            <div className="recommendation-controls">
                <div className="recommendation-teams">
                    <button
                        className={team === "BLUE" ? "active-blue" : ""}
                        onClick={() => setTeam("BLUE")}
                    >
                        Blue Team
                    </button>

                    <button
                        className={team === "RED" ? "active-red" : ""}
                        onClick={() => setTeam("RED")}
                    >
                        Red Team
                    </button>
                </div>

                <button
                    onClick={handleAnalyze}
                    disabled={loading || !hasChampion}
                >
                    {loading ? "Analyzing..." : "Analyze Draft"}
                </button>
            </div>

            {error && <p className="recommendation-error">{error}</p>}

            {!result && !loading && !error && (
                <p>Select a team to analyze its draft.</p>
            )}

            {result && (
                <>
                    <div className="recommendation-summary">
                        <span>
                            Current Win Probability:{" "}
                            <strong>
                                {percentage(result.currentWinProbability)}
                            </strong>
                        </span>

                        <span>
                            {result.totalFound} adjustments found
                        </span>
                    </div>

                    {result.alreadyWinning ? (
                        <p className="recommendation-success">
                            This team is already favored to win.
                        </p>
                    ) : !result.recoveryFound ? (
                        <p>No winning adjustments found.</p>
                    ) : (
                        <div className="recommendation-list">
                            {result.recommendations.map((rec) => (
                                <article
                                    className="recommendation-card"
                                    key={rec.rank}
                                >
                                    <div className="recommendation-card-header">
                                        <span>
                                            #{rec.rank} · {rec.type.replaceAll("_", " ")}
                                        </span>

                                        <strong className="recommendation-gain">
                                            +{(
                                                (rec.winProbability -
                                                    result.currentWinProbability) * 100
                                            ).toFixed(2)} pp
                                        </strong>
                                    </div>

                                    <small>
                                        {team} — {getRole(rec.targetSlotId)}
                                    </small>

                                    <div className="recommendation-swap">
                                        <span>
                                            {getName(rec.type, rec.originalValue)}
                                        </span>

                                        <span>→</span>

                                        <strong>
                                            {getName(rec.type, rec.recommendedValue)}
                                        </strong>
                                    </div>

                                    <div className="recommendation-outcome">
                                        {percentage(result.currentWinProbability)}
                                        {" → "}
                                        <strong>
                                            {percentage(rec.winProbability)}
                                        </strong>
                                    </div>
                                    <button
                                        className="apply-recommendation-btn"
                                        onClick={() =>
                                            onApplyRecommendation(
                                                team,
                                                rec,
                                                champions.find(
                                                    (champion) =>
                                                        Number(champion.id) === Number(rec.recommendedValue)
                                                )
                                            )
                                        }
                                    >
                                        Apply Recommendation
                                    </button>
                                </article>
                            ))}
                        </div>
                    )}
                </>
            )}
        </section>
    );
}

export default RecommendationPanel;
