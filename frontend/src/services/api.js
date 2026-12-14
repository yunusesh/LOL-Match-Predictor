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

export async function createDraft() {
  const response = await fetch(
    "http://localhost:8000/api/drafts",
    {
      method: "POST"
    }
  );

  if (!response.ok) {
    throw new Error("Failed to create draft session");
  }

  return response.json();
}

export async function takeDraftTurn(
  draftId,
  championId,
  slotId
) {
  console.log("Sending draft action:", {
    draftId,
    championId,
    slotId
  });
  const response = await fetch(
    `http://localhost:8000/api/drafts/${draftId}/actions`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        championId,
        slotId
      })
    }
  );

  if (!response.ok) {
    const errorData = await response.json();

    console.error("Backend error:", errorData);

    throw new Error(
      typeof errorData.detail === "string"
        ? errorData.detail
        : JSON.stringify(errorData.detail ?? errorData)
    );
  }

  return response.json();
}

export async function takeBotTurn(draftId, mode, slotId) {
  const response = await fetch(
    `http://localhost:8000/api/drafts/${draftId}/bot`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        mode,
        slotId
      })
    }
  );

  if (!response.ok) {
    const errorData = await response.json();

    throw new Error(
      typeof errorData.detail === "string"
        ? errorData.detail
        : JSON.stringify(errorData.detail ?? errorData)
    );
  }

  return response.json();
}

export async function updateDraftSession(draftId, draftData) {
  const response = await fetch(
    `http://localhost:8000/api/drafts/${draftId}`,
    {
      method: "PUT",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(draftData)
    }
  );

  const data = await response.json();

  if (!response.ok) {
    console.error("Draft update error:", data);

    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : JSON.stringify(data.detail || data)
    );
  }

  return data;
}