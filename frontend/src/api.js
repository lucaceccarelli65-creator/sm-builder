import axios from "axios";

const BASE = "http://localhost:8000/api";

export async function listSessions() {
  const res = await axios.get(`${BASE}/sessions`);
  return res.data;
}

export async function createSession(title = "") {
  const res = await axios.post(`${BASE}/sessions`, null, { params: { title } });
  return res.data.session_id;
}

export async function deleteSession(sessionId) {
  await axios.delete(`${BASE}/sessions/${sessionId}`);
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

export function exportUrl(sessionId) {
  return `${BASE}/sessions/${sessionId}/export`;
}
