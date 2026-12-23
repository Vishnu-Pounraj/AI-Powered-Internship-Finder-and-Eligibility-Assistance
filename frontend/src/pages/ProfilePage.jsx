import { useEffect, useState } from "react";
import {
  CheckCircle2,
  Loader2,
  Plus,
  Save,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

const EMPTY_PROFILE = {
  full_name: "",
  phone: "",
  location: "",
  education: {
    college_name: "",
    degree: "B.Tech",
    department: "CSE",
    graduation_year: 2027,
    cgpa: "",
  },
  skills: [],
  projects: [],
  certifications: [],
  preferred_domains: [],
  experience_level: "Fresher",
};

function ChipEditor({ label, items, onChange, placeholder }) {
  const [draft, setDraft] = useState("");
  const add = () => {
    const clean = draft.trim();
    if (!clean) return;
    if (!items.some((i) => i.toLowerCase() === clean.toLowerCase())) {
      onChange([...items, clean]);
    }
    setDraft("");
  };
  return (
    <div className="field">
      <label>{label}</label>
      <div className="chip-row">
        {items.map((item) => (
          <span key={item} className="skill-pill matched">
            {item}
            <button
              type="button"
              onClick={() => onChange(items.filter((x) => x !== item))}
              aria-label={`Remove ${item}`}
            >
              <X size={13} />
            </button>
          </span>
        ))}
        {items.length === 0 && (
          <span className="muted" style={{ fontSize: 12.5 }}>
            None added yet
          </span>
        )}
      </div>
      <div className="chip-adder">
        <input
          className="input"
          placeholder={placeholder}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              add();
            }
          }}
        />
        <button type="button" className="btn btn-soft" onClick={add}>
          <Plus size={15} /> Add
        </button>
      </div>
    </div>
  );
}

