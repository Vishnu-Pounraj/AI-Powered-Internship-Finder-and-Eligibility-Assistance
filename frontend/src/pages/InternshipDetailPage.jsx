import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  BookmarkCheck,
  BookmarkPlus,
  CheckCircle2,
  ExternalLink,
  HelpCircle,
  Loader2,
  MapPin,
  Sparkles,
  XCircle,
} from "lucide-react";
import { api } from "../api/client";
import { ScoreRing } from "../components/ScoreRing";
import { StatusBadge } from "../components/StatusBadge";
import { useToast } from "../context/ToastContext";

export function InternshipDetailPage() {
  const { id } = useParams();
  const toast = useToast();

  const [internship, setInternship] = useState(null);
  const [check, setCheck] = useState(null);
  const [explain, setExplain] = useState(null);
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const data = await api.getInternship(id);
        if (!active) return;
        setInternship(data);

        const [chk, exp] = await Promise.all([
          api.checkEligibility(id).catch(() => null),
          api.explainEligibility(id).catch(() => null),
        ]);
        if (!active) return;
        setCheck(chk?.eligibility || null);
        setExplain(exp || null);
      } catch (err) {
        toast.error(err.message);
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [id]);

  const handleShortlist = async () => {
    setSaving(true);
    try {
      await api.saveApplication({
        internship_id: id,
        status: "shortlisted",
        note: check?.summary || "",
      });
      setSaved(true);
      toast.success("Saved to your Application Tracker!");
    } catch (err) {
      toast.error(err.message);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div style={{ display: "grid", gap: 16 }}>
        <div className="skeleton" style={{ height: 130 }} />
        <div className="skeleton" style={{ height: 320 }} />
      </div>
    );
  }

  if (!internship) {
    return (
      <div className="card empty-state">
        <h3>Internship not found</h3>
        <Link to="/discover" className="btn btn-primary">
          Back to Discover
        </Link>
      </div>
    );
  }

  const semScore = explain?.semantic_score ?? null;
  const skillScore = check?.skill_overlap_score ?? 0;
  const eligScore = check?.eligibility_score ?? 0;
  const blended =
    semScore !== null
      ? Math.max(0, Math.min(1, 0.65 * Math.max(0, semScore) + 0.25 * skillScore + 0.1 * eligScore))
      : null;

  return (
    <div>
      <Link
        to="/discover"
        className="muted"
        style={{
          display: "inline-flex",
          alignItems: "center",
          gap: 6,
          fontSize: 13.5,
          fontWeight: 500,
          marginBottom: 14,
        }}
      >
        <ArrowLeft size={15} /> Back to Discover
      </Link>

      <div className="card detail-header animate-in">
        <div>
          <h1 style={{ margin: "0 0 8px", fontSize: 24, fontWeight: 800 }}>
            {internship.title}
          </h1>
          <div className="internship-meta" style={{ fontSize: 14 }}>
            <strong style={{ color: "#0f172a" }}>{internship.company}</strong>
            <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
              <MapPin size={14} /> {internship.location} • {internship.work_mode}
            </span>
            {internship.stipend && <span>{internship.stipend}</span>}
            {internship.duration && <span>{internship.duration}</span>}
          </div>
          {internship.deadline && (
            <div style={{ marginTop: 10 }}>
              <span className="badge badge-neutral">
                Closes {new Date(internship.deadline).toLocaleDateString()}
              </span>
            </div>
          )}
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
          {check && <StatusBadge status={check.status} />}
          <button
            type="button"
            className={`btn ${saved ? "btn-soft" : "btn-primary"}`}
            onClick={handleShortlist}
            disabled={saving}
          >
            {saving ? (
              <Loader2 size={16} className="spin" />
            ) : saved ? (
              <BookmarkCheck size={16} />
            ) : (
              <BookmarkPlus size={16} />
            )}
            {saved ? "Saved in Tracker" : "Save to Tracker"}
          </button>
          {internship.apply_url && (
            <a
              href={internship.apply_url}
              target="_blank"
              rel="noreferrer"
              className="btn btn-secondary"
            >
              Apply Now <ExternalLink size={15} />
            </a>
          )}
        </div>
      </div>

      <div className="detail-grid">
        <div>
          <div className="card detail-section animate-in" style={{ "--delay": "60ms" }}>
            <h3>Role Overview</h3>
            <p style={{ margin: 0, fontSize: 14.5, lineHeight: 1.65, color: "#334155" }}>
              {internship.description}
            </p>
          </div>

          {check && (
            <div className="card detail-section animate-in" style={{ "--delay": "120ms" }}>
              <h3>Skill Gap Analysis</h3>
              <div style={{ marginBottom: 14 }}>
                <div style={{ fontSize: 12.5, fontWeight: 700, color: "#475569", marginBottom: 8 }}>
                  Required Skills ({Math.round(check.skill_gap.required_match_ratio * 100)}% matched)
                </div>
                <div className="internship-skills" style={{ marginTop: 0 }}>
                  {check.skill_gap.matched_required.map((s) => (
                    <span key={`mr-${s}`} className="skill-pill matched">
                      ✓ {s}
                    </span>
                  ))}
                  {check.skill_gap.missing_required.map((s) => (
                    <span key={`xr-${s}`} className="skill-pill missing">
                      ✕ {s}
                    </span>
                  ))}
                </div>
                <div className="progress-track" style={{ marginTop: 12 }}>
                  <div
                    className="progress-fill"
                    style={{
                      width: `${Math.round(check.skill_gap.required_match_ratio * 100)}%`,
                      background: "linear-gradient(90deg, #10b981, #4f46e5)",
                    }}
                  />
                </div>
              </div>

              <div>
                <div style={{ fontSize: 12.5, fontWeight: 700, color: "#475569", marginBottom: 8 }}>
                  Preferred Skills
                </div>
                <div className="internship-skills" style={{ marginTop: 0 }}>
                  {check.skill_gap.matched_preferred.map((s) => (
                    <span key={`mp-${s}`} className="skill-pill matched">
                      ✓ {s}
                    </span>
                  ))}
                  {check.skill_gap.missing_preferred.map((s) => (
                    <span key={`xp-${s}`} className="skill-pill">
                      {s}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          )}

          {explain && (
            <div
              className="card detail-section ai-explain-card animate-in"
              style={{ "--delay": "180ms" }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
                <h3 style={{ display: "flex", alignItems: "center", gap: 8, margin: 0 }}>
                  <Sparkles size={17} color="#4f46e5" /> Grounded AI Explanation
                </h3>
                <span className="badge badge-indigo">{explain.generated_by}</span>
              </div>
              <p style={{ fontSize: 14, lineHeight: 1.6, color: "#1e293b", margin: "12px 0" }}>
                {explain.explanation}
              </p>

              {explain.strengths.length > 0 && (
                <div style={{ marginTop: 12 }}>
                  <strong style={{ fontSize: 13, color: "#047857" }}>Strengths</strong>
                  <ul style={{ margin: "6px 0 0", paddingLeft: 18, fontSize: 13.5, lineHeight: 1.55 }}>
                    {explain.strengths.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
              )}

              {explain.gaps.length > 0 && (
                <div style={{ marginTop: 12 }}>
                  <strong style={{ fontSize: 13, color: "#b45309" }}>Gaps</strong>
                  <ul style={{ margin: "6px 0 0", paddingLeft: 18, fontSize: 13.5, lineHeight: 1.55 }}>
                    {explain.gaps.map((g, i) => (
                      <li key={i}>{g}</li>
                    ))}
                  </ul>
                </div>
              )}

              {explain.action_plan.length > 0 && (
                <div style={{ marginTop: 12 }}>
                  <strong style={{ fontSize: 13, color: "#4f46e5" }}>Action Plan</strong>
                  <ol style={{ margin: "6px 0 0", paddingLeft: 18, fontSize: 13.5, lineHeight: 1.55 }}>
                    {explain.action_plan.map((a, i) => (
                      <li key={i}>{a}</li>
                    ))}
                  </ol>
                </div>
              )}
            </div>
          )}
        </div>

        <div>
          {check && (
            <div className="card detail-section animate-in" style={{ "--delay": "90ms" }}>
              <h3>Match Score Breakdown</h3>
              <div style={{ display: "flex", justifyContent: "center", padding: "8px 0 12px" }}>
                <ScoreRing
                  value={blended !== null ? blended : skillScore}
                  size={112}
                  stroke={9}
                  label={blended !== null ? "Hybrid" : "Skills"}
                />
              </div>

              {semScore !== null && (
                <div className="score-bar-row">
                  <div className="score-bar-head">
                    <span>Semantic Similarity (65%)</span>
                    <span>{semScore.toFixed(2)}</span>
                  </div>
                  <div className="progress-track">
                    <div
                      className="progress-fill"
                      style={{ width: `${Math.max(0, Math.round(semScore * 100))}%`, background: "#4f46e5" }}
                    />
                  </div>
                </div>
              )}

              <div className="score-bar-row">
                <div className="score-bar-head">
                  <span>Skill Overlap (25%)</span>
                  <span>{skillScore.toFixed(2)}</span>
                </div>
                <div className="progress-track">
                  <div
                    className="progress-fill"
                    style={{ width: `${Math.round(skillScore * 100)}%`, background: "#7c3aed" }}
                  />
                </div>
              </div>

              <div className="score-bar-row">
                <div className="score-bar-head">
                  <span>Eligibility Score (10%)</span>
                  <span>{eligScore.toFixed(2)}</span>
                </div>
                <div className="progress-track">
                  <div
                    className="progress-fill"
                    style={{ width: `${Math.round(eligScore * 100)}%`, background: "#10b981" }}
                  />
                </div>
              </div>
            </div>
          )}

          {check ? (
            <div className="card detail-section animate-in" style={{ "--delay": "150ms" }}>
              <h3>Deterministic Eligibility Checklist</h3>
              {check.checks.length === 0 ? (
                <p className="muted" style={{ fontSize: 13.5, margin: 0 }}>
                  Open to all academic backgrounds and batches!
                </p>
              ) : (
                check.checks.map((c) => (
                  <div key={c.rule} className="check-row">
                    {c.passed === true && <CheckCircle2 size={17} color="#10b981" style={{ flexShrink: 0, marginTop: 2 }} />}
                    {c.passed === false && <XCircle size={17} color="#ef4444" style={{ flexShrink: 0, marginTop: 2 }} />}
                    {c.passed === null && <HelpCircle size={17} color="#f59e0b" style={{ flexShrink: 0, marginTop: 2 }} />}
                    <div style={{ flex: 1 }}>
                      <div style={{ fontWeight: 600, textTransform: "capitalize" }}>
                        {c.rule.replace("_", " ")}: {c.actual}
                      </div>
                      <div className="muted" style={{ fontSize: 12 }}>
                        Required: {c.required} — {c.reason}
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          ) : (
            <div className="card detail-section">
              <h3>Want Eligibility Checks?</h3>
              <p className="muted" style={{ fontSize: 13.5 }}>
                Create your student profile to unlock deterministic rule verification and
                personalized skill-gap coaching.
              </p>
              <Link to="/profile" className="btn btn-primary btn-sm">
                Create Profile
              </Link>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
