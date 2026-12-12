import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:8000/api",
});

export async function predictDraft(draft) {
  const response = await api.post("/predict", draft);
  return response.data;
}