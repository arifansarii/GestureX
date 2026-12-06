import { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";

// Engine ka pose aaram se padhne wale naam me
const POSE_LABELS = {
  OPEN: "Khula haath (cursor)",
  PINCH_L: "Left click",
  PINCH_R: "Right click",
  SCROLL: "Scroll",
  VOLUME_UP: "Volume up",
  VOLUME_DOWN: "Volume down",
  FIST: "Mutthi (play/pause)",
  OTHER: "-",
  "NO HAND": "Haath nahi dikha",
};

export default function App() {
  const [status, setStatus] = useState(null);
  const [mappings, setMappings] = useState([]);
  const [logs, setLogs] = useState([]);
  const [offline, setOffline] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const loadData = useCallback(async () => {
    try {
      const [m, l] = await Promise.all([api("/mappings"), api("/logs?limit=20")]);
      setMappings(m);
      setLogs(l);
    } catch (e) {
      setError(e.message);
    }
  }, []);

  // status har second, taaki gesture live dikhe
  useEffect(() => {
    let timer;
    let active = true;
    async function poll() {
      try {
        const s = await api("/status");
        if (active) {
          setStatus(s);
          setOffline("");
        }
      } catch (e) {
        if (active) {
          setStatus(null);
          setOffline(e.message);
        }
      }
      if (active) timer = setTimeout(poll, 1000);
    }
    poll();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, []);

  const online = status !== null;
  useEffect(() => {
    if (online) loadData();
  }, [online, loadData]);

  async function send(path, body) {
    setBusy(true);
    setError("");
    try {
      // mode selector nahi hai, isliye Start se pehle hamesha UNIFIED pakka karo
      // (keyboard 1/2/3 se mode badla ho tab bhi)
      if (path === "/start" && status?.mode !== "UNIFIED") {
        await api("/mode", { method: "POST", body: { mode: "UNIFIED" } });
      }
      setStatus(await api(path, { method: "POST", body }));
    } catch (e) {
      setError(e.message);
    }
    await loadData();
    setBusy(false);
  }

  const running = status?.running;
  const message = offline || error || status?.error;

  return (
    <main>
      <header>
        <h1>GestureX</h1>
        <span className={running ? "badge on" : "badge"}>
          {!online ? "Offline" : running ? "Chal raha hai" : "Band hai"}
        </span>
      </header>

      {message && <p className="error">{message}</p>}

      <section>
        <h2>Control</h2>
        <button
          className="primary"
          disabled={!online || busy}
          onClick={() => send(running ? "/stop" : "/start")}
        >
          {busy ? "Ruko..." : running ? "Stop" : "Start"}
        </button>
        <p>
          Abhi ka pose:{" "}
          <strong>{running ? POSE_LABELS[status.pose] ?? status.pose : "-"}</strong>
          {running && status.slideshow && (
            <>
              {" "}
              <span className="badge on">Slideshow</span>
            </>
          )}
        </p>
        {running && status.slideshow && (
          <p>Presentation saamne hai: khula haath left/right ghumao to slide badlegi (cursor freeze).</p>
        )}
      </section>

      <section>
        <h2>Gestures</h2>
        <table>
          <thead>
            <tr><th>Gesture</th><th>Action</th></tr>
          </thead>
          <tbody>
            {mappings
              .filter((m) => m.mode === "UNIFIED")
              .map((m) => (
                <tr key={m.id}><td>{m.gesture}</td><td>{m.action}</td></tr>
              ))}
          </tbody>
        </table>
      </section>

      <section>
        <h2>History</h2>
        <table>
          <thead>
            <tr><th>Samay</th><th>Event</th><th>Detail</th></tr>
          </thead>
          <tbody>
            {logs.map((log) => (
              <tr key={log.id}>
                <td>{log.created_at.replace("T", " ")}</td>
                <td>{log.event}</td>
                <td>{log.detail ?? "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {logs.length === 0 && <p>Abhi koi record nahi.</p>}
      </section>
    </main>
  );
}