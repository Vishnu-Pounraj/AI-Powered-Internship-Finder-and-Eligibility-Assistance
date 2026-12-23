import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  BookmarkCheck,
  BookmarkPlus,
  Bot,
  History,
  Loader2,
  Play,
  Sparkles,
  X,
} from "lucide-react";
import { api } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../context/ToastContext";

const EXAMPLE_GOALS = [
  "Find me remote backend Python internships in Bengaluru",
  "AI/ML or NLP internships I can apply for with my profile",
  "Hybrid full stack roles using React and Python",
];

export function CopilotPage() {
  const toast = useToast();

  const [goal, setGoal] = useState(EXAMPLE_GOALS[0]);
  const [onlyEligible, setOnlyEligible] = useState(false);
  const [autoShortlist, setAutoShortlist] = useState(false);
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState(null);
  const [savedIds, setSavedIds] = useState(new Set());

  const [historyOpen, setHistoryOpen] = useState(false);
  const [history, setHistory] = useState([]);

  const loadHistory = async () => {
    try {
      const res = await api.agentHistory(10);
      setHistory(res.items || []);
    } catch {
      // ignore on initial silent fetch
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handleRun = async (e) => {
    e.preventDefault();
    if (goal.trim().length < 3) return;
    setRunning(true);
    setResult(null);
    setSavedIds(new Set());
    try {
      const res = await api.runAgent({
        goal: goal.trim(),
        limit: 5,
        only_eligible: onlyEligible,
        auto_shortlist: autoShortlist,
      });
      setResult(res);
      const already = new Set(
        (res.shortlist_suggestions || [])
          .filter((s) => s.saved)
          .map((s) => s.internship_id)
      );
      setSavedIds(already);
      toast.success(
        res.self_corrected
          ? `Copilot finished (${res.search_attempts} attempts, self-corrected)!`
          : "Copilot run complete!"
      );
      loadHistory();
    } catch (err) {
      toast.error(err.message);
    } finally {
      setRunning(false);
    }
  };

  const handleSaveSuggestion = async (s) => {
    try {
      await api.saveApplication({
        internship_id: s.internship_id,
        status: "shortlisted",
        note: s.reason,
      });
      setSavedIds((prev) => new Set([...prev, s.internship_id]));
      toast.success(`Saved ${s.company} to your Tracker!`);
    } catch (err) {
      toast.error(err.message);
    }
  };

  return (
    <div>
      <div className="page-header animate-in">
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
            <h1 className="page-title">AI Career Copilot</h1>
            <span className="badge badge-indigo">
              <Bot size={13} /> Grounded Agent • Self-Correcting
            </span>
          </div>
          <p className="page-subtitle">
            Planner → Scout (retries automatically) → Deterministic Auditor → 14-Day Coach
          </p>
        </div>

        <button
          type="button"
          className="btn btn-secondary"
          onClick={() => {
            loadHistory();
            setHistoryOpen(true);
          }}
        >
          <History size={16} /> Past Runs ({history.length})
        </button>
      </div>

      <form
        className="card copilot-composer animate-in"
        style={{ "--delay": "60ms" }}
        onSubmit={handleRun}
      >
        <div className="field">
          <label htmlFor="copilot-goal">What is your career goal?</label>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            <input
              id="copilot-goal"
              className="input"
              style={{ flex: 1, minWidth: 240, fontSize: 15, padding: "12px 15px" }}
              placeholder="e.g., Find me remote Python backend internships in Bengaluru"
              value={goal}
              onChange={(e) => setGoal(e.target.value)}
            />
            <button type="submit" className="btn btn-primary" disabled={running}>
              {running ? (
                <>
                  <Loader2 size={16} className="spin" /> Running Agent...
                </>
              ) : (
                <>
                  <Play size={15} /> Run Copilot
                </>
              )}
            </button>
          </div>
        </div>

        <div className="chip-row" style={{ marginTop: 12, marginBottom: 4 }}>
          {EXAMPLE_GOALS.map((eg) => (
            <button
              key={eg}
              type="button"
              className="filter-pill"
              style={{ fontSize: 12, padding: "5px 11px" }}
              onClick={() => setGoal(eg)}
            >
              {eg}
            </button>
          ))}
        </div>

        <div className="copilot-controls">
          <div style={{ display: "flex", gap: 20, flexWrap: "wrap" }}>
            <label className="switch">
              <input
                type="checkbox"
                checked={onlyEligible}
                onChange={(e) => setOnlyEligible(e.target.checked)}
              />
              <span className="switch-track">
                <span className="switch-thumb" />
              </span>
              <span>Only Eligible</span>
            </label>

            <label className="switch">
              <input
                type="checkbox"
                checked={autoShortlist}
                onChange={(e) => setAutoShortlist(e.target.checked)}
              />
              <span className="switch-track">
                <span className="switch-thumb" />
              </span>
              <span>Auto-Shortlist (Human-in-the-loop if off)</span>
            </label>
          </div>
        </div>
      </form>

      {running && (
        <div className="copilot-grid">
          <div className="skeleton" style={{ height: 340 }} />
          <div style={{ display: "grid", gap: 16 }}>
            <div className="skeleton" style={{ height: 120 }} />
            <div className="skeleton" style={{ height: 200 }} />
          </div>
        </div>
      )}

      {!running && !result && (
        <div className="card empty-state animate-in" style={{ "--delay": "120ms" }}>
          <div className="empty-icon">
            <Sparkles size={26} />
          </div>
          <h3 style={{ margin: 0 }}>Ready to run your career copilot</h3>
          <p className="muted" style={{ margin: 0, maxWidth: 460 }}>
            Click <strong>Run Copilot</strong> above to watch the live agent trace plan
            filters, self-correct on thin results, strictly audit eligibility, and build
            your 14-day preparation roadmap.
          </p>
        </div>
      )}

      {!running && result && (
        <div className="copilot-grid">
          <div className="card detail-section animate-in">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <h3 style={{ margin: 0 }}>Live Agent Trace</h3>
              {result.self_corrected && (
                <span className="badge badge-partial">Self-Corrected</span>
              )}
            </div>
            <p className="muted" style={{ fontSize: 12.5, margin: "4px 0 0" }}>
              {result.search_attempts} search attempt(s) • Blocked{" "}
              {result.blocked_ineligible_count} ineligible role(s)
            </p>

            <div className="trace-timeline">
              {result.trace.map((step, i) => (
                <div
                  key={step.step}
                  className="trace-step"
                  style={{ "--delay": `${i * 110}ms` }}
                >
                  <div className={`trace-dot ${step.node}`}>{step.step}</div>
                  <div className="trace-title">
                    <span>{step.node}</span>
                    {step.tool && (
                      <span className="badge badge-neutral mono" style={{ fontSize: 10.5 }}>
                        {step.tool}
                      </span>
                    )}
                  </div>
                  <div className="trace-detail">
                    <strong>Observed:</strong> {step.output_summary}
                  </div>
                  <div className="trace-detail" style={{ color: "#4f46e5" }}>
                    <strong>Decision:</strong> {step.decision}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div>
            <div className="card detail-section ai-explain-card animate-in" style={{ "--delay": "80ms" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                <h3 style={{ margin: 0 }}>Verified Summary</h3>
                <span className="badge badge-indigo mono" style={{ fontSize: 11 }}>
                  {result.coach_mode}
                </span>
              </div>
              <p style={{ fontSize: 14.5, lineHeight: 1.6, margin: "10px 0 0" }}>
                {result.summary}
              </p>
            </div>

            <div className="card detail-section animate-in" style={{ "--delay": "140ms" }}>
              <h3>Shortlist Suggestions</h3>
              {result.shortlist_suggestions.length === 0 ? (
                <p className="muted" style={{ fontSize: 13.5, margin: 0 }}>
                  No eligible suggestions for this strict query.
                </p>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                  {result.shortlist_suggestions.map((s) => {
                    const isSaved = savedIds.has(s.internship_id);
                    return (
                      <div
                        key={s.internship_id}
                        style={{
                          display: "flex",
                          alignItems: "center",
                          justifyContent: "space-between",
                          gap: 12,
                          padding: "12px 14px",
                          border: "1px solid var(--border)",
                          borderRadius: 12,
                          background: "#ffffff",
                          flexWrap: "wrap",
                        }}
                      >
                        <div style={{ minWidth: 0, flex: 1 }}>
                          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                            <Link
                              to={`/internships/${s.internship_id}`}
                              style={{ fontWeight: 700, fontSize: 14.5 }}
                            >
                              {s.title}
                            </Link>
                            <StatusBadge status={s.status} />
                          </div>
                          <div className="muted" style={{ fontSize: 12.5, marginTop: 3 }}>
                            {s.company} — {s.reason}
                          </div>
                        </div>

                        <button
                          type="button"
                          className={`btn btn-sm ${isSaved ? "btn-soft" : "btn-primary"}`}
                          disabled={isSaved}
                          onClick={() => handleSaveSuggestion(s)}
                        >
                          {isSaved ? (
                            <>
                              <BookmarkCheck size={14} /> Saved
                            </>
                          ) : (
                            <>
                              <BookmarkPlus size={14} /> Save to Tracker
                            </>
                          )}
                        </button>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>

            <div className="card detail-section animate-in" style={{ "--delay": "200ms" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
                <h3 style={{ margin: 0 }}>14-Day Preparation Roadmap</h3>
                {result.missing_skills_priority.length > 0 && (
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                    {result.missing_skills_priority.slice(0, 3).map((sk) => (
                      <span key={sk} className="skill-pill missing">
                        {sk}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              <div className="roadmap-grid">
                {result.prep_plan_14_days.map((p, idx) => (
                  <div
                    key={p.phase}
                    className={`roadmap-card phase-${idx % 4}`}
                    style={{ "--delay": `${220 + idx * 80}ms` }}
                  >
                    <h4>
                      {p.phase}: {p.focus}
                    </h4>
                    <ul>
                      {p.tasks.map((t, ti) => (
                        <li key={ti}>{t}</li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {historyOpen && (
        <div className="modal-backdrop" onClick={() => setHistoryOpen(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
              <h3 style={{ margin: 0 }}>Past Copilot Runs</h3>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setHistoryOpen(false)}
              >
                <X size={15} />
              </button>
            </div>
            {history.length === 0 ? (
              <p className="muted">No past runs yet.</p>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {history.map((h) => (
                  <div
                    key={h.run_id}
                    style={{
                      padding: 12,
                      border: "1px solid var(--border)",
                      borderRadius: 12,
                      background: "#f8fafc",
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", gap: 8, flexWrap: "wrap" }}>
                      <strong style={{ fontSize: 13.5 }}>{h.goal}</strong>
                      {h.self_corrected && (
                        <span className="badge badge-partial" style={{ fontSize: 11 }}>
                          Self-Corrected
                        </span>
                      )}
                    </div>
                    <div className="muted" style={{ fontSize: 12, marginTop: 4 }}>
                      {h.eligible_count} eligible • {h.almost_eligible_count} almost •{" "}
                      {h.blocked_ineligible_count} blocked •{" "}
                      {new Date(h.created_at).toLocaleString()}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
