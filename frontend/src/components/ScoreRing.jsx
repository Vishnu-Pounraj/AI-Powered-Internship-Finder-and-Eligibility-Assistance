import { useEffect, useState } from "react";

export function ScoreRing({ value = 0, size = 72, stroke = 6, label = "Match" }) {
  const pct = Math.max(0, Math.min(100, Math.round(value * 100)));
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const [animatedPct, setAnimatedPct] = useState(0);

  useEffect(() => {
    const id = window.requestAnimationFrame(() => setAnimatedPct(pct));
    return () => window.cancelAnimationFrame(id);
  }, [pct]);

  const offset = circumference - (animatedPct / 100) * circumference;
  const color =
    pct >= 80 ? "#10b981" : pct >= 60 ? "#4f46e5" : "#f59e0b";

  return (
    <div className="score-ring" style={{ width: size, height: size }}>
      <svg width={size} height={size}>
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#e2e8f0"
          strokeWidth={stroke}
        />
        <circle
          className="score-ring-progress"
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
        />
      </svg>
      <div className="score-ring-label">
        <span className="score-ring-value">{pct}%</span>
        <span className="score-ring-sub">{label}</span>
      </div>
    </div>
  );
}
