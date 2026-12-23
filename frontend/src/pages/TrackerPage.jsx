import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Calendar,
  ExternalLink,
  KanbanSquare,
  Sparkles,
  Trash2,
} from "lucide-react";
import { api } from "../api/client";
import { useToast } from "../context/ToastContext";

const COLUMNS = [
  { key: "shortlisted", label: "Shortlisted", color: "#64748b" },
  { key: "applied", label: "Applied", color: "#2563eb" },
  { key: "interviewing", label: "Interviewing", color: "#f59e0b" },
  { key: "accepted", label: "Accepted", color: "#10b981" },
];

export function TrackerPage() {
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [sourceFilter, setSourceFilter] = useState("all");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.listApplications();
      setItems(res.items || []);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const moveStatus = async (internshipId, status) => {
    try {
      await api.updateApplication(internshipId, { status });
      setItems((prev) =>
        prev.map((it) =>
          it.internship_id === internshipId ? { ...it, status } : it
        )
      );
      toast.success(`Moved to ${status}`);
    } catch (err) {
      toast.error(err.message);
    }
  };

  const removeItem = async (internshipId) => {
    try {
      await api.deleteApplication(internshipId);
      setItems((prev) => prev.filter((it) => it.internship_id !== internshipId));
      toast.info("Removed from tracker");
    } catch (err) {
      toast.error(err.message);
    }
  };

  const visible = items.filter((it) =>
    sourceFilter === "all" ? true : it.source === sourceFilter
  );

  return (
    <div>
      <div className="page-header animate-in">
        <div>
          <h1 className="page-title">Application Tracker</h1>
          <p className="page-subtitle">
            Manage internships saved manually or shortlisted by your AI Copilot.
          </p>
        </div>

        <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
          {[
            { key: "all", label: "All Sources" },
            { key: "agent", label: "AI Copilot" },
            { key: "manual", label: "Manual" },
          ].map((f) => (
            <button
              key={f.key}
              type="button"
              className={`filter-pill ${sourceFilter === f.key ? "active" : ""}`}
              onClick={() => setSourceFilter(f.key)}
            >
              {f.label}
            </button>
          ))}
          <Link to="/discover" className="btn btn-primary btn-sm">
            + Find Internships
          </Link>
        </div>
      </div>

      {loading ? (
        <div className="kanban-grid">
          <div className="skeleton" style={{ height: 260 }} />
          <div className="skeleton" style={{ height: 260 }} />
          <div className="skeleton" style={{ height: 260 }} />
          <div className="skeleton" style={{ height: 260 }} />
        </div>
      ) : visible.length === 0 ? (
        <div className="card empty-state animate-in">
          <div className="empty-icon">
            <KanbanSquare size={24} />
          </div>
          <h3 style={{ margin: 0 }}>Your tracker is empty</h3>
          <p className="muted" style={{ margin: 0, maxWidth: 420 }}>
            Save internships from Discover or let the AI Copilot propose a verified
            shortlist for you.
          </p>
          <div style={{ display: "flex", gap: 10, marginTop: 8 }}>
            <Link to="/copilot" className="btn btn-primary">
              <Sparkles size={15} /> Open AI Copilot
            </Link>
            <Link to="/discover" className="btn btn-secondary">
              Browse Discover
            </Link>
          </div>
        </div>
      ) : (
        <div className="kanban-grid">
          {COLUMNS.map((col) => {
            const colItems = visible.filter((it) => it.status === col.key);
            return (
              <div key={col.key} className="kanban-col">
                <div className="kanban-col-head">
                  <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                    <span
                      style={{
                        width: 9,
                        height: 9,
                        borderRadius: "50%",
                        background: col.color,
                      }}
                    />
                    {col.label}
                  </span>
                  <span className="badge badge-neutral">{colItems.length}</span>
                </div>

                <div className="kanban-cards">
                  {colItems.map((it, idx) => (
                    <div
                      key={it.id}
                      className="kanban-card"
                      style={{ "--delay": `${idx * 55}ms` }}
                    >
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6, marginBottom: 8 }}>
                        {it.source === "agent" ? (
                          <span className="badge badge-indigo" style={{ fontSize: 11 }}>
                            <Sparkles size={11} /> Agent Pick
                          </span>
                        ) : (
                          <span className="badge badge-neutral" style={{ fontSize: 11 }}>
                            Manual
                          </span>
                        )}
                        <button
                          type="button"
                          className="logout-btn"
                          onClick={() => removeItem(it.internship_id)}
                          title="Remove"
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>

                      <Link
                        to={`/internships/${it.internship_id}`}
                        style={{ fontWeight: 700, fontSize: 14, display: "block", marginBottom: 4 }}
                      >
                        {it.internship_title}
                      </Link>
                      <div className="muted" style={{ fontSize: 12.5 }}>
                        {it.company} • {it.location}
                      </div>

                      {it.note && (
                        <p
                          style={{
                            margin: "8px 0 0",
                            fontSize: 12,
                            color: "#475569",
                            lineHeight: 1.45,
                            background: "#f8fafc",
                            padding: "6px 8px",
                            borderRadius: 8,
                          }}
                        >
                          {it.note}
                        </p>
                      )}

                      {it.deadline && (
                        <div
                          className="muted"
                          style={{
                            display: "inline-flex",
                            alignItems: "center",
                            gap: 5,
                            fontSize: 11.5,
                            marginTop: 8,
                          }}
                        >
                          <Calendar size={12} /> Due{" "}
                          {new Date(it.deadline).toLocaleDateString()}
                        </div>
                      )}

                      <div style={{ display: "flex", gap: 6, marginTop: 10 }}>
                        <select
                          className="select"
                          style={{ padding: "5px 8px", fontSize: 12, flex: 1 }}
                          value={it.status}
                          onChange={(e) => moveStatus(it.internship_id, e.target.value)}
                        >
                          <option value="shortlisted">Shortlisted</option>
                          <option value="applied">Applied</option>
                          <option value="interviewing">Interviewing</option>
                          <option value="accepted">Accepted</option>
                          <option value="rejected">Rejected</option>
                        </select>
                        {it.apply_url && (
                          <a
                            href={it.apply_url}
                            target="_blank"
                            rel="noreferrer"
                            className="btn btn-secondary btn-sm"
                            title="Open apply link"
                          >
                            <ExternalLink size={13} />
                          </a>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
