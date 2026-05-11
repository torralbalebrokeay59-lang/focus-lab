import { useState, useEffect, useRef, useCallback } from "react";

const CONFIG_URL = "http://localhost:8765/focus_status";

// Fallback config (overridden if status server provides config)
const DEFAULT_WORK = 25 * 60;
const DEFAULT_BREAK = 5 * 60;
const DEFAULT_LONG_BREAK = 15 * 60;
const SESSIONS_BEFORE_LONG = 4;

const QUOTES = [
  "The market will be there in 45 mins, but your GPA might not.",
  "Your portfolio can wait. Your degree won't.",
  "Stonks only go up, but so does your exam difficulty.",
  "Focus now, trade later. Bears and bulls both respect the grind.",
  "QQQ can wait. This problem set cannot.",
  "You're not Warren Buffett yet. Back to the books.",
  "Every minute of focus is a share of your future IPO.",
  "The only position you should be building right now is knowledge.",
];

const CIRCUMFERENCE = 2 * Math.PI * 120; // r=120

export default function PomodoroTimer() {
  const [workSeconds] = useState(DEFAULT_WORK);
  const [breakSeconds] = useState(DEFAULT_BREAK);
  const [longBreakSeconds] = useState(DEFAULT_LONG_BREAK);

  const [isWork, setIsWork] = useState(true);
  const [timeLeft, setTimeLeft] = useState(workSeconds);
  const [running, setRunning] = useState(false);
  const [sessions, setSessions] = useState(1);
  const [quote] = useState(() => QUOTES[Math.floor(Math.random() * QUOTES.length)]);

  const intervalRef = useRef(null);
  const startTimeRef = useRef(null);
  const pausedRemainingRef = useRef(null);

  const totalSeconds = isWork ? workSeconds : breakSeconds;
  const progress = 1 - timeLeft / totalSeconds;
  const offset = CIRCUMFERENCE * (1 - progress);

  const minutes = Math.floor(timeLeft / 60);
  const seconds = timeLeft % 60;

  const clearTimer = useCallback(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  }, []);

  const tick = useCallback(() => {
    const elapsed = (Date.now() - startTimeRef.current) / 1000;
    const remaining = Math.max(0, pausedRemainingRef.current - elapsed);
    setTimeLeft(remaining);

    if (remaining <= 0) {
      clearTimer();
      setRunning(false);

      if (isWork) {
        // Work session complete
        const newSessions = sessions + 1;
        setSessions(newSessions);
        const isLongBreak = newSessions > SESSIONS_BEFORE_LONG;
        if (isLongBreak) {
          setSessions(1);
          setTimeLeft(longBreakSeconds);
        } else {
          setTimeLeft(breakSeconds);
        }
      } else {
        // Break complete — back to work
        setTimeLeft(workSeconds);
      }
      setIsWork(!isWork);
    }
  }, [isWork, sessions, workSeconds, breakSeconds, longBreakSeconds, clearTimer]);

  const start = useCallback(() => {
    if (running) return;
    pausedRemainingRef.current = timeLeft;
    startTimeRef.current = Date.now();
    intervalRef.current = setInterval(tick, 250);
    setRunning(true);
  }, [running, timeLeft, tick]);

  const pause = useCallback(() => {
    clearTimer();
    setRunning(false);
    // timeLeft is already correct from the last tick
  }, [clearTimer]);

  const reset = useCallback(() => {
    clearTimer();
    setRunning(false);
    setIsWork(true);
    setTimeLeft(workSeconds);
    setSessions(1);
  }, [workSeconds, clearTimer]);

  // Cleanup on unmount
  useEffect(() => clearTimer, [clearTimer]);

  // Play a subtle sound when a session ends (browser ding)
  useEffect(() => {
    if (timeLeft === 0) {
      try {
        const ctx = new (window.AudioContext || window.webkitAudioContext)();
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.frequency.value = 800;
        gain.gain.value = 0.08;
        osc.start();
        osc.stop(ctx.currentTime + 0.15);
      } catch { /* audio not available */ }
    }
  }, [timeLeft]);

  return (
    <div className="pomodoro-overlay">
      <div className="pomodoro-ring">
        <svg width="280" height="280" viewBox="0 0 280 280">
          <circle className="ring-bg" cx="140" cy="140" r="120" />
          <circle
            className={`ring-progress ${!isWork ? "break" : ""}`}
            cx="140"
            cy="140"
            r="120"
            strokeDasharray={CIRCUMFERENCE}
            strokeDashoffset={offset}
          />
        </svg>
        <div className="pomodoro-time">
          <span className="minutes">
            {String(minutes).padStart(2, "0")}
          </span>
          <span className="seconds">
            :{String(Math.floor(seconds)).padStart(2, "0")}
          </span>
          <span className="pomodoro-label">
            {isWork ? "FOCUS" : "BREAK"}
          </span>
          <span className="pomodoro-session">
            Session {sessions}/{SESSIONS_BEFORE_LONG}
          </span>
        </div>
      </div>

      <p className="pomodoro-quote">&ldquo;{quote}&rdquo;</p>

      <div className="pomodoro-controls">
        {!running ? (
          <button className="btn primary" onClick={start}>
            {timeLeft === workSeconds && isWork ? "Start" : "Resume"}
          </button>
        ) : (
          <button className="btn" onClick={pause}>Pause</button>
        )}
        <button className="btn danger" onClick={reset}>Reset</button>
      </div>
    </div>
  );
}
