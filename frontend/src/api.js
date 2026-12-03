const BASE = "http://127.0.0.1:8000";

export async function api(path, { method = "GET", body } = {}) {
  let response;
  try {
    response = await fetch(BASE + path, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error("API se connect nahi hua. Kya uvicorn chal raha hai?");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(data?.detail || `Error ${response.status}`);
  }
  return data;
}
