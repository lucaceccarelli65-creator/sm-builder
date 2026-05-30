import axios from "axios";

const BASE = "http://localhost:8000/api";

export async function listSessions() {
  const res = await axios.get(`${BASE}/sessions`);
  return res.data;
}

export async function listLLMs() {
  const res = await axios.get(`${BASE}/llms`);
  return res.data;
}

export async function createSession(title = "", llmId = "") {
  const res = await axios.post(`${BASE}/sessions`, null, { params: { title, llm_id: llmId } });
  return res.data.session_id;
}

export async function deleteSession(sessionId) {
  await axios.delete(`${BASE}/sessions/${sessionId}`);
}

export async function updateSessionLlm(sessionId, llmId) {
  await axios.patch(`${BASE}/sessions/${sessionId}/llm`, null, { params: { llm_id: llmId } });
}

export async function getSession(sessionId) {
  const res = await axios.get(`${BASE}/sessions/${sessionId}`);
  return res.data;
}

export async function uploadFile(sessionId, file) {
  const form = new FormData();
  form.append("file", file);
  const res = await axios.post(`${BASE}/sessions/${sessionId}/files`, form);
  return res.data;
}

export async function sendMessage(sessionId, message) {
  const res = await axios.post(`${BASE}/sessions/${sessionId}/chat`, {
    session_id: sessionId,
    message,
  });
  return res.data;
}

export async function getTokenStatus(llmId) {
  const res = await axios.get(`${BASE}/token-status/${llmId}`);
  return res.data;
}

export async function initTokenStatus(llmId) {
  const res = await axios.post(`${BASE}/token-init/${llmId}`);
  return res.data;
}

export function exportUrl(sessionId) {
  return `${BASE}/sessions/${sessionId}/export`;
}
