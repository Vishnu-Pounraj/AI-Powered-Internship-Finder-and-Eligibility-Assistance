import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Briefcase,
  CheckCircle2,
  Loader2,
  MapPin,
  Search,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { api } from "../api/client";
import { ScoreRing } from "../components/ScoreRing";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../context/ToastContext";

const WORK_MODES = [
  { label: "All Modes", value: "" },
  { label: "Remote", value: "remote" },
  { label: "Hybrid", value: "hybrid" },
  { label: "Onsite", value: "onsite" },
];

const QUICK_DOMAINS = [
  "",
  "Backend",
  "AI/ML",
  "Frontend",
  "Full Stack",
  "Data Science",
  "Cloud & DevOps",
];

export function DiscoverPage() {
  const toast = useToast();

  const [query, setQuery] = useState("");
  const [workMode, setWorkMode] = useState("");
  const [domain, setDomain] = useState("");
  const [onlyEligible, setOnlyEligible] = useState(false);
  const [mode, setMode] = useState("recommend"); // "catalog" | "semantic" | "recommend"

  const [matches, setMatches] = useState([]);
  const [catalog, setCatalog] = useState([]);
  const [totalIndexed, setTotalIndexed] = useState(0);
  const [loading, setLoading] = useState(true);
  const [missingProfile, setMissingProfile] = useState(false);

  const loadRecommendations = useCallback(async () => {
    setLoading(true);
    setMissingProfile(false);
    try {
      const filters = {
        work_mode: workMode || null,
        domain: domain || null,
        only_eligible: onlyEligible,
        active_only: true,
      };
      const res = await api.recommend({ limit: 15, filters });
      setMatches(res.results || []);
      setTotalIndexed(res.total_candidates || 0);
      setMode("recommend");
    } catch (err) {
      if (err.status === 404) {
        setMissingProfile(true);
      } else if (err.status === 503) {
        toast.info("Embeddings not ready yet — showing browsable catalog.");
      } else {
        toast.error(err.message);
      }
      // Graceful catalog fallback so the page always looks alive
      const list = await api
        .listInternships({ work_mode: workMode, domain, limit: 30 })
        .catch(() => ({ items: [], total: 0 }));
      setCatalog(list.items || []);
      setTotalIndexed(list.total || 0);
      setMode("catalog");
    } finally {
      setLoading(false);
    }
  }, [workMode, domain, onlyEligible]);

  const runSemanticSearch = async (e) => {
    if (e) e.preventDefault();
    if (query.trim().length < 2) {
      loadRecommendations();
      return;
    }
    setLoading(true);
    try {
      const res = await api.semanticSearch({
        query: query.trim(),
        limit: 15,
        filters: {
          work_mode: workMode || null,
          domain: domain || null,
          only_eligible: onlyEligible,
          active_only: true,
        },
      });
      setMatches(res.results || []);
      setTotalIndexed(res.total_candidates || 0);
      setMode("semantic");
    } catch (err) {
      toast.error(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (mode === "semantic" && query.trim().length >= 2) {
      runSemanticSearch();
    } else {
      loadRecommendations();
    }
  }, [workMode, domain, onlyEligible]);

  const eligibleCount =
    mode === "catalog"
      ? 0
      : matches.filter((m) => m.eligibility?.status === "eligible").length;
  const avgScore =
    mode === "catalog" || matches.length === 0
      ? 0
      : Math.round(
          (matches.reduce((s, m) => s + (m.final_score || 0), 0) / matches.length) *
            100
        );

  return (
    <div>
      <div className="page-header animate-in">
        <div>
          <h1 className="page-title">Discover Internships</h1>
          <p className="page-subtitle">
            Semantic search matched against your skills, projects &amp; strict eligibility.
          </p>
        </div>

        <button
          type="button"
          className={`btn ${mode === "recommend" ? "btn-primary" : "btn-secondary"}`}
          onClick={() => {
            setQuery("");
            loadRecommendations();
          }}
        >
          <Sparkles size={16} /> Recommended for You
        </button>
      </div>

      {missingProfile && (
        <div
          className="card animate-in"
          style={{
            padding: "16px 20px",
            marginBottom: 18,
            borderColor: "#c7d2fe",
            background: "linear-gradient(120deg,#eef2ff,#ffffff)",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 14,
            flexWrap: "wrap",
          }}
        >
          <div>
            <strong>Complete your profile</strong> to unlock personalized semantic
            scores and eligibility badges.
          </div>
          <Link to="/profile" className="btn btn-primary btn-sm">
            Build Profile →
          </Link>
        </div>
      )}

      <form className="search-box animate-in" style={{ "--delay": "60ms" }} onSubmit={runSemanticSearch}>
        <Search size={19} color="#4f46e5" />
        <input
          placeholder="Describe your dream internship (e.g., python fastapi backend api)..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <button type="submit" className="btn btn-primary" disabled={loading}>
          {loading ? <Loader2 size={16} className="spin" /> : "Search"}
        </button>
      </form>

      <div className="filter-bar animate-in" style={{ "--delay": "100ms" }}>
        {WORK_MODES.map((wm) => (
          <button
            key={wm.label}
            type="button"
            className={`filter-pill ${workMode === wm.value ? "active" : ""}`}
            onClick={() => setWorkMode(wm.value)}
          >
            {wm.label}
          </button>
        ))}

        <select
          className="select"
          style={{ width: "auto", padding: "7px 12px", borderRadius: 999, fontSize: 13 }}
          value={domain}
          onChange={(e) => setDomain(e.target.value)}
        >
          <option value="">All Domains</option>
          {QUICK_DOMAINS.filter(Boolean).map((d) => (
            <option key={d} value={d}>
              {d}
            </option>
          ))}
        </select>

        <label className="switch" style={{ marginLeft: "auto" }}>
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
      </div>

      <div className="kpi-grid animate-in" style={{ "--delay": "140ms" }}>
        <div className="card kpi-card">
          <div className="kpi-icon" style={{ background: "#eef2ff", color: "#4f46e5" }}>
            <Briefcase size={19} />
          </div>
          <div>
            <div className="kpi-value">{totalIndexed}</div>
            <div className="kpi-label">Internships Indexed</div>
          </div>
        </div>
        <div className="card kpi-card">
          <div className="kpi-icon" style={{ background: "#ecfdf5", color: "#10b981" }}>
            <CheckCircle2 size={19} />
          </div>
          <div>
            <div className="kpi-value">{mode === "catalog" ? "—" : eligibleCount}</div>
            <div className="kpi-label">Fully Eligible Now</div>
          </div>
        </div>
        <div className="card kpi-card">
          <div className="kpi-icon" style={{ background: "#f5f3ff", color: "#7c3aed" }}>
            <TrendingUp size={19} />
          </div>
          <div>
            <div className="kpi-value">{mode === "catalog" ? "—" : `${avgScore}%`}</div>
            <div className="kpi-label">Avg Hybrid Match</div>
          </div>
        </div>
      </div>

      {loading ? (
        <div style={{ display: "grid", gap: 14 }}>
          <div className="skeleton" style={{ height: 122 }} />
          <div className="skeleton" style={{ height: 122 }} />
          <div className="skeleton" style={{ height: 122 }} />
        </div>
      ) : mode === "catalog" ? (
        <div className="internship-list">
          {catalog.map((item, idx) => (
            <Link
              key={item.id}
              to={`/internships/${item.id}`}
              className="card card-interactive internship-card animate-in"
              style={{ "--delay": `${idx * 45}ms` }}
            >
              <div className="internship-card-main">
                <div className="internship-card-top">
                  <h3 className="internship-title">{item.title}</h3>
                  <span className="badge badge-indigo">{item.domain}</span>
                </div>
                <div className="internship-meta">
                  <span>{item.company}</span>
                  <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                    <MapPin size={13} /> {item.location} • {item.work_mode}
                  </span>
                  {item.stipend && <span>{item.stipend}</span>}
                </div>
                <div className="internship-skills">
                  {(item.required_skills || []).map((s) => (
                    <span key={s} className="skill-pill">
                      {s}
                    </span>
                  ))}
                </div>
              </div>
              <span className="btn btn-soft btn-sm">View Details →</span>
            </Link>
          ))}
        </div>
      ) : matches.length === 0 ? (
        <div className="card empty-state animate-in">
          <div className="empty-icon">
            <Search size={24} />
          </div>
          <h3 style={{ margin: 0 }}>No internships matched those filters</h3>
          <p className="muted" style={{ margin: 0, maxWidth: 420 }}>
            Try turning off &ldquo;Only Eligible&rdquo;, clearing a filter, or let the
            self-correcting AI Copilot broaden the search for you.
          </p>
          <Link to="/copilot" className="btn btn-primary" style={{ marginTop: 8 }}>
            <Sparkles size={16} /> Ask AI Copilot
          </Link>
        </div>
      ) : (
        <div className="internship-list">
          {matches.map((m, idx) => {
            const it = m.internship;
            const gap = m.eligibility.skill_gap;
            const extra =
              gap.missing_required.length > 0 && m.eligibility.status === "partially_eligible"
                ? `Missing ${gap.missing_required.slice(0, 2).join(", ")}`
                : null;
            return (
              <Link
                key={it.id}
                to={`/internships/${it.id}`}
                className="card card-interactive internship-card animate-in"
                style={{ "--delay": `${Math.min(idx, 8) * 55}ms` }}
              >
                <div className="internship-card-main">
                  <div className="internship-card-top">
                    <h3 className="internship-title">{it.title}</h3>
                    <StatusBadge status={m.eligibility.status} extra={extra} />
                  </div>
                  <div className="internship-meta">
                    <strong style={{ color: "#334155" }}>{it.company}</strong>
                    <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                      <MapPin size={13} /> {it.location} • {it.work_mode}
                    </span>
                    {it.stipend && <span>{it.stipend}</span>}
                  </div>
                  <div className="internship-skills">
                    {gap.matched_required.map((s) => (
                      <span key={`m-${s}`} className="skill-pill matched">
                        ✓ {s}
                      </span>
                    ))}
                    {gap.missing_required.map((s) => (
                      <span key={`x-${s}`} className="skill-pill missing">
                        + {s}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="internship-card-right">
                  <ScoreRing value={m.final_score} size={74} stroke={6} />
                  <span className="score-caption">
                    Semantic {m.semantic_score.toFixed(2)} • Skills{" "}
                    {Math.round(m.eligibility.skill_overlap_score * 100)}%
                  </span>
                </div>
              </Link>
            );
          })}
        </div>
      )}

      <Link to="/copilot" className="floating-copilot-cta">
        <Sparkles size={17} /> Ask AI Copilot to plan my search →
      </Link>
    </div>
  );
}
