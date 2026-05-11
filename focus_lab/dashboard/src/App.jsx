import { useState, useEffect, useCallback } from "react";
import StockDashboard from "./components/StockDashboard";
import PomodoroTimer from "./components/PomodoroTimer";

const STATUS_URL = "http://localhost:8765/focus_status";
const POLL_INTERVAL_MS = 2000;

export default function App() {
  const [isFocusActive, setIsFocusActive] = useState(false);
  const [error, setError] = useState(false);

  const checkStatus = useCallback(async () => {
    try {
      const resp = await fetch(STATUS_URL, { cache: "no-cache" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      setIsFocusActive(data.is_focus_active);
      setError(false);
    } catch {
      // Status server not reachable — assume focus mode is off
      setIsFocusActive(false);
      setError(true);
    }
  }, []);

  useEffect(() => {
    checkStatus();
    const interval = setInterval(checkStatus, POLL_INTERVAL_MS);
    return () => clearInterval(interval);
  }, [checkStatus]);

  if (isFocusActive) {
    return <PomodoroTimer />;
  }

  return (
    <div className="app">
      <header className="app-header">
        <h1>Focus Lab Dashboard</h1>
        <span className={`status-badge ${isFocusActive ? "active" : "idle"}`}>
          {isFocusActive ? "FOCUS MODE" : "Normal"}
        </span>
        {error && (
          <span className="status-warn" title="Status server unreachable">
            ⚠️ Offline
          </span>
        )}
      </header>
      <StockDashboard />
    </div>
  );
}
