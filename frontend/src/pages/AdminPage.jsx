import { useCallback, useEffect, useState } from "react";
import { Loader2, Plus, RefreshCw, Trash2, X } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

const BLANK_FORM = {
  title: "",
  company: "",
  location: "Bengaluru",
  work_mode: "hybrid",
  domain: "Backend Development",
  description: "",
  required_skills: "",
  preferred_skills: "",
  allowed_degrees: "B.Tech, B.E, MCA",
  allowed_departments: "CSE, IT",
  graduation_years: "2026, 2027",
  min_cgpa: "7.0",
  stipend: "",
  duration: "6 months",
};

export function AdminPage() {
  const { user } = useAuth();
  const toast = useToast();

  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [reindexing, setReindexing] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState(BLANK_FORM);
  const [saving, setSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.listInternships({ active_only: false, limit: 100 });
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

  const handleReindex = async () => {
    setReindexing(true);
    try {
      const res = await api.reindexInternships(false);
      toast.success(
        `Reindex complete: embedded ${res.embedded}, skipped ${res.skipped_unchanged} unchanged.`
      );
      load();
    } catch (err) {
      toast.error(err.message);
    } finally {
      setReindexing(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.deleteInternship(id);
      setItems((prev) => prev.filter((it) => it.id !== id));
      toast.info("Internship deleted");
    } catch (err) {
      toast.error(err.message);
    }
  };

  const splitCsv = (str) =>
    str
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

  const handleCreate = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.createInternship({
        title: form.title.trim(),
        company: form.company.trim(),
        location: form.location.trim(),
        work_mode: form.work_mode,
        domain: form.domain.trim(),
        description: form.description.trim(),
        required_skills: splitCsv(form.required_skills),
        preferred_skills: splitCsv(form.preferred_skills),
        eligibility: {
          allowed_degrees: splitCsv(form.allowed_degrees),
          allowed_departments: splitCsv(form.allowed_departments),
          graduation_years: splitCsv(form.graduation_years).map(Number).filter(Boolean),
          min_cgpa: form.min_cgpa ? Number(form.min_cgpa) : null,
          experience_levels: [],
        },
        stipend: form.stipend.trim() || null,
        duration: form.duration.trim() || null,
        is_active: true,
      });
      toast.success("Internship created!");
      setForm(BLANK_FORM);
      setModalOpen(false);
      load();
    } catch (err) {
      toast.error(err.message);
    } finally {
      setSaving(false);
    }
  };

  if (user?.role !== "admin") {
    return (
      <div className="card empty-state">
        <h3>Admin Access Required</h3>
        <p className="muted">
          Promote your account using{" "}
          <code>scripts/seed_internships.py --promote-admin you@email.com</code>.
        </p>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header animate-in">
        <div>
          <h1 className="page-title">Admin Catalog</h1>
          <p className="page-subtitle">
            Manage internship listings and synchronize local vector embeddings.
          </p>
        </div>

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <button
            type="button"
            className="btn btn-soft"
            onClick={handleReindex}
            disabled={reindexing}
          >
            <RefreshCw size={15} className={reindexing ? "spin" : ""} />
            Reindex Embeddings
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => setModalOpen(true)}
          >
            <Plus size={16} /> Add Internship
          </button>
        </div>
      </div>

      <div className="card animate-in" style={{ overflowX: "auto", padding: 6 }}>
        {loading ? (
          <div className="skeleton" style={{ height: 240, margin: 12 }} />
        ) : (
          <table className="data-table">
            <thead>
              <tr>
                <th>Role &amp; Company</th>
                <th>Domain</th>
                <th>Location</th>
                <th>Embedding</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {items.map((it) => (
                <tr key={it.id}>
                  <td>
                    <div style={{ fontWeight: 700 }}>{it.title}</div>
                    <div className="muted" style={{ fontSize: 12 }}>
                      {it.company}
                    </div>
                  </td>
                  <td>
                    <span className="badge badge-indigo">{it.domain}</span>
                  </td>
                  <td style={{ fontSize: 13 }}>
                    {it.location} • {it.work_mode}
                  </td>
                  <td>
                    {it.has_embedding ? (
                      <span className="badge badge-eligible">Synced</span>
                    ) : (
                      <span className="badge badge-partial">Pending</span>
                    )}
                  </td>
                  <td>
                    <button
                      type="button"
                      className="btn btn-danger btn-sm"
                      onClick={() => handleDelete(it.id)}
                    >
                      <Trash2 size={14} />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {modalOpen && (
        <div className="modal-backdrop" onClick={() => setModalOpen(false)}>
          <form
            className="modal-card"
            onClick={(e) => e.stopPropagation()}
            onSubmit={handleCreate}
            style={{ display: "flex", flexDirection: "column", gap: 12 }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <h3 style={{ margin: 0 }}>Create Internship</h3>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => setModalOpen(false)}
              >
                <X size={15} />
              </button>
            </div>

            <div className="form-grid-2">
              <div className="field">
                <label>Title</label>
                <input
                  className="input"
                  required
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Company</label>
                <input
                  className="input"
                  required
                  value={form.company}
                  onChange={(e) => setForm({ ...form, company: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Location</label>
                <input
                  className="input"
                  required
                  value={form.location}
                  onChange={(e) => setForm({ ...form, location: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Work Mode</label>
                <select
                  className="select"
                  value={form.work_mode}
                  onChange={(e) => setForm({ ...form, work_mode: e.target.value })}
                >
                  <option value="remote">remote</option>
                  <option value="hybrid">hybrid</option>
                  <option value="onsite">onsite</option>
                </select>
              </div>
              <div className="field">
                <label>Domain</label>
                <input
                  className="input"
                  required
                  value={form.domain}
                  onChange={(e) => setForm({ ...form, domain: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Min CGPA</label>
                <input
                  type="number"
                  step="0.1"
                  className="input"
                  value={form.min_cgpa}
                  onChange={(e) => setForm({ ...form, min_cgpa: e.target.value })}
                />
              </div>
            </div>

            <div className="field">
              <label>Description</label>
              <textarea
                className="textarea"
                required
                minLength={10}
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
              />
            </div>
            <div className="form-grid-2">
              <div className="field">
                <label>Required Skills (comma-separated)</label>
                <input
                  className="input"
                  placeholder="Python, FastAPI, SQL"
                  value={form.required_skills}
                  onChange={(e) => setForm({ ...form, required_skills: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Preferred Skills (comma-separated)</label>
                <input
                  className="input"
                  placeholder="MongoDB, Docker"
                  value={form.preferred_skills}
                  onChange={(e) => setForm({ ...form, preferred_skills: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Allowed Degrees</label>
                <input
                  className="input"
                  value={form.allowed_degrees}
                  onChange={(e) => setForm({ ...form, allowed_degrees: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Graduation Years</label>
                <input
                  className="input"
                  value={form.graduation_years}
                  onChange={(e) => setForm({ ...form, graduation_years: e.target.value })}
                />
              </div>
            </div>

            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? <Loader2 size={16} className="spin" /> : "Create Internship"}
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