export function ProfilePage() {
  const { user } = useAuth();
  const toast = useToast();

  const [form, setForm] = useState(EMPTY_PROFILE);
  const [exists, setExists] = useState(false);
  const [meta, setMeta] = useState({
    semantic_hash: "",
    semantic_text: "",
    has_embedding: false,
    embedding_model: null,
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const data = await api.getProfile();
        if (!active) return;
        setExists(true);
        setForm({
          full_name: data.full_name || "",
          phone: data.phone || "",
          location: data.location || "",
          education: {
            college_name: data.education?.college_name || "",
            degree: data.education?.degree || "B.Tech",
            department: data.education?.department || "CSE",
            graduation_year: data.education?.graduation_year || 2027,
            cgpa: data.education?.cgpa ?? "",
          },
          skills: data.skills || [],
          projects: data.projects || [],
          certifications: data.certifications || [],
          preferred_domains: data.preferred_domains || [],
          experience_level: data.experience_level || "Fresher",
        });
        setMeta({
          semantic_hash: data.semantic_hash || "",
          semantic_text: data.semantic_text || "",
          has_embedding: Boolean(data.has_embedding),
          embedding_model: data.embedding_model || null,
        });
      } catch (err) {
        if (err.status !== 404) {
          toast.error(err.message);
        } else {
          setForm((prev) => ({ ...prev, full_name: user?.name || "" }));
        }
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [user?.name]);

  const updateEdu = (field, value) => {
    setForm((prev) => ({
      ...prev,
      education: { ...prev.education, [field]: value },
    }));
  };

  const addProject = () => {
    setForm((prev) => ({
      ...prev,
      projects: [
        ...prev.projects,
        { title: "", description: "", technologies: [] },
      ],
    }));
  };

  const updateProject = (idx, field, value) => {
    setForm((prev) => ({
      ...prev,
      projects: prev.projects.map((p, i) =>
        i === idx ? { ...p, [field]: value } : p
      ),
    }));
  };

  const removeProject = (idx) => {
    setForm((prev) => ({
      ...prev,
      projects: prev.projects.filter((_, i) => i !== idx),
    }));
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        ...form,
        phone: form.phone?.trim() || null,
        education: {
          ...form.education,
          graduation_year: Number(form.education.graduation_year),
          cgpa:
            form.education.cgpa === "" || form.education.cgpa === null
              ? null
              : Number(form.education.cgpa),
        },
        projects: form.projects
          .filter((p) => p.title.trim() && p.description.trim())
          .map((p) => ({
            title: p.title.trim(),
            description: p.description.trim(),
            technologies: Array.isArray(p.technologies)
              ? p.technologies
              : String(p.technologies || "")
                  .split(",")
                  .map((s) => s.trim())
                  .filter(Boolean),
          })),
      };

      const res = exists
        ? await api.updateProfile(payload)
        : await api.createProfile(payload);
      setExists(true);
      const fresh = await api.getProfile();
      setMeta({
        semantic_hash: fresh.semantic_hash || res.semantic_hash,
        semantic_text: fresh.semantic_text || "",
        has_embedding: Boolean(fresh.has_embedding),
        embedding_model: fresh.embedding_model || null,
      });
      toast.success(
        res.embedded
          ? "Profile saved & semantic vector synced!"
          : "Profile saved! (Embedding will sync when model is installed.)"
      );
    } catch (err) {
      toast.error(err.message);
    } finally {
      setSaving(false);
    }
  };

  const completionChecks = [
    Boolean(form.full_name && form.location),
    Boolean(form.education.college_name && form.education.degree && form.education.department),
    form.education.cgpa !== "" && form.education.cgpa !== null,
    form.skills.length >= 2,
    form.preferred_domains.length >= 1,
    form.projects.length >= 1,
  ];
  const completionPct = Math.round(
    (completionChecks.filter(Boolean).length / completionChecks.length) * 100
  );

  if (loading) {
    return (
      <div style={{ display: "grid", gap: 16 }}>
        <div className="skeleton" style={{ height: 54, width: 320 }} />
        <div className="skeleton" style={{ height: 320 }} />
      </div>
    );
  }

  return (
    <form onSubmit={handleSave}>
      <div className="page-header animate-in">
        <div>
          <h1 className="page-title">My Student Profile</h1>
          <p className="page-subtitle">
            Powers your semantic vector match and deterministic eligibility checks.
          </p>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
          {exists && (
            <span className="badge badge-eligible">
              <span className="pulse-dot" />
              {meta.has_embedding ? "Embedding Synced" : "Hash Tracked"}
              {meta.semantic_hash ? ` • #${meta.semantic_hash.slice(0, 6)}` : ""}
            </span>
          )}
          <button type="submit" className="btn btn-primary" disabled={saving}>
            {saving ? <Loader2 size={16} className="spin" /> : <Save size={16} />}
            {exists ? "Save Profile" : "Create Profile"}
          </button>
        </div>
      </div>

      <div className="profile-grid">
        <div>
          <div className="card detail-section animate-in" style={{ "--delay": "60ms" }}>
            <h3>Personal &amp; Academic Info</h3>
            <div className="form-grid-2">
              <div className="field">
                <label>Full Name</label>
                <input
                  className="input"
                  required
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Location</label>
                <input
                  className="input"
                  required
                  placeholder="Bengaluru"
                  value={form.location}
                  onChange={(e) => setForm({ ...form, location: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Phone (optional)</label>
                <input
                  className="input"
                  placeholder="9999999999"
                  value={form.phone}
                  onChange={(e) => setForm({ ...form, phone: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Experience Level</label>
                <select
                  className="select"
                  value={form.experience_level}
                  onChange={(e) => setForm({ ...form, experience_level: e.target.value })}
                >
                  <option>Fresher</option>
                  <option>Beginner</option>
                  <option>Intermediate</option>
                </select>
              </div>
              <div className="field" style={{ gridColumn: "1 / -1" }}>
                <label>College Name</label>
                <input
                  className="input"
                  required
                  placeholder="ABC Institute of Technology"
                  value={form.education.college_name}
                  onChange={(e) => updateEdu("college_name", e.target.value)}
                />
              </div>
              <div className="field">
                <label>Degree</label>
                <input
                  className="input"
                  required
                  placeholder="B.Tech"
                  value={form.education.degree}
                  onChange={(e) => updateEdu("degree", e.target.value)}
                />
              </div>
              <div className="field">
                <label>Department</label>
                <input
                  className="input"
                  required
                  placeholder="CSE"
                  value={form.education.department}
                  onChange={(e) => updateEdu("department", e.target.value)}
                />
              </div>
              <div className="field">
                <label>Graduation Year</label>
                <input
                  type="number"
                  className="input"
                  required
                  min={2020}
                  max={2035}
                  value={form.education.graduation_year}
                  onChange={(e) => updateEdu("graduation_year", e.target.value)}
                />
              </div>
              <div className="field">
                <label>CGPA (0–10)</label>
                <input
                  type="number"
                  step="0.01"
                  min={0}
                  max={10}
                  className="input"
                  placeholder="7.8"
                  value={form.education.cgpa}
                  onChange={(e) => updateEdu("cgpa", e.target.value)}
                />
              </div>
            </div>
          </div>

          <div className="card detail-section animate-in" style={{ "--delay": "120ms" }}>
            <h3>Skills &amp; Preferred Domains</h3>
            <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
              <ChipEditor
                label="Technical Skills"
                items={form.skills}
                onChange={(skills) => setForm({ ...form, skills })}
                placeholder="Type a skill (e.g., Python, FastAPI, SQL) and press Enter"
              />
              <ChipEditor
                label="Preferred Domains"
                items={form.preferred_domains}
                onChange={(preferred_domains) => setForm({ ...form, preferred_domains })}
                placeholder="e.g., Backend Development, AI/ML"
              />
              <ChipEditor
                label="Certifications"
                items={form.certifications}
                onChange={(certifications) => setForm({ ...form, certifications })}
                placeholder="e.g., AWS Cloud Practitioner"
              />
            </div>
          </div>

          <div className="card detail-section animate-in" style={{ "--delay": "180ms" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
              <h3 style={{ margin: 0 }}>Projects</h3>
              <button type="button" className="btn btn-soft btn-sm" onClick={addProject}>
                <Plus size={14} /> Add Project
              </button>
            </div>
            {form.projects.length === 0 && (
              <p className="muted" style={{ fontSize: 13.5, margin: 0 }}>
                Add at least one project so semantic search can match your hands-on experience.
              </p>
            )}
            {form.projects.map((proj, idx) => (
              <div key={idx} className="project-subcard">
                <div style={{ display: "flex", justifyContent: "space-between", gap: 10 }}>
                  <input
                    className="input"
                    placeholder="Project title (e.g., Movie API)"
                    value={proj.title}
                    onChange={(e) => updateProject(idx, "title", e.target.value)}
                  />
                  <button
                    type="button"
                    className="btn btn-danger btn-sm"
                    onClick={() => removeProject(idx)}
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
                <textarea
                  className="textarea"
                  placeholder="Briefly describe what you built and the impact..."
                  value={proj.description}
                  onChange={(e) => updateProject(idx, "description", e.target.value)}
                />
                <input
                  className="input"
                  placeholder="Technologies (comma-separated, e.g., FastAPI, MongoDB, Docker)"
                  value={
                    Array.isArray(proj.technologies)
                      ? proj.technologies.join(", ")
                      : proj.technologies
                  }
                  onChange={(e) => updateProject(idx, "technologies", e.target.value)}
                />
              </div>
            ))}
          </div>
        </div>

        <div>
          <div className="card detail-section animate-in" style={{ "--delay": "100ms" }}>
            <h3>AI Profile Health</h3>
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 8, fontWeight: 700 }}>
              <span>{completionPct}% Complete</span>
              <span className="muted" style={{ fontSize: 12 }}>
                {completionPct === 100 ? "Ready!" : "Keep going"}
              </span>
            </div>
            <div className="progress-track">
              <div
                className="progress-fill"
                style={{
                  width: `${completionPct}%`,
                  background: "linear-gradient(90deg, #4f46e5, #10b981)",
                }}
              />
            </div>
            <div style={{ marginTop: 14, display: "flex", flexDirection: "column", gap: 8, fontSize: 13 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <CheckCircle2 size={15} color={form.skills.length >= 2 ? "#10b981" : "#94a3b8"} />
                <span>Skills &amp; projects boost semantic relevance</span>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <CheckCircle2 size={15} color={form.education.cgpa !== "" ? "#10b981" : "#94a3b8"} />
                <span>Adding CGPA prevents &ldquo;Needs Review&rdquo; flags</span>
              </div>
            </div>
          </div>

          <div className="card detail-section ai-explain-card animate-in" style={{ "--delay": "160ms" }}>
            <h3 style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Sparkles size={16} color="#4f46e5" /> Smart Embedding Status
            </h3>
            <p className="muted" style={{ fontSize: 12.5, lineHeight: 1.5, margin: "0 0 12px" }}>
              Your name, phone, CGPA, and batch year are intentionally excluded from{" "}
              <code>semantic_text</code> so editing contact info never triggers unnecessary
              re-embedding.
            </p>
            <div
              className="mono"
              style={{
                fontSize: 11.5,
                lineHeight: 1.5,
                background: "#f8fafc",
                border: "1px solid var(--border)",
                borderRadius: 10,
                padding: 12,
                whiteSpace: "pre-wrap",
                color: "#334155",
                maxHeight: 220,
                overflowY: "auto",
              }}
            >
              {meta.semantic_text || "Save your profile to generate canonical semantic text."}
            </div>
          </div>
        </div>
      </div>
    </form>
  );
}
