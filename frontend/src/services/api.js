import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:8000/api",
});

export async function predictDraft(draft) {
  const response = await api.post("/predict", draft);
  return response.data;
}

export async function getRecommendations(draft, team) {
  const response = await fetch(
    "http://localhost:8000/api/recommendations?limit=5",
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        ...draft,
        team
      })
    }
  );

  if (!response.ok) {
    throw new Error("Failed to generate recommendations");
  }

  return response.json();
}
